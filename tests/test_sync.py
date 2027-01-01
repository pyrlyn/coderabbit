"""Tests of scripts/sync.py against a small GitHub kept in memory, with no network."""
import base64
import contextlib
import importlib.util
import io
import os
import subprocess
import unittest
from pathlib import Path
from unittest import mock

REPO = Path(__file__).resolve().parent.parent
spec = importlib.util.spec_from_file_location("sync", REPO / "scripts" / "sync.py")
sync = importlib.util.module_from_spec(spec)
with mock.patch.dict(os.environ, {"GH_TOKEN": "none"}):
    spec.loader.exec_module(sync)

CENTRAL = (REPO / sync.TARGET).read_bytes()
STRAY = ".github/.coderabbit.yml"


class GitHub:
    """Answers the calls of sync.api and remembers every write."""

    def __init__(self, **files):
        # Repository name -> branch -> path -> content.
        self.branches = {name.replace("_", "-"): {"main": dict(f)} for name, f in files.items()}
        self.flags = {name: {"archived": False, "fork": False} for name in self.branches}
        self.pulls = {name: [] for name in self.branches}
        self.refuse = {}  # (method, repository, start of the path) -> status code
        self.writes = []

    def __call__(self, method, path, body=None, ok404=False):
        path, _, query = path.partition("?")
        if path == f"/orgs/{sync.ORG}/repos":
            first = query.endswith("&page=1")
            return [{"name": n, "default_branch": "main", **self.flags[n]}
                    for n in self.branches] if first else []
        name, rest = path.removeprefix(f"/repos/{sync.ORG}/").split("/", 1)
        for (m, n, start), code in self.refuse.items():
            if (m, n) == (method, name) and rest.startswith(start):
                raise sync.ApiError(method, path, code, "refused")
        if method != "GET":
            self.writes.append((method, name, rest, (body or {}).get("branch")))
        found = self.answer(method, name, rest, query, body)
        if found is None and not ok404:
            raise sync.ApiError(method, path, 404, "Not Found")
        return found

    def answer(self, method, name, rest, query, body):
        branches = self.branches[name]
        if rest.startswith("contents/"):
            file = rest.removeprefix("contents/")
            files = branches.get(body["branch"] if body else query.removeprefix("ref="), {})
            if method == "DELETE":
                del files[file]
            elif method == "PUT":
                files[file] = base64.b64decode(body["content"])
            elif file not in files:
                return None
            else:
                return {"sha": f"sha-{file}", "content": base64.b64encode(files[file]).decode()}
            return {}
        if rest.startswith("git/"):
            branch = (body or {}).get("ref", rest).rpartition("heads/")[2]
            if method == "GET":
                return {"object": {"sha": "head"}} if branch in branches else None
            branches[branch] = dict(branches["main"])
            return {}
        if method == "POST":
            self.pulls[name].append({"number": 1, "html_url": f"{name}#1"})
            return self.pulls[name][0]
        return self.pulls[name]


class SyncTest(unittest.TestCase):
    def run_sync(self, github, *args):
        """Runs the script and returns its exit code and the line of each repository."""
        merged = subprocess.CompletedProcess([], 0, "", "")
        out = io.StringIO()
        with mock.patch.object(sync, "api", github), contextlib.redirect_stdout(out), \
                mock.patch.object(sync.subprocess, "run", return_value=merged) as self.merge, \
                contextlib.chdir(REPO):
            code = sync.main(list(args))
        return code, out.getvalue()

    def test_an_identical_copy_is_left_alone(self):
        github = GitHub(app={sync.TARGET: CENTRAL})
        code, out = self.run_sync(github, "--apply")
        self.assertEqual(code, 0)
        self.assertIn("app: QUIET up to date", out)
        self.assertEqual(github.writes, [])

    def test_a_missing_copy_arrives_through_a_pull_request(self):
        github = GitHub(app={})
        code, out = self.run_sync(github, "--apply")
        self.assertEqual(code, 0)
        self.assertIn("app: QUIET-PR opened app#1", out)
        self.assertEqual(github.branches["app"]["main"], {})
        self.assertEqual(github.branches["app"][sync.BRANCH], {sync.TARGET: CENTRAL})
        self.merge.assert_called_once()

    def test_a_differing_copy_and_a_stray_file_are_deleted_and_replaced(self):
        github = GitHub(app={sync.TARGET: b"old", STRAY: b"stray", "README.md": b"text"})
        code, out = self.run_sync(github, "--apply")
        self.assertEqual(code, 0)
        self.assertIn(f"DELETED-DIRECT {sync.TARGET}; DELETED-DIRECT {STRAY}", out)
        self.assertEqual(github.branches["app"]["main"], {"README.md": b"text"})
        self.assertEqual(github.branches["app"][sync.BRANCH],
                         {"README.md": b"text", sync.TARGET: CENTRAL})

    def test_a_stray_file_beside_an_identical_copy_needs_no_pull_request(self):
        github = GitHub(app={sync.TARGET: CENTRAL, STRAY: b"stray"})
        self.assertEqual(self.run_sync(github, "--apply")[0], 0)
        self.assertEqual(github.branches["app"], {"main": {sync.TARGET: CENTRAL}})
        self.assertEqual(github.pulls["app"], [])

    def test_a_blocked_deletion_goes_into_the_pull_request(self):
        github = GitHub(app={sync.TARGET: b"old", STRAY: b"stray"})
        refuse = {("DELETE", "app", "contents/"): 409}

        def api(method, path, body=None, ok404=False):
            github.refuse = refuse if body and body.get("branch") == "main" else {}
            return github(method, path, body, ok404)
        code, out = self.run_sync(api, "--apply")
        self.assertEqual(code, 0)
        self.assertIn(f"DIRECT-DELETE-BLOCKED {STRAY}", out)
        self.assertEqual(github.branches["app"]["main"], {sync.TARGET: b"old", STRAY: b"stray"})
        self.assertEqual(github.branches["app"][sync.BRANCH], {sync.TARGET: CENTRAL})

    def test_an_open_pull_request_that_is_current_is_not_touched(self):
        github = GitHub(app={})
        self.run_sync(github, "--apply")
        github.writes.clear()
        code, out = self.run_sync(github, "--apply")
        self.assertEqual(code, 0)
        self.assertIn("app: QUIET-PR waits for its merge app#1", out)
        self.assertEqual(github.writes, [])

    def test_an_open_pull_request_that_is_out_of_date_is_updated(self):
        github = GitHub(app={})
        self.run_sync(github, "--apply")
        github.branches["app"][sync.BRANCH][sync.TARGET] = b"old"
        self.assertIn("app: QUIET-PR updated app#1", self.run_sync(github, "--apply")[1])
        self.assertEqual(github.branches["app"][sync.BRANCH], {sync.TARGET: CENTRAL})

    def test_without_apply_nothing_is_written(self):
        for args in ((), ("--dry-run",)):
            with self.subTest(args=args):
                github = GitHub(app={sync.TARGET: b"old", STRAY: b"stray"}, new={})
                code, out = self.run_sync(github, *args)
                self.assertEqual(code, 0)
                self.assertIn(f"app: WOULD-DELETE {sync.TARGET} on main; "
                              f"WOULD-DELETE {STRAY} on main; WOULD-OPEN a PR", out)
                self.assertIn("new: WOULD-OPEN a PR", out)
                self.assertEqual(github.writes, [])
                self.merge.assert_not_called()

    def test_a_repository_that_cannot_be_reached_is_reported_and_not_written_to(self):
        for code, path in ((404, "pulls"), (403, "contents/"), (409, "git/ref/")):
            with self.subTest(code=code, path=path):
                github = GitHub(closed={sync.TARGET: b"old"}, app={})
                github.refuse = {("GET", "closed", path): code}
                result, out = self.run_sync(github, "--apply")
                self.assertEqual(result, 0)
                self.assertIn("::warning::closed: NOT-REACHABLE", out)
                self.assertIn("1 done, 1 not reachable, 0 failed", out)
                self.assertEqual({name for _, name, *_ in github.writes}, {"app"})

    def test_it_fails_when_no_repository_can_be_reached(self):
        github = GitHub(app={})
        github.refuse = {("GET", "app", ""): 404}
        self.assertEqual(self.run_sync(github)[0], 1)

    def test_a_server_error_fails_the_run_after_the_other_repositories(self):
        github = GitHub(broken={}, app={})
        github.refuse = {("GET", "broken", ""): 500}
        code, out = self.run_sync(github, "--apply")
        self.assertEqual(code, 1)
        self.assertIn("::error::broken:", out)
        self.assertIn("app: QUIET-PR opened", out)

    def test_a_rate_limit_is_an_error_and_not_an_unreachable_repository(self):
        def api(method, path, body=None, ok404=False):
            if "/repos/" in path:
                raise sync.ApiError(method, path, 403, "API rate limit exceeded")
            return GitHub(app={})(method, path, body, ok404)
        code, out = self.run_sync(api, "--apply")
        self.assertEqual(code, 1)
        self.assertIn("1 failed", out)

    def test_forks_archived_and_excluded_repositories_are_skipped(self):
        github = GitHub(fork={}, old={}, rtok_net={}, coderabbit={}, app={})
        github.flags["fork"]["fork"] = True
        github.flags["old"]["archived"] = True
        code, out = self.run_sync(github, "--apply")
        self.assertEqual(code, 0)
        self.assertIn("1 done, 0 not reachable, 0 failed", out)
        self.assertEqual({name for _, name, *_ in github.writes}, {"app"})


if __name__ == "__main__":
    unittest.main()
