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
  CHANGED_FILES     TSV of "status<TAB>path" lines for the files in the pull request (optional)
  NETLIFY_SITE      Netlify site name, used for the Deploy Preview links (default: toriihealth-site)
Argument: path to the site-check report (Markdown).
"""

import html
import json
import os
import re
import sys
import urllib.error
import urllib.request

MARKER = "<!-- toriihealth-auto-review -->"
MAX_BODY = 65000  # GitHub's limit is 65536 characters
LIVE_ORIGIN = "https://toriihealth.org"
MAX_PREVIEW_ROWS = 20

# Shared files that change how other pages look: when one of these is in the pull request,
# the table also lists a few typical pages to open. "{newest_article}" = the first card on /education.
SHARED_FILE_PAGES = [
    (re.compile(r"^(partials/|assets/css/(styles|base)\.css$|assets/js/include-partials\.js$|assets/fonts/)"),
     ["/", "/primary-specialty-medicine", "/education", "{newest_article}", "/contact"]),
    (re.compile(r"^assets/css/article\.css$"), ["{newest_article}"]),
    (re.compile(r"^assets/css/site\.css$"), ["/", "/primary-specialty-medicine", "/our-story", "/faq"]),
    (re.compile(r"^assets/css/home\.css$"), ["/"]),
]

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


def page_path(rel):
    """URL path of an HTML page in the repository, or None if the file is not a page."""
    rel = rel.replace("\\", "/")
    if not re.search(r"\.html?$", rel, re.I):
        return None
    if rel.startswith((".", "partials/", "pr-notes/")) or re.search(r"(^|/)[^/]*_files/|^education/glp1_supplements/", rel):
        return None
    path = "/" + re.sub(r"\.html?$", "", rel, flags=re.I).lower()  # Netlify serves pages without the extension, lowercased
    if path == "/index" or path.endswith("/index"):
        path = path[: -len("index")]
    return path


def file_for_path(path):
    """Repository file for a URL path (the reverse of page_path), or None."""
    base = "index" if path == "/" else path.strip("/")
    for ext in (".html", ".htm"):
        if os.path.isfile(base + ext):
            return base + ext
    return None


def page_title(rel):
    """Short label for a page: its <h1>, else its <title> without the site name."""
    if rel == "index.html":
        return "Home"
    if rel == "education.html":
        return "Education (article list)"
    try:
        with open(rel, encoding="utf-8", errors="replace") as f:
            text = f.read(400000)
    except OSError:
        return rel
    for pat in (r"<h1[^>]*>(.*?)</h1>", r"<title[^>]*>(.*?)</title>"):
        m = re.search(pat, text, re.I | re.S)
        if m:
            t = html.unescape(re.sub(r"<[^>]+>", " ", m.group(1)))
            t = re.sub(r"\s+", " ", t).strip()
            t = re.sub(r"\s*[—|–-]\s*Torii Health\s*$", "", t)
            if t:
                return t[:90] + ("…" if len(t) > 90 else "")
    return rel


def newest_article():
    """URL path of the first card on /education (the newest article), or None."""
    try:
        with open("education.html", encoding="utf-8", errors="replace") as f:
            m = re.search(r'class="blog-item-link"\s+href="(?:https?://(?:www\.)?toriihealth\.org)?(/education/[^"#?]+)"', f.read())
    except OSError:
        return None
    return m.group(1).rstrip("/").lower() if m else None


def preview_section():
    """Markdown table of the pages to open in the Netlify Deploy Preview ('' when there are none)."""
    pr = os.environ.get("PR_NUMBER", "")
    tsv = os.environ.get("CHANGED_FILES", "")
    if not pr or not tsv or not os.path.isfile(tsv):
        return ""
    site = os.environ.get("NETLIFY_SITE", "").strip() or "toriihealth-site"
    preview = f"https://deploy-preview-{pr}--{site}.netlify.app"

    rows, seen, shared, removed = [], set(), [], []
    with open(tsv, encoding="utf-8") as f:
        for line in f:
            parts = line.rstrip("\n").split("\t")
            if len(parts) < 2:
                continue
            status, rel = parts[0].strip().lower(), parts[-1].strip()
            for pat, _ in SHARED_FILE_PAGES:
                if pat.search(rel):
                    shared.append(rel)
            path = page_path(rel)
            if not path or path in seen:
                continue
            seen.add(path)
            if status == "removed":
                removed.append(path)
                continue
            is_new = status in ("added", "copied", "renamed")  # a renamed page has a new URL: nothing to compare on the live site
            rows.append((0 if is_new else (1 if path.startswith("/education/") else 2), path, path, rel, is_new, "changed"))

    if shared:
        newest = newest_article()
        for pat, paths in SHARED_FILE_PAGES:
            if not any(pat.search(r) for r in shared):
                continue
            for p in paths:
                p = newest if p == "{newest_article}" else p
                order = len(rows)  # keep the order of SHARED_FILE_PAGES (Home first)
                if not p or p in seen:
                    continue
                rel = file_for_path(p)
                if not rel:
                    continue
                seen.add(p)
                rows.append((3, f"{order:04d}", p, rel, False, "shared"))

    if not rows and not removed:
        return ""
    rows.sort(key=lambda r: (r[0], r[1]))  # new pages, changed articles, other changed pages, then pages using shared files
    out = ["### 🔍 Pages to check in the Deploy Preview",
           f"Preview site: {preview} (Netlify rebuilds it a minute or two after each push; if a page "
           "says \"Page not found\", wait for Netlify's ✅ comment and reload).", "",
           "| Page | Preview | Live site now |", "|---|---|---|"]
    for _, _, path, rel, is_new, why in rows[:MAX_PREVIEW_ROWS]:
        label = page_title(rel).replace("|", "\\|")
        if is_new:
            label = "🆕 " + label
        elif why == "shared":
            label += " <sub>(uses a changed shared file" + (", old-style page" if rel.startswith("contact") else "") + ")</sub>"
        live = "— (new page)" if is_new else f"[{path}]({LIVE_ORIGIN}{path})"
        out.append(f"| {label} | [{path}]({preview}{path}) | {live} |")
    if len(rows) > MAX_PREVIEW_ROWS:
        out.append(f"\n…and {len(rows) - MAX_PREVIEW_ROWS} more changed pages (see the Files changed tab).")
    if shared:
        out.append("\nShared files changed (" + ", ".join(f"`{r}`" for r in sorted(set(shared))[:6]) +
                   "): check each page on a phone-width window too.")
    if removed:
        out.append("\nRemoved pages (should now redirect or return \"Page not found\"): " +
                   ", ".join(f"[{p}]({preview}{p})" for p in removed[:10]))
    return "\n".join(out)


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
    try:
        pages = preview_section()
    except Exception as e:  # the links are a convenience: never let them stop the review comment
        print(f"Could not build the Deploy Preview links: {e}", file=sys.stderr)
        pages = ""
    pages_block = [pages, ""] if pages else []
    if review:
        if verdict in VERDICTS:
            parts += [VERDICTS[verdict], ""]
        parts += [review, ""] + pages_block + ["---", "<details><summary>Automated site checks (full report)</summary>", "", report, "", "</details>"]
    else:
        parts += [f"⚠️ Claude's review did not run this time (step outcome: `{outcome or 'unknown'}`). "
                  "The automated site checks below still ran. Re-run the workflow, or comment `@claude review this PR`.",
                  ""] + pages_block + [report]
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
