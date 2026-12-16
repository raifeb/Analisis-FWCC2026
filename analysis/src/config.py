"""Path and Stockfish configuration helpers for CHESSPULSE."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any, Dict

import yaml

REPO_ROOT = Path(__file__).resolve().parents[2]


@dataclass(frozen=True)
class AnalysisPaths:
    root: Path = REPO_ROOT
    pgn_dir: Path = REPO_ROOT / "analysis" / "data" / "raw" / "pgn"
    eco_dir: Path = REPO_ROOT / "data" / "reference" / "eco"
    stockfish_config: Path = REPO_ROOT / "configs" / "stockfish.yaml"
    stockfish_cache_dir: Path = REPO_ROOT / "analysis" / "outputs" / "chess" / "stockfish_cache"
    csv_output_dir: Path = REPO_ROOT / "analysis" / "outputs" / "chess"
    reports_dir: Path = REPO_ROOT / "analysis" / "outputs" / "reports"
    artifacts_dir: Path = REPO_ROOT / "artifacts" / "chess"


def load_stockfish_config(config_path: Path | None = None) -> Dict[str, Any]:
    path = config_path or AnalysisPaths().stockfish_config
    with open(path, encoding="utf-8") as fh:
        return yaml.safe_load(fh)
