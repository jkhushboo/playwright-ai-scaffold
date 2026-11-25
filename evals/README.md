# Agent evals

Deterministic scoring of what the agents produce on known cases, so a change to an
agent, prompt, skill or learned pattern is measured instead of assumed. No model
grades another model: every check is a command or a regex.

| Case | Agent | Required (score 0 if any fails) | Weighted |
| --- | --- | --- | --- |
| `tc004-ui` | script-generator | spec tagged `@tc:TC-004`, typecheck, review (incl. @generated gate), runs green | @generated marker, no sleeps/networkidle/force, page objects only, verifies the item was not created, fixtures import |
| `createtoken-api` | api-test-generator | spec tagged `@op:createToken`, typecheck, review, runs green | contract asserted, 401 case, no literal credentials, @generated |
| `tc004-dsl` | step-parser | DSL exists, schema + TRC-001 coverage | testCaseId, step 3 represented, reuses DashboardPage |

```bash
npm run evals -- --runner replay --candidate good     # harness self-test: reference outputs score 1
npm run evals -- --runner replay --candidate bad --case tc004-ui --skip run   # ... and a bad one scores 0
npm run evals -- --runner claude --update-baseline    # first live run: sets evals/baseline.json
npm run evals -- --runner claude --compare evals/baseline.json   # later: fail on any regression
```

Runners are command templates in `config.json` (`{prompt}`, `{agent}`); adjust the CLI
flags to the versions on your CI image. Each run copies the repo into a temp workspace,
copies `cases/<id>/input/`, runs the agent (or copies `cases/<id>/candidates/<name>/` for
replay), then scores. Results record the agent manifest's `promptVersion` and `patternIds`,
which `learn-efficacy` and the optional `publishRequiresEval` gate read.

Add cases from real client work: when a generated test needed a hand fix in review, freeze
its input as a new case so the fix is measured from then on. Aim for 3-5 per agent.
