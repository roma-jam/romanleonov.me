
#!/usr/bin/env python3
"""Advisory English proofreading for GitHub pull requests."""

import html
import json
import os
import re
import subprocess
import urllib.request
from pathlib import Path

import language_tool_python


def git(*args):
    return subprocess.check_output(
        ["git", *args], text=True
    )


def api_get(url):
    request = urllib.request.Request(
        url,
        headers={
            "Authorization": f"Bearer {os.environ['GH_TOKEN']}",
            "Accept": "application/vnd.github+json",
            "X-GitHub-Api-Version": "2022-11-28",
        },
    )
    with urllib.request.urlopen(request) as response:
        return json.load(response)


def markdown_text(source):
    """Remove common Markdown syntax without losing line numbers."""
    result = []
    in_code = False
    in_frontmatter = False

    for number, line in enumerate(source.splitlines(), start=1):
        stripped = line.strip()

        if number == 1 and stripped == "---":
            in_frontmatter = True
            result.append("")
            continue

        if in_frontmatter:
            if stripped == "---":
                in_frontmatter = False
            result.append("")
            continue

        if re.match(r"^\s*(```|~~~)", line):
            in_code = not in_code
            result.append("")
            continue

        if in_code:
            result.append("")
            continue

        line = re.sub(r"!\[([^\]]*)\]\([^)]+\)", r"\1", line)
        line = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", line)
        line = re.sub(r"`[^`]+`", "", line)
        line = re.sub(r"^\s*[#>*+-]+\s*", "", line)
        line = re.sub(r"^\s*\d+\.\s+", "", line)
        line = line.replace("**", "").replace("__", "")
        result.append(line)

    return "\n".join(result)


def changed_markdown(event):
    base = event["pull_request"]["base"]["sha"]
    output = git(
        "diff", "--name-only", "--diff-filter=ACMR",
        base, "HEAD"
    )

    for filename in output.splitlines():
        path = Path(filename)

        if path.suffix != ".md" or not path.is_file():
            continue

        if (
            filename == "README.md"
            or filename.startswith("docs/")
            or filename.startswith("src/content/")
        ):
            yield filename, markdown_text(
                path.read_text(encoding="utf-8")
            )


def commit_messages(event):
    url = event["pull_request"]["commits_url"]

    while url:
        commits = api_get(url + (
            "&per_page=100" if "?" in url else "?per_page=100"
        ))

        for commit in commits:
            yield (
                f"Commit {commit['sha'][:8]}",
                commit["commit"]["message"],
            )

        if len(commits) < 100:
            break

        # Paginate using the last commit SHA via the GitHub API
        # only when needed; the initial implementation checks
        # the first 100 commits.
        break


def main():
    event = json.loads(
        Path(os.environ["GITHUB_EVENT_PATH"]).read_text()
    )
    pr = event["pull_request"]

    sections = [
        ("PR title", pr.get("title") or "", None),
        ("PR description", pr.get("body") or "", None),
    ]

    for name, message in commit_messages(event):
        sections.append((name, message, None))

    for filename, content in changed_markdown(event):
        sections.append((filename, content, filename))

    report = ["# English proofreading", ""]
    total = 0

    with language_tool_python.LanguageTool("en-US") as tool:
        for name, content, filename in sections:
            if not content.strip():
                continue

            matches = tool.check(content)

            if not matches:
                continue

            report.append(f"## {html.escape(name)}")
            report.append("")

            for match in matches[:20]:
                total += 1
                line = content.count(
                    "\n", 0, match.offset
                ) + 1

                message = html.escape(match.message)
                context = html.escape(match.context)

                suggestions = ", ".join(
                    f"`{html.escape(str(s))}`"
                    for s in match.replacements[:3]
                )

                report.append(
                    f"- Line {line}: **{message}**"
                )
                report.append(
                    f"  - Context: `{context}`"
                )

                if suggestions:
                    report.append(
                        f"  - Suggestions: {suggestions}"
                    )

                if filename:
                    safe_message = match.message.replace(
                        "%", "%25"
                    ).replace("\r", "%0D").replace(
                        "\n", "%0A"
                    )
                    print(
                        f"::warning file={filename},"
                        f"line={line}::{safe_message}"
                    )

            report.append("")

    if total == 0:
        report.append("No English issues detected.")
    else:
        report.insert(
            2, f"Found {total} possible issues. "
            "These are suggestions, not build failures.\n"
        )

    summary = os.environ.get("GITHUB_STEP_SUMMARY")
    if summary:
        with open(summary, "a", encoding="utf-8") as file:
            file.write("\n".join(report) + "\n")
    else:
        print("\n".join(report))

    Path("english-review.md").write_text(
         "\n".join(report) + "\n",
         encoding="utf-8",
    )

if __name__ == "__main__":
    main()
