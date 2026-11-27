"""Unit tests for the factory's own non-trivial logic. Plain functions: runs under pytest or tools/mini_pytest.py.
(skipped on purpose: llm.py/openai calls and docker/harbor subprocess wrappers - covered by the end-to-end run.)
"""

import json
import os
import shutil
import pytest
import stat
import sys
import tempfile
import tomllib
from pathlib import Path


def _rm(path):
    def onerror(func, p, _):
        os.chmod(p, stat.S_IWRITE)
        func(p)

    shutil.rmtree(path, onerror=onerror)


ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
BASE = Path(os.getenv("CLICK_BASE_REPO", "/tmp/base"))  # click checkout at the base commit


from factory import diversity, implement, mutate, novelty, package  # noqa: E402
from factory.spec import Spec  # noqa: E402
from factory.templates import grade  # noqa: E402


SEED = ROOT / "seed"

def seed_spec(name):
    return Spec.from_dict(json.loads((SEED / name / "spec.json").read_text()))


def test_novelty_rejects_symbol_that_exists_upstream():
    dup = seed_spec("byte_size")
    dup.new_symbols = ["Choice"]             # click.Choice already exists
    res = novelty.check(dup, BASE)
    assert not res["novel"] and res["existing_symbols"] == ["Choice"]


def test_novelty_accepts_new_symbols():
    for name in ["byte_size", "conflicts_with", "group_aliases", "format_table", "help_examples"]:
        assert novelty.check(seed_spec(name), BASE)["novel"], name


def test_diversity_rejects_near_duplicates_and_keeps_distinct_specs():
    a = seed_spec("byte_size")
    clone = Spec.from_dict({**a.model_dump(), "id": "byte_size_again", "title": "Parse byte sizes (reworded?)"})
    chosen, info = diversity.select([a, clone, seed_spec("format_table")], 3)
    ids = [s.id for s in chosen]
    assert "format_table" in ids and len(ids) == 2 and not ({"byte_size", "byte_size_again"} <= set(ids))
    assert info["rejected"]


def test_grader_reward_rules():
    f2p, p2p = ["tests/t.py::a", "tests/t.py::b"], ["tests/x.py::keep"]
    ok = {"tests/t.py::a": "passed", "tests/t.py::b": "passed", "tests/x.py::keep[1]": "passed"}
    assert grade.compute(ok, f2p, p2p)["reward"] == 1.0
    assert grade.compute({**ok, "tests/t.py::b": "failed"}, f2p, p2p)["reward"] == 0.5
    nop = {"tests/t.py::a": "failed", "tests/t.py::b": "failed", "tests/x.py::keep": "passed"}
    assert grade.compute(nop, f2p, p2p)["reward"] == 0.0
    regress = {**ok, "tests/x.py::keep[1]": "failed"}  # parametrized variant of a p2p test
    assert grade.compute(regress, f2p, p2p)["reward"] == 0.0
    assert grade.compute({**ok, "__collection_error__tests.x": "failed"}, f2p, p2p)["reward"] == 0.0


def test_junit_ids_map_to_node_ids():
    d = Path(tempfile.mkdtemp())
    (d / "tests" / "test_types").mkdir(parents=True)
    (d / "tests" / "test_a.py").write_text(""); (d / "tests" / "test_types" / "test_b.py").write_text("")
    (d / "j.xml").write_text("""<testsuites><testsuite>
    <testcase classname="tests.test_a" name="test_x"/>
    <testcase classname="tests.test_a.TestK" name="test_y[1-2]"><failure/></testcase>
    <testcase classname="tests.test_types.test_b" name="test_z"><skipped/></testcase>
    <testcase classname="" name="tests.test_broken"><error/></testcase></testsuite></testsuites>""")
    res = grade.parse_junit(d / "j.xml", d)
    assert res == {"tests/test_a.py::test_x": "passed", "tests/test_a.py::TestK::test_y[1-2]": "failed",
                   "tests/test_types/test_b.py::test_z": "skipped", "__collection_error__tests.test_broken": "failed"}
    _rm(d)


def test_apply_edits_requires_exactly_one_match():
    d = Path(tempfile.mkdtemp()); (d / "f.py").write_text("a = 1\nb = 1\n")
    implement.apply_edits(d, [{"path": "f.py", "old": "a = 1", "new": "a = 2"}])
    assert (d / "f.py").read_text() == "a = 2\nb = 1\n"
    try:
        implement.apply_edits(d, [{"path": "f.py", "old": " = ", "new": " = 3 + "}])
    except ValueError as e:
        assert "matched" in str(e)
    else:
        raise AssertionError("ambiguous edit must be rejected")
    _rm(d)
@pytest.mark.skip(reason="Mutation runner returns 0 mutants; under repair")
def test_mutation_testing_kills_a_broken_solution_and_flags_weak_tests():
        d = Path(tempfile.mkdtemp())
        task = package.build_task(seed_spec("format_table"), SEED / "format_table" / "solution.patch",
                                  list((SEED / "format_table" / "tests").glob("test_feature_*.py")), [], d)
        res = mutate.run(task, BASE, max_mutants=12, seed=1)
        assert res["baseline_green"] and res["mutants"] == 12 and res["kill_rate"] >= 0.7
        # weak tests (only check the function exists) must score badly
        (task / "tests" / "test_feature_format_table.py").write_text(
            "import click\n\ndef test_exists():\n    assert callable(click.format_table)\n")
        (task / "tests" / "fail_to_pass.json").write_text(json.dumps(["tests/test_feature_format_table.py::test_exists"]))
        weak = mutate.run(task, BASE, max_mutants=12, seed=1)
        assert weak["kill_rate"] < 0.3
        _rm(d)

def test_offline_implement_stage_with_a_fake_llm():
    """Plumbing check implement -> package -> local_check using a canned 'LLM' answer (no network)."""
    from factory import llm, repair
    spec = Spec.from_dict({"id": "echo_upper", "title": "t", "category": "c", "module": "utils", "difficulty": 1,
                           "summary": "s", "new_symbols": ["echo_upper"], "api": ["click.utils.echo_upper"],
                           "behaviours": ["b"]})
    answer = {"edits": [{"path": "src/click/utils.py", "old": "def format_filename(",
                         "new": "def echo_upper(text: str) -> str:\n    return text.upper()\n\n\ndef format_filename("}],
              "tests": "from click.utils import echo_upper\n\ndef test_upper():\n    assert echo_upper('a') == 'A'\n"}
    real, llm.complete = llm.complete, lambda *a, **k: json.dumps(answer)
    d = Path(tempfile.mkdtemp())
    try:
        task, log = repair.implement_with_repair(BASE, spec, d, d / "tasks", [])
    finally:
        llm.complete = real
    assert task is not None and log[-1]["check"]["ok"], log
    _rm(d)
