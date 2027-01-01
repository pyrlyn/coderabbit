package ci

import (
	shared "github.com/pyrlyn/ci/steps"
)

workflows: sync: {
	name: "sync"

	// Syncs the central .coderabbit.yaml into every pyrlyn repository that is neither archived nor
	// a fork (PR with auto-merge on protected default branches). Only a manual run with `dry_run`
	// switched off writes; every other run prints the plan. Needs secret CODERABBIT_SYNC_TOKEN.
	on: {
		push: {
			branches: ["main"]
			paths:    [".coderabbit.yaml", "scripts/sync.py", ".github/workflows/sync.yml"]
		}
		schedule:          [{cron: "41 4 * * *"}]
		workflow_dispatch: inputs: dry_run: {
			description: "Only print what would be deleted, committed and opened"
			type:        "boolean"
			default:     true
		}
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
			run: "python3 scripts/sync.py \"$MODE\""
			env: {
				GH_TOKEN: "${{ secrets.CODERABBIT_SYNC_TOKEN }}"
				MODE:     "${{ github.event_name == 'workflow_dispatch' && !inputs.dry_run && '--apply' || '--dry-run' }}"
			}
		}]
	}
}
