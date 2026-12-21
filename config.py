from dataclasses import dataclass
from pathlib import Path
from typing import Any
import yaml

@dataclass(frozen=True)
class Config:
    raw: dict[str, Any]
    @classmethod
    def load(cls, path="config.yaml"):
        with Path(path).open(encoding="utf-8") as f:
            return cls(yaml.safe_load(f))
    def section(self, key):
        return self.raw.get(key, {})
