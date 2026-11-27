"""Stand-in test runner for machines without pytest (not used in Docker).

Usage: python tools/mini_pytest.py tests/test_feature_x.py [...]
Installs a tiny ``pytest`` stub (only ``raises``) so test modules importing
pytest can be loaded and their ``test_*`` functions executed.
"""
import contextlib
import importlib.util
import re
import sys
import traceback
import types


def _install_stub():
    stub = types.ModuleType("pytest")

    @contextlib.contextmanager
    def raises(exc, match=None):
        try:
            yield
        except exc as e:
            if match is not None and not re.search(match, str(e)):
                raise AssertionError(f"{match!r} not found in {str(e)!r}")
        else:
            raise AssertionError(f"DID NOT RAISE {exc}")

    stub.raises = raises
    sys.modules["pytest"] = stub


def main(paths):
    _install_stub()
    failed = 0
    for path in paths:
        spec = importlib.util.spec_from_file_location(path.rsplit("/", 1)[-1][:-3], path)
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        for name in [n for n in dir(mod) if n.startswith("test_")]:
            try:
                getattr(mod, name)()
                print(f"PASSED {path}::{name}")
            except Exception:
                failed += 1
                print(f"FAILED {path}::{name}")
                print("    " + traceback.format_exc().strip().splitlines()[-1])
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))

