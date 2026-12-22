#!/usr/bin/env python3
"""
scripts/inject_evidence.py – fills the testing-evidence <pre> blocks of
docs/TECHNICAL_REPORT.html with the real captured outputs.
"""

import html
import os
import re

DOCS = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "docs")
EV = os.path.join(DOCS, "evidence")
REPORT = os.path.join(DOCS, "TECHNICAL_REPORT.html")

BLOCKS = {
    "pytest-output": ("pytest_output.txt", 60),
    "smoke-output": ("smoke_test_output.txt", 45),
    "monitoring-output": ("monitoring_output.txt", 70),
    "backup-output": ("backup_restore_output.txt", 55),
}


def read(name: str) -> str:
    path = os.path.join(EV, name)
    if not os.path.isfile(path):
        return f"(missing evidence file: {name})"
    with open(path, encoding="utf-8", errors="replace") as fh:
        text = fh.read().replace("\r\n", "\n").strip()
    return text


def main() -> int:
    with open(REPORT, encoding="utf-8") as fh:
        doc = fh.read()

    for block_id, (fname, max_lines) in BLOCKS.items():
        lines = read(fname).split("\n")
        shown = lines[:max_lines]
        if len(lines) > max_lines:
            shown.append(f"... ({len(lines) - max_lines} more lines – full output in docs/evidence/{fname})")
        content = html.escape("\n".join(shown))
        pattern = re.compile(
            r'(<pre id="' + re.escape(block_id) + r'">)(.*?)(</pre>)', re.S)
        doc, n = pattern.subn(lambda m: m.group(1) + content + m.group(3), doc, count=1)
        print(f"[{'ok' if n else 'MISS'}] {block_id} <- {fname}")

    with open(REPORT, "w", encoding="utf-8") as fh:
        fh.write(doc)
    print(f"Report updated: {REPORT}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
