"""Converts percent-format labs (`# %%`) into .ipynb notebooks, with no dependencies.

    python tools/build_notebooks.py            # every modules/*/lab.py, including setup
    python tools/build_notebooks.py path.py    # a specific one

Cells:  `# %%` → code   ·   `# %% [markdown]` → markdown (each line starts with `# `).
The .py file is the source of truth: edit the .py and regenerate.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

# The labs import `tools.*`: the first cell of each notebook adds the repo root to the path.
BOOTSTRAP = (
    "import sys, pathlib\n"
    "root = next(p for p in [pathlib.Path.cwd(), *pathlib.Path.cwd().parents] if (p / 'tools').is_dir())\n"
    "sys.path.insert(0, str(root))"
)


def parse(src: str) -> list[dict]:
    cells, kind, buf = [], None, []

    def flush():
        if kind is None:
            return
        lines = buf[:]
        while lines and not lines[-1].strip():
            lines.pop()
        while lines and not lines[0].strip():
            lines.pop(0)
        if not lines:
            return
        if kind == "markdown":
            lines = [l[2:] if l.startswith("# ") else l.lstrip("#") for l in lines]
        source = [l + "\n" for l in lines]
        source[-1] = source[-1].rstrip("\n")
        cell = {"cell_type": kind, "metadata": {}, "source": source}
        if kind == "code":
            cell.update(execution_count=None, outputs=[])
        cells.append(cell)

    for line in src.splitlines():
        if line.startswith("# %%"):
            flush()
            kind, buf = ("markdown" if "[markdown]" in line else "code"), []
        else:
            if kind is None:  # header before the first cell → code
                kind = "code"
            buf.append(line)
    flush()
    return cells


def convert(path: Path) -> Path:
    cells = parse(path.read_text(encoding="utf-8"))
    boot = {"cell_type": "code", "metadata": {}, "execution_count": None, "outputs": [],
            "source": [l + "\n" for l in BOOTSTRAP.splitlines()]}
    boot["source"][-1] = boot["source"][-1].rstrip("\n")
    nb = {"cells": [boot, *cells], "metadata": {
        "kernelspec": {"display_name": "Python 3", "language": "python", "name": "python3"},
        "language_info": {"name": "python"}}, "nbformat": 4, "nbformat_minor": 5}
    out = path.with_suffix(".ipynb")
    out.write_text(json.dumps(nb, ensure_ascii=False, indent=1), encoding="utf-8")
    return out


def main() -> None:
    targets = [Path(a) for a in sys.argv[1:]] or sorted(ROOT.glob("modules/*/lab.py"))
    for t in targets:
        print(f"{t.relative_to(ROOT) if t.is_absolute() else t} -> {convert(t.resolve()).name}")


if __name__ == "__main__":
    main()
