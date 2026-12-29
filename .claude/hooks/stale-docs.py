#!/usr/bin/env python3
"""Docs a change may have left behind.

usage: stale-docs.py BASE   in a checkout: one line "PATH: TERM, TERM" per doc (a class A *.md file) that the change from BASE to HEAD does not
touch, but that names something its class B changes are next to: a `name` in backticks, a name() or a name_with_underscores, or a changed
file's name. A hint for whoever reviews, not a verdict: it blocks nothing. Nothing is printed when no class B file changed.
"""
import os
import pathlib
import re
import subprocess
import sys

sys.dont_write_bytecode = True   # (the hooks folder is the project's)
import json

import paths

NAME = r"[A-Za-z_][A-Za-z0-9_]{2,}"


def git(*args):
    return subprocess.run(["git", "-c", "core.quotepath=off", *args], capture_output=True, text=True, errors="replace", check=True).stdout


def named(text):
    """What a doc names: `name` and `name(...)` in backticks, name( and name_with_underscores anywhere."""
    return set(re.findall(rf"(?<!`)`({NAME})(?:\([^`\n]*\))?`(?!`)", text)) | set(re.findall(rf"\b({NAME})\(", text)) | set(re.findall(r"\b([A-Za-z]+(?:_[A-Za-z0-9]+)+)\b", text))


def main(argv):
    if len(argv) != 2:
        sys.exit(__doc__)
    risk = json.loads((pathlib.Path(__file__).resolve().parent.parent / "wf.json").read_text())["risk"]
    classes = lambda files: {line.split(" ", 1)[1]: line.split(" ", 1)[0] for line in paths.classify(files, risk)}
    changed = git("diff", "--name-only", argv[1], "HEAD").splitlines()
    code = [f for f, c in classes(changed).items() if c == "B"]
    if not code:
        return
    hunks = git("diff", "--no-ext-diff", "-U3", argv[1], "HEAD", "--", *code).splitlines()
    near = {w for line in hunks if line[:1] in ("+", "-", " ", "@") and not line.startswith(("+++", "---")) for w in re.findall(NAME, re.sub(r"\\[nrt]", " ", line))}   # ("a\nwords" names words)
    files = {os.path.basename(f) for f in code}
    docs = [f for f, c in classes(git("ls-files", "*.md").splitlines()).items() if c == "A" and f not in changed and os.path.isfile(f) and not os.path.islink(f)]
    for doc in docs:
        text = pathlib.Path(doc).read_text(errors="replace")[:200_000]
        hits = sorted(named(text) & near) + sorted(f for f in files if re.search(rf"(?<![\w.-]){re.escape(f)}(?![\w-])", text))
        if hits:
            print(f"{doc}: {', '.join(hits[:6])}")


if __name__ == "__main__":
    main(sys.argv)
