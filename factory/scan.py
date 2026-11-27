"""Scan stage: compact AST map of src/click plus the identifier set used by the novelty gate."""
from __future__ import annotations
import ast, json
from pathlib import Path
from . import config

def identifiers(src_dir: Path) -> set[str]:
    ids: set[str] = set()
    for f in Path(src_dir).rglob("*.py"):
        for n in ast.walk(ast.parse(f.read_text())):
            if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
                ids.add(n.name)
                if not isinstance(n, ast.ClassDef):
                    ids.update(a.arg for a in n.args.args + n.args.kwonlyargs + n.args.posonlyargs)
            elif isinstance(n, ast.Name):
                ids.add(n.id)
            elif isinstance(n, ast.Attribute):
                ids.add(n.attr)
            elif isinstance(n, ast.keyword) and n.arg:
                ids.add(n.arg)
            elif isinstance(n, ast.alias):
                ids.add((n.asname or n.name).split(".")[-1])
    return ids

def scan(repo: Path) -> dict:
    src = Path(repo) / "src" / "click"
    modules = {}
    for f in sorted(src.glob("*.py")):
        tree = ast.parse(f.read_text())
        entry = {"functions": [], "classes": {}}
        for n in tree.body:
            if isinstance(n, ast.FunctionDef) and not n.name.startswith("_"):
                entry["functions"].append(f"{n.name}({', '.join(a.arg for a in n.args.args)})")
            elif isinstance(n, ast.ClassDef) and not n.name.startswith("_"):
                entry["classes"][n.name] = [m.name for m in n.body
                                             if isinstance(m, ast.FunctionDef) and not m.name.startswith("_")][:40]
        modules[f.name] = entry
    data = {"modules": modules, "n_tests": len(list((Path(repo) / "tests").rglob("test_*.py")))}
    config.RESULTS_DIR.mkdir(exist_ok=True)
    (config.RESULTS_DIR / "scan.json").write_text(json.dumps(data, indent=1))
    return data
