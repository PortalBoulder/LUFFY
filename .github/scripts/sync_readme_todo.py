#!/usr/bin/env python3
"""Synchronize README TODO entries for main-to-dev Python changes."""
from __future__ import annotations

import pathlib
import re
import subprocess

ROOT = pathlib.Path(__file__).resolve().parents[2]
README = ROOT / "README.md"
UTILS = "luffy/deepscaler/utils.py"
PROTOCOL = "luffy/verl/verl/protocol.py"

REMOVE = {
    UTILS: {45, 46, 47, 48, 49},
    PROTOCOL: {114, 115, 116, 131, 132, 134},
}
RENUMBER = {
    UTILS: {
        50: 45,
        51: 46,
        52: 47,
        88: 107,
        89: 108,
        90: 109,
        91: 110,
        92: 111,
        93: 112,
        94: 113,
        95: 114,
    },
    PROTOCOL: {
        117: 114,
        118: 115,
        133: 136,
        135: 137,
        156: 169,
        252: 265,
        338: 351,
    },
}
EXPECTED_LINES = {
    UTILS: [45, 46, 47, 107, 108, 109, 110, 111, 112, 113, 114],
    PROTOCOL: [114, 115, 136, 137, 169, 265, 351],
}

ENTRY_RE = re.compile(
    r"^- \[ \] \*\*(?P<path>.+?):(?P<line>\d+)\*\* - (?P<body>.*)$",
    re.MULTILINE,
)


def changed_python_files() -> list[str]:
    output = subprocess.check_output(
        ["git", "diff", "--name-only", "origin/main...HEAD"],
        cwd=ROOT,
        text=True,
    )
    return sorted(
        line
        for line in output.splitlines()
        if line.endswith(".py") and not line.startswith(".github/")
    )


def code_todos(relative_path: str) -> list[tuple[int, str]]:
    todos: list[tuple[int, str]] = []
    for line_number, line in enumerate((ROOT / relative_path).read_text(encoding="utf-8").splitlines(), 1):
        match = re.search(
            r"#\s*TODO\s*(?:\((?P<paren>[^)]*)\))?\s*:?\s*(?P<text>.*)$",
            line,
        )
        if not match:
            continue
        paren = (match.group("paren") or "").strip()
        text = match.group("text").strip()
        body = " ".join(part for part in (paren, text) if part)
        todos.append((line_number, body))
    return todos


def main() -> None:
    changed = changed_python_files()
    assert changed == sorted([UTILS, PROTOCOL]), f"Unexpected changed Python files: {changed}"

    original = README.read_text(encoding="utf-8")
    baseline_count = len(ENTRY_RE.findall(original))
    entries: dict[str, list[tuple[int, str]]] = {UTILS: [], PROTOCOL: []}
    output_lines: list[str] = []

    for raw_line in original.splitlines(keepends=True):
        line = raw_line.rstrip("\n")
        match = ENTRY_RE.match(line)
        if not match:
            output_lines.append(raw_line)
            continue

        path = match.group("path")
        old_line = int(match.group("line"))
        body = match.group("body")

        if path in REMOVE:
            if old_line in REMOVE[path]:
                continue
            if old_line not in RENUMBER[path]:
                raise AssertionError(f"Unhandled TODO line {path}:{old_line}")
            new_line = RENUMBER[path][old_line]
        else:
            new_line = old_line

        if path in entries:
            entries[path].append((new_line, body))

        ending = "\n" if raw_line.endswith("\n") else ""
        output_lines.append(f"- [ ] **{path}:{new_line}** - {body}{ending}")

    updated = "".join(output_lines)
    updated_count = len(ENTRY_RE.findall(updated))
    assert updated_count == baseline_count - 11, (
        f"TODO count changed unexpectedly: {baseline_count} -> {updated_count}"
    )
    assert updated.count("### 📝 Complete TODO List") == 1

    for path, expected_lines in EXPECTED_LINES.items():
        actual_lines = [line for line, _ in entries[path]]
        assert actual_lines == expected_lines, (path, actual_lines, expected_lines)
        assert entries[path] == code_todos(path), (
            f"README/code TODO mismatch for {path}:\nREADME={entries[path]}\nCODE={code_todos(path)}"
        )

    README.write_text(updated, encoding="utf-8")
    print(f"Synchronized {baseline_count} TODO entries to {updated_count}.")
    for path in EXPECTED_LINES:
        print(f"{path}: {len(entries[path])} entries")


if __name__ == "__main__":
    main()
