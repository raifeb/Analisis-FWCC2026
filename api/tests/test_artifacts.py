"""Artifact consistency tests for CHESSPULSE precomputed chess JSON files."""

from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
ARTIFACTS_DIR = ROOT / "artifacts" / "chess"


def _load(name: str):
    with open(ARTIFACTS_DIR / name, encoding="utf-8") as fh:
        return json.load(fh)


def test_key_findings_labels_text_and_links():
    insights = _load("insights.json")
    moves = {(int(m["game_id"]), int(m["ply"])): m for m in _load("moves.json")}
    findings = {f["id"]: f for f in insights["key_findings"]}

    # Babak 6 is not the closing championship win (Babak 12 clinched, Babak 13 drew).
    b6 = findings["pergeseran_terbesar"]
    assert "kemenangan penutup kejuaraan" not in b6["detail"].lower()
    assert "middlegame" not in b6["detail"].lower()
    assert b6.get("scope_label") == "Babak 6"

    # Aggregate 13-game findings must be labeled "13 babak", not single rounds.
    for agg_id in ("konsistensi_acpl", "selisih_tengah_permainan"):
        item = findings[agg_id]
        assert item.get("scope_label") == "13 babak"

    # Every review link in key_findings must resolve to an existing ply with clear label.
    banned_words = ("memicu", "menentukan", "mempercepat", "komplikasi taktis", "tampil solid", "pergeseran posisi")
    for item in insights["key_findings"]:
        assert item.get("link_label")
        combined = f"{item['title']} {item['evidence_metric']} {item['detail']}".lower()
        for w in banned_words:
            assert w not in combined, f"Forbidden phrase {w!r} found in {item['id']}"
        if item["review_link"].startswith("/review/"):
            assert item["game_id"] is not None
            assert item["ply"] is not None
            assert (int(item["game_id"]), int(item["ply"])) in moves
            assert item["review_link"] == f"/review/{int(item['game_id'])}?ply={int(item['ply'])}"


def test_bundled_artifacts_match_disk():
    from api.app.services.artifacts_bundle import has_bundled_artifact, load_bundled_artifact

    disk_files = sorted(ARTIFACTS_DIR.glob("*.json"))
    assert len(disk_files) == 7
    for path in disk_files:
        assert has_bundled_artifact(path.name), f"Missing {path.name} in artifacts_bundle"
        assert load_bundled_artifact(path.name) == _load(path.name)
