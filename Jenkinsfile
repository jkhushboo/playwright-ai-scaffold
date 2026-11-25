// Jenkins pipeline with the same shape as .github/workflows/playwright.yml:
// meta -> smoke gate -> sharded ui + api -> merge reports -> triage.
// Adjust per client: the agent label, the credential ids below, TEST_ENV and
// shardTotal. Credentials are Jenkins "secret text" entries.
pipeline {
    agent any

    environment {
        TEST_ENV     = 'qa' // config/environments/<TEST_ENV>.json
        APP_USERNAME = credentials('qe-app-username')
        APP_PASSWORD = credentials('qe-app-password')
        API_TOKEN    = credentials('qe-api-token')
        CI = 'true' // playwright.config.ts adds the "blob" reporter when this is set
    }

    stages {
        stage('Install') {
            steps {
                // Workspaces are reused between builds: without this, a build that fails early
                // (e.g. at the smoke gate) would triage and archive the PREVIOUS build's results.
                sh 'rm -f test-results/results*.json heal-report.json script-review-report.json'
                sh 'npm ci'
                sh 'npx playwright install --with-deps chromium'
            }
        }

        stage('Framework self-tests (meta) and static gates') {
            // No app dependency - runs even if the target environment is down.
            steps {
                sh 'npx tsc --noEmit'
                sh 'npm run test:meta'
                sh 'npm run ai:sync -- --check'
                sh 'npm run dsl:validate'
                sh 'npm run verify-generated -- --check'
                sh 'npm run locator-probe -- --check --all'
                // Static review of the shipped scripts: error-level findings fail the build.
                sh 'npm run review-scripts -- --strict'
                // Generated learned-patterns files must match .learnings/patterns/.
                sh 'npm run learn-publish -- --check'
                // Spider team memory (needs python3 on the agent): installed copy current,
                // its tests green, no secrets or personal data in spider/.
                sh 'npm run spider:sync -- --check'
                sh 'npm run spider:test'
                sh 'npm run spider:check'
            }
        }

        stage('Smoke gate') {
            // Must pass before the ui + api suites are allowed to run.
            steps {
                // Its own results file, so an outage at the gate is triaged by the healer too.
                withEnv(['QE_RESULTS_FILE=test-results/results-smoke.json']) {
                    sh 'npm run test:smoke'
                }
            }
        }

        stage('UI + API suites') {
            // One Playwright process with parallel workers. Running several --shard processes in
            // ONE workspace races on test-results/, blob-report/, playwright-report/ and .auth/
            // (each run clears or rewrites them). To fan out across machines instead, run each
            // shard on its own agent (own workspace: unstash the checkout, run with
            // --shard=i/n and QE_RESULTS_FILE=test-results/results-i.json, stash blob-report/),
            // then merge the stashed blob reports in the next stage.
            steps {
                withEnv(['QE_RESULTS_FILE=test-results/results-1.json']) {
                    sh "npx playwright test --project=api --project='ui*' --workers=4"
                }
            }
        }

        stage('Heal gate (generated specs)') {
            // The suites passed - but an @generated spec that passed only on retry, or is
            // quarantined, still blocks the build unless it records // heal-accepted: <reason>.
            steps {
                sh 'npm run heal-analyze -- test-results/results-1.json'
                sh 'npm run heal-gate -- heal-report.json'
            }
        }

        stage('Merge reports') {
            // Combine each shard's blob report into one HTML report.
            steps {
                sh 'npx playwright merge-reports --reporter=html ./blob-report'
            }
        }

        stage('Analyze skill signals') {
            // All 4 shards from the previous stage ran via Groovy `parallel`
            // in this SAME workspace (agent any, one node), so - unlike the
            // GitHub Actions matrix (separate ephemeral VMs per shard, see
            // playwright.yml) - every shard's .flaky-trend/ run file is
            // already sitting right here on disk; nothing to download or
            // merge. This stage just runs the actual aggregation step so the
            // continuous-improvement loop's flaky signal reaches
            // skill-attention-report.json instead of only existing as
            // unread shard files, which is what the old
            // `archiveArtifacts artifacts: 'flaky-trend.json'` line below
            // used to silently miss (that path was the pre-sharding legacy
            // single file, not the .flaky-trend/ directory the reporter
            // actually writes now - see FlakyQuarantineReporter.ts).
            steps {
                sh 'npm run analyze-skills -- --days 30'
            }
        }
    }

    post {
        success {
            // Jenkins re-runs: this build is green. If an earlier build on this branch failed, the
            // edits made since then are the fixes for it, so capture them LINKED to that failure
            // (needs the Copy Artifact plugin; every step is optional - no plugin or no earlier
            // failure just means the edits are captured without the failure link).
            // NOTE: on Jenkins the captured events are only ARCHIVED with the build. Nothing here pushes them
            // anywhere (no credentials are assumed). To feed the shared store, either use the GitHub workflow
            // .github/workflows/learning.yml (it captures from git, which is where the fixes live), or add a
            // step that copies learning-events/*.json into the qe-learning data branch or your central store.
            script {
                try {
                    copyArtifacts(projectName: env.JOB_NAME, selector: lastFailed(), filter: 'heal-report.json', target: 'prev-heal', optional: true)
                } catch (err) {
                    echo "Copy Artifact plugin not available - capturing without a failure link."
                }
            }
            sh '''
                BASE=${CHANGE_TARGET:-main}
                git fetch origin "$BASE" >/dev/null 2>&1 || true
                HEAL=""
                [ -f prev-heal/heal-report.json ] && HEAL="--heal-report prev-heal/heal-report.json"
                npm run learn-capture -- --range "origin/$BASE..HEAD" --write --out-dir learning-events --summary $HEAL || echo "learn-capture skipped."
            '''
            archiveArtifacts artifacts: 'learning-events/**', allowEmptyArchive: true
        }
        always {
            // Failure triage. Runs in post{} so it still happens when a shard failed
            // (which is exactly when it is needed). Diagnosis only; nothing is edited.
            sh '''
                if ls test-results/results-*.json >/dev/null 2>&1; then
                    npm run heal-analyze -- test-results/results-*.json || echo "heal-analyze failed - see the output above."
                else
                    echo "No results files to analyze."
                fi
            '''
            archiveArtifacts artifacts: 'heal-report.json', allowEmptyArchive: true
            archiveArtifacts artifacts: 'script-review-report.json', allowEmptyArchive: true
            archiveArtifacts artifacts: 'test-results/results-*.json', allowEmptyArchive: true
            archiveArtifacts artifacts: 'playwright-report/**', allowEmptyArchive: true
            archiveArtifacts artifacts: '.flaky-trend/**', allowEmptyArchive: true
            archiveArtifacts artifacts: 'skill-attention-report.json', allowEmptyArchive: true
        }
    }
}
