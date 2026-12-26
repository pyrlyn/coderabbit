package ci

import (
	shared "github.com/pyrlyn/ci/steps"
)

workflows: sync: {
	name: "sync"

	// Syncs the central .coderabbit.yaml into every non-archived pyrlyn repository
	// (PR with auto-merge on protected default branches). Needs secret CODERABBIT_SYNC_TOKEN.
	on: {
		push: {
			branches: ["main"]
			paths:    [".coderabbit.yaml", "scripts/sync.py", ".github/workflows/sync.yml"]
		}
		schedule:          [{cron: "41 4 * * *"}]
		workflow_dispatch: null
	}
	permissions: {}
	concurrency: {
		group:                "sync"
		"cancel-in-progress": false
	}
	jobs: sync: {
		"runs-on":         "ubuntu-latest"
		"timeout-minutes": 20
		permissions: contents: "read"
		steps: [{
			uses: shared.#Actions.checkout.ref
			with: "persist-credentials": false
		}, {
			run: "python3 scripts/sync.py"
			env: GH_TOKEN: "${{ secrets.CODERABBIT_SYNC_TOKEN }}"
		}]
	}
}
