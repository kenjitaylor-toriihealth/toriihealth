#!/usr/bin/env python3
"""Post (or update) the single auto-review comment on a pull request.

Called by .github/workflows/claude-review.yml after the site checks and Claude's review.
The comment is found by a hidden marker and edited on every push, so a pull request
keeps one review comment instead of one per push.

Environment:
  GH_TOKEN          token with pull-requests: write
  GITHUB_REPOSITORY owner/repo
  PR_NUMBER         pull request number
  HEAD_SHA          commit that was reviewed
  CLAUDE_OUTCOME    outcome of the Claude step (success / failure / skipped)
  CLAUDE_OUTPUT     Claude's structured output (JSON with verdict and review_markdown)
  RUN_URL           link to the workflow run
Argument: path to the site-check report (Markdown).
"""

import json
import os
import sys
import urllib.error
import urllib.request

MARKER = "<!-- toriihealth-auto-review -->"
MAX_BODY = 65000  # GitHub's limit is 65536 characters

VERDICTS = {
    "ready": "✅ **Ready to merge** — no problems found that need action.",
    "needs_fixes": "❌ **Fix before merging** — see below.",
    "content_alert": "🚨 **Content alert** — the article differs from the newsletter in a way that could mislead readers. See below.",
}


def api(method, path, data=None):
    base = os.environ.get("GITHUB_API_URL", "https://api.github.com")
    req = urllib.request.Request(base + path, method=method,
                                 data=json.dumps(data).encode() if data is not None else None)
    req.add_header("Authorization", "Bearer " + os.environ["GH_TOKEN"])
    req.add_header("Accept", "application/vnd.github+json")
    req.add_header("X-GitHub-Api-Version", "2022-11-28")
    if data is not None:
        req.add_header("Content-Type", "application/json")
    with urllib.request.urlopen(req, timeout=30) as resp:
        body = resp.read()
        return json.loads(body) if body else None


def find_existing(repo, pr):
    page = 1
    while True:
        comments = api("GET", f"/repos/{repo}/issues/{pr}/comments?per_page=100&page={page}")
        for c in comments:
            if (c.get("body") or "").startswith(MARKER) and (c.get("user") or {}).get("type") == "Bot":
                return c["id"]
        if len(comments) < 100:
            return None
        page += 1


def main():
    report_path = sys.argv[1] if len(sys.argv) > 1 else "site-check-report.md"
    try:
        with open(report_path, encoding="utf-8") as f:
            report = f.read().strip()
    except OSError:
        report = "⚠️ The automated site checks did not produce a report. See the workflow log."

    outcome = os.environ.get("CLAUDE_OUTCOME", "")
    review, verdict = None, None
    raw = os.environ.get("CLAUDE_OUTPUT", "").strip()
    if raw:
        try:
            data = json.loads(raw)
            review = (data.get("review_markdown") or "").strip() or None
            verdict = data.get("verdict")
        except ValueError:
            review = None

    sha = os.environ.get("HEAD_SHA", "")[:7]
    run_url = os.environ.get("RUN_URL", "")
    parts = [MARKER, "## 🤖 Claude auto review",
             f"<sub>Commit `{sha}` · [workflow run]({run_url}) · this comment is updated on every push</sub>", ""]
    if review:
        if verdict in VERDICTS:
            parts += [VERDICTS[verdict], ""]
        parts += [review, "", "---", "<details><summary>Automated site checks (full report)</summary>", "", report, "", "</details>"]
    else:
        parts += [f"⚠️ Claude's review did not run this time (step outcome: `{outcome or 'unknown'}`). "
                  "The automated site checks below still ran. Re-run the workflow, or comment `@claude review this PR`.",
                  "", report]
    body = "\n".join(parts)
    if len(body) > MAX_BODY:
        body = body[: MAX_BODY - 200] + "\n\n…(truncated — see the workflow run's summary for the full report)\n"
        if "<details>" in body and "</details>" not in body.split("<details>")[-1]:
            body += "\n</details>\n"

    repo = os.environ["GITHUB_REPOSITORY"]
    pr = os.environ["PR_NUMBER"]
    try:
        existing = find_existing(repo, pr)
        if existing:
            api("PATCH", f"/repos/{repo}/issues/comments/{existing}", {"body": body})
            print(f"Updated review comment {existing}")
        else:
            c = api("POST", f"/repos/{repo}/issues/{pr}/comments", {"body": body})
            print(f"Created review comment {c['id']}")
    except urllib.error.HTTPError as e:
        print(f"GitHub API error {e.code}: {e.read().decode(errors='replace')[:500]}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
