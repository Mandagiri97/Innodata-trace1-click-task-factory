"""Feature spec = the contract between propose, novelty, diversity, implement, package (stdlib only)."""
from __future__ import annotations
import json
from dataclasses import asdict, dataclass, field, fields
from pathlib import Path

REQUIRED = ("id", "title", "category", "module", "difficulty", "summary", "new_symbols", "api", "behaviours")


@dataclass
class Spec:
    id: str
    title: str
    category: str
    module: str                    # primary click module touched (core, types, termui, ...)
    difficulty: int
    summary: str
    new_symbols: list[str]         # identifiers the feature introduces (novelty check)
    api: list[str]
    behaviours: list[str]
    user_story: str = ""
    errors: list[str] = field(default_factory=list)
    edge_cases: list[str] = field(default_factory=list)

    def __post_init__(self):
        if not str(self.id).isidentifier():
            raise ValueError(f"id must be a snake_case identifier: {self.id!r}")
        if not 1 <= int(self.difficulty) <= 5:
            raise ValueError("difficulty must be 1-5")
        if not self.behaviours or not self.api or not self.new_symbols:
            raise ValueError("api, behaviours and new_symbols must be non-empty")

    @classmethod
    def from_dict(cls, raw: dict) -> "Spec":
        missing = [k for k in REQUIRED if k not in raw]
        if missing:
            raise ValueError(f"missing keys: {missing}")
        return cls(**{f.name: raw[f.name] for f in fields(cls) if f.name in raw})

    def model_dump(self) -> dict:
        return asdict(self)

    def text(self) -> str:
        return " ".join([self.title, self.summary, *self.behaviours, *self.api])


def load(path: Path) -> Spec:
    return Spec.from_dict(json.loads(Path(path).read_text()))

