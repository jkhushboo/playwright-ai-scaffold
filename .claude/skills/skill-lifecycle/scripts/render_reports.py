#!/usr/bin/env python3
"""Render lifecycle Markdown reports and their verified evidence as standalone HTML."""
import html
from html.parser import HTMLParser
import re


VOID_TAGS = {"area", "base", "br", "col", "embed", "hr", "img", "input", "link", "meta", "param", "source", "track", "wbr"}


def _inline_markdown(text):
    rendered = html.escape(text, quote=False)
    code = []

    def store_code(match):
        code.append("<code>{}</code>".format(match.group(1)))
        return "\x00{}\x00".format(len(code) - 1)

    rendered = re.sub(r"`([^`]+)`", store_code, rendered)
    rendered = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", rendered)
    rendered = re.sub(r"(?<!\*)\*([^*]+)\*(?!\*)", r"<em>\1</em>", rendered)
    for index, value in enumerate(code):
        rendered = rendered.replace("\x00{}\x00".format(index), value)
    return rendered


def _table_cells(line):
    cells = line.strip().strip("|").split("|")
    return [cell.strip() for cell in cells]


def _is_table_separator(line):
    cells = _table_cells(line)
    return bool(cells) and all(re.fullmatch(r":?-{3,}:?", cell.replace(" ", "")) for cell in cells)


def render_markdown(markdown_text):
    lines = markdown_text.splitlines()
    output = []
    paragraph = []
    list_tag = None
    in_code = False
    code_lines = []
    index = 0

    def flush_paragraph():
        if paragraph:
            output.append("<p>{}</p>".format(" ".join(_inline_markdown(line) for line in paragraph)))
            paragraph.clear()

    def close_list():
        nonlocal list_tag
        if list_tag:
            output.append("</{}>".format(list_tag))
            list_tag = None

    while index < len(lines):
        line = lines[index]
        if line.strip().startswith("```"):
            flush_paragraph()
            close_list()
            if in_code:
                output.append("<pre><code>{}</code></pre>".format(
                    html.escape("\n".join(code_lines), quote=False)
                ))
                code_lines.clear()
            in_code = not in_code
            index += 1
            continue
        if in_code:
            code_lines.append(line)
            index += 1
            continue
        if line.startswith("|") and index + 1 < len(lines) and lines[index + 1].startswith("|") and _is_table_separator(lines[index + 1]):
            flush_paragraph()
            close_list()
            headers = _table_cells(line)
            output.append("<table><thead><tr>{}</tr></thead><tbody>".format(
                "".join("<th>{}</th>".format(_inline_markdown(cell)) for cell in headers)
            ))
            index += 2
            while index < len(lines) and lines[index].startswith("|"):
                output.append("<tr>{}</tr>".format(
                    "".join("<td>{}</td>".format(_inline_markdown(cell))
                            for cell in _table_cells(lines[index]))
                ))
                index += 1
            output.append("</tbody></table>")
            continue
        heading = re.match(r"^(#{1,6})\s+(.+?)\s*#*\s*$", line)
        if heading:
            flush_paragraph()
            close_list()
            level = len(heading.group(1))
            output.append("<h{}>{}</h{}>".format(
                level, _inline_markdown(heading.group(2)), level
            ))
            index += 1
            continue
        bullet = re.match(r"^\s*[-*]\s+(.+)$", line)
        numbered = re.match(r"^\s*\d+\.\s+(.+)$", line)
        if bullet or numbered:
            flush_paragraph()
            tag = "ul" if bullet else "ol"
            if list_tag != tag:
                close_list()
                output.append("<{}>".format(tag))
                list_tag = tag
            output.append("<li>{}</li>".format(_inline_markdown((bullet or numbered).group(1))))
            index += 1
            continue
        if not line.strip():
            flush_paragraph()
            close_list()
        elif line.strip() in ("---", "***", "___"):
            flush_paragraph()
            close_list()
            output.append("<hr>")
        else:
            close_list()
            paragraph.append(line.strip())
        index += 1

    if in_code:
        raise ValueError("Markdown report has an unterminated fenced code block")
    flush_paragraph()
    close_list()
    return "\n".join(output)


def _escape(value):
    return html.escape(str(value), quote=True)


def _assessment_section(assessment, checker, checker_exit_code, weights):
    if not assessment:
        return ""
    rows = []
    for section, score in assessment.get("sectionScores", {}).items():
        rows.append("<tr><th>{}</th><td>{}</td><td>{}</td></tr>".format(
            _escape(section), _escape(score), _escape(weights.get(section, ""))
        ))
    checks = checker.get("checks", []) if checker else []
    counts = {
        status: sum(1 for check in checks if check.get("status") == status)
        for status in ("pass", "fail", "warn")
    }
    return (
        "<section><h2>Assessment evidence</h2>"
        "<p><strong>Score:</strong> {}/100 &nbsp; <strong>Grade:</strong> {}</p>"
        "<table><thead><tr><th>Section</th><th>Score</th><th>Maximum</th></tr></thead>"
        "<tbody>{}</tbody></table>"
        "<p><strong>Checker exit code:</strong> {} &nbsp; "
        "<strong>Checks:</strong> {} passed, {} failed, {} warnings ({} total)</p></section>"
    ).format(
        _escape(assessment.get("totalScore", "")),
        _escape(assessment.get("grade", "")),
        "".join(rows),
        _escape(checker_exit_code if checker_exit_code is not None else "not recorded"),
        counts["pass"], counts["fail"], counts["warn"], len(checks),
    )


def _findings_section(findings):
    if not findings:
        return "<section><h2>Findings and SME decisions</h2><p>No findings recorded.</p></section>"
    rows = []
    for finding in findings:
        decision = finding.get("decision", "PENDING")
        custom = finding.get("customRemediation")
        if decision == "CUSTOM" and isinstance(custom, dict):
            decision += " ({})".format(custom.get("approval", "approval status not recorded"))
        evidence = "; ".join(
            "{}:{}".format(item.get("path", ""), item.get("line", ""))
            for item in finding.get("evidence", [])
        )
        rows.append(
            "<tr><td>{}</td><td>{}</td><td>{}</td><td>{}</td><td>{}</td>"
            "<td>{}</td><td>{}</td></tr>".format(
                _escape(finding.get("findingId", "")),
                _escape(finding.get("priority", "")),
                _escape(decision),
                _escape(finding.get("implementationStatus", "not applied")),
                _escape(evidence),
                _escape(finding.get("proposedRemediation", "")),
                _escape(finding.get("expectedOutcome", "")),
            )
        )
    return (
        "<section><h2>Findings and SME decisions</h2>"
        "<table><thead><tr><th>Finding</th><th>Priority</th><th>Decision</th>"
        "<th>Implementation</th><th>Evidence</th><th>Proposed remediation</th>"
        "<th>Expected outcome</th></tr></thead><tbody>{}</tbody></table></section>"
    ).format("".join(rows))


def _comparison_section(comparisons):
    if not comparisons:
        return ""
    overall_rows = []
    section_rows = []
    for skill_id, comparison in comparisons.items():
        overall_rows.append(
            "<tr><td>{}</td><td>{}/100</td><td>{}/100</td><td>{}</td>"
            "<td>{}</td><td>{}</td></tr>".format(
                _escape(skill_id),
                _escape(comparison.get("baselineTotal", "")),
                _escape(comparison.get("postTotal", "")),
                _escape(comparison.get("totalDelta", "")),
                _escape(comparison.get("baselineGrade", "")),
                _escape(comparison.get("postGrade", "")),
            )
        )
        for section, baseline in comparison.get("baselineSections", {}).items():
            post = comparison.get("postSections", {}).get(section, "")
            delta = comparison.get("sectionDeltas", {}).get(section, "")
            section_rows.append(
                "<tr><td>{}</td><td>{}</td><td>{}</td><td>{}</td><td>{}</td></tr>".format(
                    _escape(skill_id), _escape(section), _escape(baseline),
                    _escape(post), _escape(delta),
                )
            )
    return (
        "<section><h2>Before-and-after comparison</h2>"
        "<table><thead><tr><th>Skill</th><th>Baseline</th><th>Revised</th>"
        "<th>Delta</th><th>Baseline grade</th><th>Revised grade</th></tr></thead>"
        "<tbody>{}</tbody></table>"
        "<h3>Section comparison</h3>"
        "<table><thead><tr><th>Skill</th><th>Section</th><th>Baseline</th>"
        "<th>Revised</th><th>Delta</th></tr></thead><tbody>{}</tbody></table></section>"
    ).format("".join(overall_rows), "".join(section_rows))


def render_report_html(markdown_text, context):
    title = "{} — {}".format(context["skillId"], context["reportKind"])
    warning = context.get("sourceValidationWarning")
    warning_html = (
        '<aside class="warning"><strong>Source report validation warning:</strong> {}</aside>'.format(
            _escape(warning)
        ) if warning else ""
    )
    assessment_html = _assessment_section(
        context.get("assessment"),
        context.get("checker"),
        context.get("checkerExitCode"),
        context.get("weights", {}),
    )
    findings_html = _findings_section(context.get("findings", []))
    comparison_html = _comparison_section(context.get("comparisons", {}))
    body = render_markdown(markdown_text)
    document = (
        "<!doctype html>\n<html lang=\"en\"><head><meta charset=\"utf-8\">"
        "<meta name=\"viewport\" content=\"width=device-width, initial-scale=1\">"
        "<title>{}</title><style>"
        "body{{font:16px/1.5 system-ui,sans-serif;margin:0;background:#f5f7fa;color:#17212b}}"
        "main{{max-width:1100px;margin:2rem auto;padding:2rem;background:#fff}}"
        "table{{border-collapse:collapse;width:100%;margin:1rem 0;display:block;overflow-x:auto}}"
        "th,td{{border:1px solid #ccd4dc;padding:.45rem .6rem;text-align:left;vertical-align:top}}"
        "th{{background:#eef2f6}}pre{{overflow:auto;background:#f2f4f7;padding:1rem}}"
        "code{{background:#eef2f6;padding:.08rem .25rem}}.warning{{padding:1rem;background:#fff0d6;border-left:4px solid #b66a00}}"
        ".source{{border-top:1px solid #ccd4dc;margin-top:2rem;padding-top:1rem}}"
        "</style></head><body><main><header><p>Skill lifecycle report</p>"
        "<h1>{}</h1><p><strong>Run:</strong> {} &nbsp; <strong>Skill:</strong> {}</p>"
        "</header>{}{}{}{}<section class=\"source\"><h2>Source Markdown report</h2>{}</section>"
        "</main></body></html>"
    ).format(
        _escape(title), _escape(title), _escape(context["runId"]),
        _escape(context["skillId"]), warning_html, assessment_html,
        findings_html, comparison_html, body,
    )
    validate_html_report(document)
    return document


def _value(value, unavailable="Not recorded in persisted evidence"):
    return unavailable if value is None or value == "" else str(value)


def _stage_section(title, stage, weights, include_checks=False):
    assessment = stage.get("assessment")
    checker = stage.get("checker")
    if not assessment or not checker:
        detail = stage.get("unavailableReason") or "No completed assessment evidence is recorded."
        return "<section><h2>{}</h2><p>{}</p></section>".format(_escape(title), _escape(detail))

    section_rows = []
    for section, maximum in weights.items():
        section_rows.append(
            "<tr><th>{}</th><td>{}</td><td>{}</td></tr>".format(
                _escape(section),
                _escape(assessment.get("sectionScores", {}).get(section, "Not recorded")),
                _escape(maximum),
            )
        )
    checks = checker.get("checks", [])
    counts = {
        status: sum(1 for check in checks if check.get("status") == status)
        for status in ("pass", "fail", "warn")
    }
    rows = []
    if include_checks:
        for check in checks:
            rows.append(
                "<tr><td>{}</td><td>{}</td><td>{}</td><td>{}</td></tr>".format(
                    _escape(check.get("id", "Not recorded")),
                    _escape(check.get("section", "Not recorded")),
                    _escape(check.get("status", "Not recorded")),
                    _escape(check.get("detail", "Not recorded")),
                )
            )
    checker_details = (
        "<h3>Checker results</h3><table><thead><tr><th>Check</th><th>Section</th>"
        "<th>Status</th><th>Detail</th></tr></thead><tbody>{}</tbody></table>".format(
            "".join(rows)
        ) if include_checks else ""
    )
    warning_checks = [check for check in checks if check.get("status") == "warn"]
    warning_html = (
        "<h3>Remaining warnings</h3><ul>{}</ul>".format("".join(
            "<li><strong>{}</strong>: {}</li>".format(
                _escape(check.get("id", "Not recorded")),
                _escape(check.get("detail", "Warning detail not recorded")),
            ) for check in warning_checks
        )) if warning_checks else "<p><strong>Remaining warnings:</strong> None recorded.</p>"
    )
    return (
        "<section><h2>{}</h2>"
        "<p><strong>Score:</strong> {}/100 &nbsp; <strong>Grade:</strong> {}</p>"
        "<p><strong>Checker exit code:</strong> {} &nbsp; "
        "<strong>Checks:</strong> {} passed, {} failed, {} warnings ({} total)</p>"
        "<table><thead><tr><th>Section</th><th>Score</th><th>Maximum</th></tr></thead>"
        "<tbody>{}</tbody></table>{}{}</section>"
    ).format(
        _escape(title),
        _escape(assessment.get("totalScore", "Not recorded")),
        _escape(assessment.get("grade", "Not recorded")),
        _escape(stage.get("checkerExitCode", "Not recorded")),
        counts["pass"], counts["fail"], counts["warn"], len(checks),
        "".join(section_rows), checker_details, warning_html,
    )


def _decision_history(finding):
    history = finding.get("decisionHistory", [])
    if not history:
        return "<p><strong>Decision history:</strong> Not recorded.</p>"
    rows = []
    for event in history:
        rows.append(
            "<tr><td>{}</td><td>{}</td><td>{}</td></tr>".format(
                _escape(event.get("decision", "Not recorded")),
                _escape(event.get("timestamp", "Not recorded")),
                _escape(event.get("rationale", "Not provided")),
            )
        )
    return (
        "<h4>Decision history</h4><table><thead><tr><th>Event</th><th>Timestamp</th>"
        "<th>Rationale</th></tr></thead><tbody>{}</tbody></table>"
    ).format("".join(rows))


def _finding_section(findings):
    if not findings:
        return "<section><h2>Findings, SME decisions, and remediation</h2><p>No findings recorded.</p></section>"
    articles = []
    for finding in findings:
        custom = finding.get("customRemediation")
        approval = finding.get("changePlanApproval") or {}
        implementation = finding.get("implementation") or {}
        verification = implementation.get("verification")
        evidence = finding.get("evidence", [])
        evidence_html = (
            "<ul>{}</ul>".format("".join(
                "<li>{}:{} {}</li>".format(
                    _escape(entry.get("path", "Path not recorded")),
                    _escape(entry.get("line", "line not recorded")),
                    _escape(entry.get("quote", "")),
                ) for entry in evidence
            )) if evidence else "<p>Evidence not recorded.</p>"
        )
        plan_info = (
            "<dl><dt>Approved plan</dt><dd>{}</dd><dt>Plan SHA-256</dt><dd><code>{}</code></dd>"
            "<dt>Plan-set authorization SHA-256</dt><dd><code>{}</code></dd>"
            "<dt>Approval timestamp</dt><dd>{}</dd><dt>Approval rationale</dt><dd>{}</dd></dl>"
            "<p><strong>Plan paths:</strong> {}</p>".format(
                _escape(approval.get("plan", "No approved plan recorded")),
                _escape(approval.get("planSha256", "Not recorded")),
                _escape(approval.get("authorizationSetSha256", "No plan-set hash recorded")),
                _escape(approval.get("approvalTimestamp", "Not recorded")),
                _escape(approval.get("approvalRationale", "Not provided")),
                _escape(", ".join(implementation.get("changedPaths", []))
                        or "No applied paths recorded"),
            ) if approval else "<p><strong>Plan authorization:</strong> Not applicable or not recorded.</p>"
        )
        verification_html = (
            "<p><strong>Per-finding verification:</strong> {} ({})</p>".format(
                _escape(verification.get("status", "status not recorded")),
                _escape(verification.get("verifiedAt", "timestamp not recorded")),
            ) if isinstance(verification, dict) else
            "<p><strong>Per-finding verification:</strong> No separate verification record; "
            "see the persisted final checker and comparison below.</p>"
        )
        custom_html = ""
        if isinstance(custom, dict):
            custom_html = (
                "<h4>Custom remediation</h4><p><strong>Status:</strong> {} &nbsp; "
                "<strong>SHA-256:</strong> <code>{}</code></p><div class=\"proposal\">{}</div>"
            ).format(
                _escape(custom.get("approval", "Not recorded")),
                _escape(custom.get("sha256", "Not recorded")),
                render_markdown(custom.get("text", "")) if custom.get("text") else
                "<p>Custom text not recorded.</p>",
            )
        proposal = finding.get("proposedRemediation")
        articles.append(
            "<article class=\"finding\"><h3>{} <small>{}</small></h3>"
            "<p><strong>Priority:</strong> {} &nbsp; <strong>Score impact:</strong> {}</p>"
            "<p><strong>SME decision:</strong> {} &nbsp; <strong>Implementation:</strong> {}</p>"
            "<p><strong>Decision rationale:</strong> {}</p>"
            "<h4>Evidence</h4>{}<h4>Proposed remediation</h4><div class=\"proposal\">{}</div>"
            "<p><strong>Expected outcome:</strong> {}</p>{}{}{}"
            "</article>"
        ).format(
            _escape(finding.get("findingId", "Finding ID not recorded")),
            _escape(finding.get("criterionRef", "")),
            _escape(finding.get("priority", "Not recorded")),
            _escape(finding.get("scoreImpact", "Not recorded")),
            _escape(finding.get("decision", "PENDING")),
            _escape(finding.get("implementationStatus", "Not recorded")),
            _escape(finding.get("decisionRationale", "Not provided")),
            evidence_html,
            render_markdown(proposal) if proposal else "<p>Not recorded.</p>",
            _escape(finding.get("expectedOutcome", "Not recorded")),
            custom_html,
            plan_info,
            verification_html + _decision_history(finding),
        )
    return "<section><h2>Findings, SME decisions, and remediation</h2>{}</section>".format(
        "".join(articles)
    )


def _comparison_html(comparison, comparison_report):
    if comparison:
        rows = []
        section_rows = []
        for skill_id, record in comparison.items():
            rows.append(
                "<tr><td>{}</td><td>{}/100</td><td>{}/100</td><td>{}</td><td>{}</td><td>{}</td></tr>".format(
                    _escape(skill_id), _escape(record.get("baselineTotal", "Not recorded")),
                    _escape(record.get("postTotal", "Not recorded")),
                    _escape(record.get("totalDelta", "Not recorded")),
                    _escape(record.get("baselineGrade", "Not recorded")),
                    _escape(record.get("postGrade", "Not recorded")),
                )
            )
            for section, baseline in record.get("baselineSections", {}).items():
                section_rows.append(
                    "<tr><td>{}</td><td>{}</td><td>{}</td><td>{}</td><td>{}</td></tr>".format(
                        _escape(skill_id), _escape(section), _escape(baseline),
                        _escape(record.get("postSections", {}).get(section, "Not recorded")),
                        _escape(record.get("sectionDeltas", {}).get(section, "Not recorded")),
                    )
                )
        return (
            "<section><h2>Before-and-after comparison</h2>"
            "<table><thead><tr><th>Skill</th><th>Baseline</th><th>Revised</th><th>Delta</th>"
            "<th>Baseline grade</th><th>Revised grade</th></tr></thead><tbody>{}</tbody></table>"
            "<h3>Section comparison</h3><table><thead><tr><th>Skill</th><th>Section</th>"
            "<th>Baseline</th><th>Revised</th><th>Delta</th></tr></thead><tbody>{}</tbody></table></section>"
        ).format("".join(rows), "".join(section_rows))
    return (
        "<section><h2>Before-and-after comparison</h2><p>Reassessment comparison unavailable: "
        "no applied remediation and no post-assessment are recorded.</p>{}</section>"
    ).format(render_markdown(comparison_report or "Comparison details not recorded."))


def render_consolidated_report(context):
    baseline = _stage_section("Baseline assessment", context.get("baseline", {}),
                              context["weights"])
    post_data = context.get("postAssessment", {})
    post_title = "Final post-remediation assessment"
    if not post_data.get("assessment"):
        post_title = "Final checker results"
    post = _stage_section(post_title, post_data, context["weights"], include_checks=True)
    findings = _finding_section(context.get("findings", []))
    comparison = _comparison_html(
        context.get("comparisons", {}),
        context.get("comparisonReport", ""),
    )
    notices = []
    for notice in context.get("notices", []):
        notices.append("<li>{}</li>".format(_escape(notice)))
    notice_html = (
        "<section><h2>Unavailable or pending information</h2><ul>{}</ul></section>".format(
            "".join(notices)
        ) if notices else
        "<section><h2>Unavailable or pending information</h2><p>None recorded.</p></section>"
    )
    artifact_rows = []
    for artifact in context.get("artifacts", []):
        artifact_rows.append(
            "<tr><td>{}</td><td>{}</td></tr>".format(
                _escape(artifact.get("kind", "Evidence")),
                _escape(artifact.get("path", "Path not recorded")),
            )
        )
    artifacts = (
        "<section><h2>Persisted evidence references</h2><table><thead><tr>"
        "<th>Evidence</th><th>Run-relative path</th></tr></thead><tbody>{}</tbody></table></section>"
    ).format("".join(artifact_rows)) if artifact_rows else ""
    title = "{} — Skill lifecycle assessment".format(context["skillId"])
    document = (
        "<!doctype html>\n<html lang=\"en\"><head><meta charset=\"utf-8\">"
        "<meta name=\"viewport\" content=\"width=device-width, initial-scale=1\">"
        "<title>{}</title><style>"
        "body{{font:16px/1.5 system-ui,sans-serif;margin:0;background:#f5f7fa;color:#17212b}}"
        "main{{max-width:1120px;margin:2rem auto;padding:2rem;background:#fff}}"
        "section{{border-top:1px solid #ccd4dc;padding-top:1rem;margin-top:1.75rem}}"
        "table{{border-collapse:collapse;width:100%;margin:1rem 0;display:block;overflow-x:auto}}"
        "th,td{{border:1px solid #ccd4dc;padding:.45rem .6rem;text-align:left;vertical-align:top}}"
        "th{{background:#eef2f6}}pre{{overflow:auto;background:#f2f4f7;padding:1rem}}"
        "code{{background:#eef2f6;padding:.08rem .25rem;overflow-wrap:anywhere}}"
        ".finding{{border:1px solid #ccd4dc;border-radius:.35rem;padding:1rem;margin:1rem 0}}"
        ".finding h3{{margin-top:0}}.finding small{{color:#506171}}"
        ".proposal{{padding:.5rem 1rem;background:#f7f9fb}}"
        "</style></head><body><main><header><p>Skill lifecycle report</p>"
        "<h1>{}</h1><p><strong>Run:</strong> {} &nbsp; <strong>Skill:</strong> {}</p>"
        "<p><strong>Lifecycle status:</strong> {} &nbsp; <strong>Acceptance benchmark:</strong> {}</p>"
        "</header>{}{}{}{}{}<section><h2>Report generated from persisted evidence</h2>"
        "<p>Assessment, decision, remediation, and checker values below are taken from the run's "
        "validated JSON and Markdown artifacts. Missing values are labeled rather than inferred.</p></section>"
        "{}</main></body></html>"
    ).format(
        _escape(title), _escape(title), _escape(context["runId"]),
        _escape(context["skillId"]), _escape(context.get("lifecycleStatus", "COMPLETED")),
        _escape(context.get("acceptanceBenchmark", "Not supplied")),
        baseline, findings, post, comparison, notice_html, artifacts,
    )
    validate_html_report(document)
    return document


class _DocumentValidator(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.stack = []
        self.errors = []
        self.tags = []

    def handle_starttag(self, tag, attrs):
        self.tags.append(tag)
        if tag not in VOID_TAGS:
            self.stack.append(tag)

    def handle_endtag(self, tag):
        if not self.stack or self.stack[-1] != tag:
            self.errors.append("unexpected closing tag: {}".format(tag))
        else:
            self.stack.pop()

    def handle_decl(self, decl):
        return


def validate_html_report(document):
    if not document.lstrip().lower().startswith("<!doctype html>"):
        raise ValueError("HTML report must begin with an HTML doctype")
    parser = _DocumentValidator()
    try:
        parser.feed(document)
        parser.close()
    except Exception as error:
        raise ValueError("HTML report could not be parsed: {}".format(error))
    if parser.errors or parser.stack:
        raise ValueError("HTML report contains unbalanced markup")
    for required in ("html", "head", "title", "body", "main", "h1", "section"):
        if required not in parser.tags:
            raise ValueError("HTML report is missing required <{}> markup".format(required))
