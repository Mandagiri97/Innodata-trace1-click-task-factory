"""Mutation testing of a reference solution: do the task's tests notice deliberately broken code?

Mutants are made only on lines ADDED by the solution patch (AST-level operators). Each mutant is run
against the feature tests; a mutant is killed when any test fails.
"""
from __future__ import annotations
import ast, copy, json, random, re, shutil
import os
import stat
from pathlib import Path
from . import config
from .validate import prepare_repo, run_tests

def _remove_tree(path):
    def onerror(func, p, _):
        os.chmod(p, stat.S_IWRITE)
        func(p)

    shutil.rmtree(path, onerror=onerror)

CMP = {ast.Eq: ast.NotEq, ast.NotEq: ast.Eq, ast.Lt: ast.GtE, ast.LtE: ast.Gt, ast.Gt: ast.LtE,
       ast.GtE: ast.Lt, ast.In: ast.NotIn, ast.NotIn: ast.In, ast.Is: ast.IsNot, ast.IsNot: ast.Is}
ARITH = {ast.Add: ast.Sub, ast.Sub: ast.Add, ast.Mult: ast.Add}


def added_lines(patch_text: str) -> dict[str, set[int]]:
    files: dict[str, set[int]] = {}
    cur, ln = None, 0
    for line in patch_text.splitlines():
        if line.startswith("+++ b/"):
            cur = line[6:]; files[cur] = set()
        elif line.startswith("@@"):
            ln = int(re.search(r"\+(\d+)", line).group(1)) - 1
        elif cur and line.startswith("+") and not line.startswith("+++"):
            ln += 1; files[cur].add(ln)
        elif cur and not line.startswith("-"):
            ln += 1
    return files


def _docstring_nodes(tree) -> set[int]:
    return {id(n.body[0].value) for n in ast.walk(tree)
            if isinstance(n, (ast.FunctionDef, ast.ClassDef, ast.Module)) and n.body
            and isinstance(n.body[0], ast.Expr) and isinstance(n.body[0].value, ast.Constant)}


def candidates(tree, lines: set[int]) -> list[tuple[str, ast.AST]]:
    doc = _docstring_nodes(tree)
    out = []
    for n in ast.walk(tree):
        if getattr(n, "lineno", None) not in lines:
            continue
        if isinstance(n, ast.Compare) and type(n.ops[0]) in CMP:
            out.append(("compare", n))
        elif isinstance(n, ast.BoolOp):
            out.append(("boolop", n))
        elif isinstance(n, ast.If):
            out.append(("negate-if", n))
        elif isinstance(n, ast.Return) and n.value is not None and not (
                isinstance(n.value, ast.Constant) and n.value.value is None):
            out.append(("return-none", n))
        elif isinstance(n, ast.Raise):
            out.append(("drop-raise", n))
        elif isinstance(n, ast.BinOp) and type(n.op) in ARITH:
            out.append(("arith", n))
        elif isinstance(n, ast.Constant) and id(n) not in doc:
            if isinstance(n.value, bool) or (isinstance(n.value, int)) or (isinstance(n.value, str) and n.value):
                out.append(("constant", n))
        elif isinstance(n, ast.Expr) and isinstance(n.value, ast.Call):
            out.append(("drop-call", n))
    return out


def _apply(kind: str, n: ast.AST):
    if kind == "compare":
        n.ops[0] = CMP[type(n.ops[0])]()
    elif kind == "boolop":
        n.op = ast.Or() if isinstance(n.op, ast.And) else ast.And()
    elif kind == "negate-if":
        n.test = ast.UnaryOp(op=ast.Not(), operand=n.test)
    elif kind == "return-none":
        n.value = ast.Constant(value=None)
    elif kind == "drop-raise":
        n.__class__ = ast.Pass; n.__dict__.clear()
    elif kind == "arith":
        n.op = ARITH[type(n.op)]()
    elif kind == "constant":
        v = n.value
        n.value = (not v) if isinstance(v, bool) else (v + 1 if isinstance(v, int) else v + "x")
    elif kind == "drop-call":
        n.__class__ = ast.Pass; n.__dict__.clear()


def generate(source: str, lines: set[int]) -> list[tuple[str, int, str]]:
    """-> [(kind, lineno, mutated_source)]"""
    n_cand = len(candidates(ast.parse(source), lines))
    muts = []
    for i in range(n_cand):
        tree = ast.parse(source)
        kind, node = candidates(tree, lines)[i]
        lineno = node.lineno
        _apply(kind, node)
        ast.fix_missing_locations(tree)
        muts.append((kind, lineno, ast.unparse(tree)))
    return muts


def run(task_dir: Path, base_repo: Path, max_mutants: int | None = None, seed: int | None = None) -> dict:
    task_dir = Path(task_dir)
    max_mutants = max_mutants or config.MAX_MUTANTS
    patch = (task_dir / "solution" / "solution.patch").read_text()
    f2p = json.loads((task_dir / "tests" / "fail_to_pass.json").read_text())
    files = sorted({t.split("::")[0] for t in f2p})
    repo = prepare_repo(base_repo, task_dir, apply_patch=True)
    pool = []
    for rel, lines in added_lines(patch).items():
        if rel.endswith(".py"):
            src = (repo / rel).read_text()
            pool += [(rel, src, *m) for m in generate(src, lines)]
    random.Random(seed or config.SEED).shuffle(pool)
    pool = pool[:max_mutants]
    # sanity: ast.unparse of an unmutated file must still pass, otherwise results are meaningless
    ok_all = all(v == "passed" for v in run_tests(repo, files).values())
    results = []
    for rel, src, kind, lineno, mutated in pool:
        (repo / rel).write_text(mutated)
        res = run_tests(repo, files, timeout=60)
        killed = any(v != "passed" for v in res.values()) or not res
        results.append({"file": rel, "line": lineno, "operator": kind, "killed": killed})
        (repo / rel).write_text(src)
    _remove_tree(repo.parent)
    killed = sum(r["killed"] for r in results)
    rate = killed / len(results) if results else 0.0
    return {"task": task_dir.name, "baseline_green": ok_all, "mutants": len(results), "killed": killed,
            "kill_rate": round(rate, 3), "meets_threshold": rate >= config.MUTATION_MIN_KILL,
            "survivors": [r for r in results if not r["killed"]]}
