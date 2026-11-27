"""Central configuration. Everything overridable by environment variables."""
import os
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
REPO_URL = os.getenv("FACTORY_REPO_URL", "https://github.com/pallets/click.git")
REPO_SLUG = "pallets/click"
# Verified baseline: head of pallets/click main as shipped in the provided click-main.zip
# (GitHub: "Python 3.11 cleanups (#3921)"). Full 40-char hash, recorded in every task.toml.
BASE_COMMIT = os.getenv("FACTORY_BASE_COMMIT", "08b803cf32ceb2ae6a772c62d5da42757a897d44")
LICENSE = "BSD-3-Clause"
PYTHON_IMAGE = os.getenv("FACTORY_PYTHON_IMAGE", "python:3.12-slim")
WORKDIR = Path(os.getenv("FACTORY_WORKDIR", ROOT / "work"))    # clone + scratch space
TASKS_DIR = ROOT / "tasks"
RESULTS_DIR = ROOT / "results"
SEED_DIR = ROOT / "seed"
SEED = int(os.getenv("FACTORY_SEED", "1234"))
N_TASKS = int(os.getenv("FACTORY_N_TASKS", "5"))
MUTATION_MIN_KILL = float(os.getenv("FACTORY_MUTATION_MIN_KILL", "0.70"))
MAX_MUTANTS = int(os.getenv("FACTORY_MAX_MUTANTS", "60"))
OPENAI_MODEL = os.getenv("OPENAI_MODEL", "")


def load_env() -> None:
    try:
        from dotenv import load_dotenv
        load_dotenv(ROOT / ".env")
    except ImportError:  # python-dotenv optional
        pass
