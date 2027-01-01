#!/usr/bin/env python3
"""Sync the central .coderabbit.yaml into the pyrlyn repositories, except archived ones and forks.

Without --apply it is a dry run: it reads, prints what it would do and writes nothing.

For each repository: own .coderabbit.yaml that differs from central, and stray variants
(.coderabbit.yml, .github/.coderabbit.yaml, .github/.coderabbit.yml), are deleted by a direct
commit to the default branch. If a ruleset blocks that, the deletion goes into the sync PR
(no bypass). The central file is then added via PR chore/sync-coderabbit-config with squash
auto-merge. Identical repos are skipped, and so are repositories the token cannot reach.
"""
import argparse
import base64
import json
import os
import subprocess
import sys
import urllib.error
import urllib.request

ORG = os.environ.get("ORG", "pyrlyn")
SELF = os.environ.get("GITHUB_REPOSITORY", f"{ORG}/coderabbit").split("/")[1]
# Repositories the sync must never touch.
EXCLUDE = {"rtok-net"}
BRANCH = "chore/sync-coderabbit-config"
TARGET = ".coderabbit.yaml"
STRAY = [".coderabbit.yml", ".github/.coderabbit.yaml", ".github/.coderabbit.yml"]
TITLE = "chore: sync central CodeRabbit config"
BODY = f"Synced automatically from {ORG}/{SELF} (scripts/sync.py). Do not edit `{TARGET}` here."


class ApiError(RuntimeError):
    def __init__(self, method, path, code, message):
        super().__init__(f"{method} {path}: {code} {message}")
        self.code = code
        self.limited = "rate limit" in message.lower()


class Unreachable(Exception):
    """The token may not do this in the repository; nothing was written there."""


def api(method, path, body=None, ok404=False):
    req = urllib.request.Request(
        f"https://api.github.com{path}", method=method,
        data=json.dumps(body).encode() if body is not None else None,
        headers={"Authorization": f"Bearer {os.environ['GH_TOKEN']}",
                 "Accept": "application/vnd.github+json",
                 "X-GitHub-Api-Version": "2022-11-28"})
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            data = r.read()
            return json.loads(data) if data else {}
    except urllib.error.HTTPError as e:
        if ok404 and e.code == 404:
            return None
        raise ApiError(method, path, e.code, e.read().decode(errors="replace")[:300]) from e


def repos():
    page = 1
    while True:
        batch = api("GET", f"/orgs/{ORG}/repos?type=all&per_page=100&page={page}")
        if not batch:
            return
        yield from (r for r in batch if not r["archived"] and not r["fork"] and r["name"] != SELF
                    and r["name"] not in EXCLUDE)
        page += 1


def get_file(repo, path, ref):
    return api("GET", f"/repos/{ORG}/{repo}/contents/{path}?ref={ref}", ok404=True)


def is_central(file, content):
    return bool(file) and base64.b64decode(file["content"]) == content


def delete(repo, branch, path, sha):
    api("DELETE", f"/repos/{ORG}/{repo}/contents/{path}",
        {"message": f"chore: drop {path} (central CodeRabbit config)", "branch": branch,
         "sha": sha})


def delete_direct(repo, default, path, sha):
    """Delete a config directly on the default branch; None on success, reason if blocked."""
    try:
        delete(repo, default, path, sha)
        return None
    except ApiError as e:
        if e.limited or e.code not in (403, 409, 422):
            raise
        return str(e)


def look(repo, default, content):
    """Everything the sync needs to know, read before the first write.

    Returns the configs to delete as (path, sha), whether the central file is missing, the head of
    the default branch and the open sync PR.
    """
    try:
        head = api("GET", f"/repos/{ORG}/{repo}/git/ref/heads/{default}")["object"]["sha"]
        cur = get_file(repo, TARGET, default)
        central = is_central(cur, content)
        drop = [(TARGET, cur["sha"])] if cur and not central else []
        drop += [(p, f["sha"]) for p in STRAY if (f := get_file(repo, p, default))]
        pulls = api("GET", f"/repos/{ORG}/{repo}/pulls?state=open&head={ORG}:{BRANCH}")
    except ApiError as e:
        if e.code == 409:
            raise Unreachable("the repository is empty") from e
        if e.limited or e.code not in (403, 404):
            raise
        raise Unreachable(str(e)) from e
    return drop, not central, head, pulls[0] if pulls else None


def sync(repo, default, content, apply):
    drop, missing, head, pull = look(repo, default, content)
    if not drop and not missing:
        return "QUIET up to date"
    if pull and is_central(get_file(repo, TARGET, BRANCH), content) \
            and not any(get_file(repo, p, BRANCH) for p in STRAY):
        # Moving the branch again would close the PR and open the same one anew.
        return f"QUIET-PR waits for its merge {pull['html_url']}"
    if not apply:
        plan = [f"WOULD-DELETE {path} on {default}" for path, _ in drop]
        return "; ".join(plan + [f"WOULD-UPDATE {pull['html_url']}" if pull else "WOULD-OPEN a PR"])

    log = []
    # 1) Own configs that differ from central, and stray variants: direct delete on default.
    pending = []  # deletions that were blocked and go into the PR instead
    for path, sha in drop:
        reason = delete_direct(repo, default, path, sha)
        if reason:
            log.append(f"DIRECT-DELETE-BLOCKED {path}: {reason}")
            pending.append(path)
        else:
            log.append(f"DELETED-DIRECT {path}")
    if len(pending) < len(drop):
        head = api("GET", f"/repos/{ORG}/{repo}/git/ref/heads/{default}")["object"]["sha"]
        if not missing and not pending:
            return "; ".join(log + ["QUIET up to date"])
    # 2) Central quiet config (plus blocked deletions) via PR with auto-merge.
    if api("GET", f"/repos/{ORG}/{repo}/git/ref/heads/{BRANCH}", ok404=True):
        api("PATCH", f"/repos/{ORG}/{repo}/git/refs/heads/{BRANCH}", {"sha": head, "force": True})
    else:
        api("POST", f"/repos/{ORG}/{repo}/git/refs", {"ref": f"refs/heads/{BRANCH}", "sha": head})
    for path in pending:
        if path == TARGET:
            continue  # overwritten below
        delete(repo, BRANCH, path, get_file(repo, path, BRANCH)["sha"])
    f = get_file(repo, TARGET, BRANCH)
    body = {"message": TITLE, "branch": BRANCH, "content": base64.b64encode(content).decode()}
    if f:
        body["sha"] = f["sha"]
    api("PUT", f"/repos/{ORG}/{repo}/contents/{TARGET}", body)
    pulls = api("GET", f"/repos/{ORG}/{repo}/pulls?state=open&head={ORG}:{BRANCH}")
    if pulls:
        return "; ".join(log + [f"QUIET-PR updated {pulls[0]['html_url']}"])
    pr = api("POST", f"/repos/{ORG}/{repo}/pulls",
             {"title": TITLE, "head": BRANCH, "base": default, "body": BODY})
    res = subprocess.run(["gh", "pr", "merge", str(pr["number"]), "--auto", "--squash",
                          "-R", f"{ORG}/{repo}"], capture_output=True, text=True)
    note = "" if res.returncode == 0 else f" (auto-merge not enabled: {res.stderr.strip()})"
    return "; ".join(log + [f"QUIET-PR opened {pr['html_url']}{note}"])


def main(argv=None):
    parser = argparse.ArgumentParser(description="Sync .coderabbit.yaml into the repositories.")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--dry-run", action="store_true", help="print what would happen; the default")
    mode.add_argument("--apply", action="store_true", help="delete, commit and open pull requests")
    apply = parser.parse_args(argv).apply
    with open(TARGET, "rb") as f:
        content = f.read()
    failed = unreachable = done = 0
    print("Applying." if apply else "Dry run: nothing is written. Use --apply to write.")
    for r in repos():
        try:
            print(f"{r['name']}: {sync(r['name'], r['default_branch'], content, apply)}")
            done += 1
        except Unreachable as e:
            unreachable += 1
            print(f"::warning::{r['name']}: NOT-REACHABLE {e}")
        except Exception as e:  # keep going, report at the end
            failed += 1
            print(f"::error::{r['name']}: {e}")
    print(f"{done} done, {unreachable} not reachable, {failed} failed")
    if unreachable and not done and not failed:
        print("::error::No repository could be reached; check the token.")
        return 1
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
