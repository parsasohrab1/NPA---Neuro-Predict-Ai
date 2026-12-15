"""Check Ruff diagnostics on lines changed by the current revision."""

import json
import re
import subprocess
import sys
from pathlib import Path


def main() -> int:
    base = sys.argv[1]
    if not base or not base.strip("0"):
        base = "HEAD^"
    diff = subprocess.check_output(
        ["git", "diff", "--relative", "--no-renames", "--unified=0", base, "HEAD", "--", "app"],
        text=True,
    )
    changed_lines: dict[str, set[int]] = {}
    path = None
    for line in diff.splitlines():
        if line.startswith("+++ b/"):
            path = line[6:]
        elif line.startswith("+++ /dev/null"):
            path = None
        elif path and line.startswith("@@"):
            match = re.search(r"\+(\d+)(?:,(\d+))?", line)
            if match:
                start = int(match.group(1))
                count = int(match.group(2) or 1)
                changed_lines.setdefault(path, set()).update(range(start, start + count))

    result = subprocess.run(
        ["ruff", "check", "app", "--output-format", "json"],
        capture_output=True,
        text=True,
    )
    if result.returncode not in (0, 1):
        print(result.stderr, file=sys.stderr)
        return result.returncode
    diagnostics = json.loads(result.stdout)
    failures = []
    for diagnostic in diagnostics:
        filename = str(Path(diagnostic["filename"]).resolve().relative_to(Path.cwd()))
        if diagnostic["location"]["row"] in changed_lines.get(filename, set()):
            failures.append(diagnostic)
            print(f"{filename}:{diagnostic['location']['row']}: {diagnostic['code']} {diagnostic['message']}")
    print(f"{len(failures)} diagnostics on changed lines; {len(diagnostics)} total.")
    return int(bool(failures))


if __name__ == "__main__":
    sys.exit(main())
