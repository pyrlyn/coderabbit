package ci

import (
	shared "github.com/pyrlyn/ci/steps"
)

// Called by validate.yml after its check passed, on pull requests and pushes to main.
workflows: sonarcloud: {
	name: "SonarCloud"
	on: {
		workflow_call: secrets: SONAR_TOKEN: required: false // empty for forks, where the scan is skipped
		workflow_dispatch: null
	}
	permissions: contents: "read"
	concurrency: {
		group:                "sonarcloud-${{ github.event.pull_request.number || github.ref }}"
		"cancel-in-progress": true
	}
	jobs: scan: {
		name: "SonarCloud scan"
		// Never expose the organization token to an untrusted fork or bot PR.
		if:                "github.event_name != 'pull_request' || (github.event.pull_request.head.repo.full_name == github.repository && github.actor != 'dependabot[bot]' && github.event.pull_request.user.login != 'dependabot[bot]')"
		"runs-on":         "ubuntu-latest"
		"timeout-minutes": 15
		steps: [{
			uses: shared.#Actions.checkout.ref
			with: {
				"fetch-depth":         0
				"persist-credentials": false
			}
		}, {
			name: "Run the tests and collect coverage"
			run: """
				python3 -m venv "$RUNNER_TEMP/coverage-venv"
				python="$RUNNER_TEMP/coverage-venv/bin/python"
				"$python" -m pip install --quiet --disable-pip-version-check pyyaml==6.0.3 jsonschema==4.25.1 coverage==7.10.6
				"$python" -m coverage run -m unittest discover -s tests
				"$python" -m coverage report --show-missing
				"$python" -m coverage xml
				"""
		}, {
			name: "SonarCloud scan"
			uses: shared.#Actions.sonar.ref
			env: {
				SONAR_TOKEN:    "${{ secrets.SONAR_TOKEN }}"
				SONAR_HOST_URL: "https://sonarcloud.io"
			}
		}]
	}
}
