package ci

import (
	"github.com/pyrlyn/ci/pipeline"
	shared "github.com/pyrlyn/ci/steps"
)

// Validates .coderabbit.yaml against the CodeRabbit schema and asserts quiet mode.
//
// Order: `validate`, then the SonarCloud scan (sonarcloud.yml), which runs only if it passed.
// A pull request starts this once, when it is opened or marked ready for review; drafts and later
// pushes start nothing. Comment `/ci` or `run ci` on the pull request to run it for the last commit
// (ci-command.yml). GitHub does not count such a run on the pull request, so `manual-result` copies
// its result to the commit.
workflows: validate: {
	name: "validate"
	on: {
		push: branches: ["main"]
		pull_request: {
			branches: ["main"]
			types:    pipeline.#PullRequestTypes
		}
		workflow_dispatch: null
	}
	permissions: {}
	concurrency: pipeline.#Concurrency & {#prefix: "validate", #push: "ref", "cancel-in-progress": "${{ github.event_name != 'push' }}"}
	jobs: {
		workflows: pipeline.#Generated
		validate: {
			if:                pipeline.#NotDraft
			"runs-on":         "ubuntu-latest"
			"timeout-minutes": 10
			permissions: contents: "read"
			steps: [{
				uses: shared.#Actions.checkout.ref
				with: "persist-credentials": false
			}, {
				run: "python3 -m pip install --quiet pyyaml==6.0.3 jsonschema==4.25.1"
			}, {
				run: "python3 scripts/validate.py"
			}, {
				run: "python3 -m unittest discover -s tests"
			}]
		}
		sonar: {
			needs: ["workflows", "validate"]
			permissions: contents: "read"
			uses: "./.github/workflows/sonarcloud.yml"
			secrets: SONAR_TOKEN: "${{ secrets.SONAR_TOKEN }}"
		}
		"manual-result": pipeline.#ManualResult & {needs: ["workflows", "validate", "sonar"]}
	}
}
