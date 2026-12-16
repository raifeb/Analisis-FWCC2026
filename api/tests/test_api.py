"""FastAPI read-only endpoint tests backed by precomputed MultiPV=3 chess artifacts."""

from __future__ import annotations

from pathlib import Path
from fastapi.testclient import TestClient
import pytest

from api.app.main import app
from api.app.services.chess_service import ChessArtifactStore, get_store

ROOT = Path(__file__).resolve().parents[2]
ARTIFACTS_DIR = ROOT / "artifacts" / "chess"


@pytest.fixture()
def client():
    store = ChessArtifactStore(ARTIFACTS_DIR)
    app.dependency_overrides[get_store] = lambda: store
    with TestClient(app) as tc:
        yield tc
    app.dependency_overrides.clear()


def test_health_metadata_and_no_local_path_leak(client: TestClient):
    root = client.get("/")
    assert root.status_code == 200
    assert root.json()["status"] == "ok"
    assert root.json()["health"] == "/api/health"

    health = client.get("/api/health")
    assert health.status_code == 200
    body = health.json()
    assert body["status"] == "ok"
    assert body["artifacts_status"] == "loaded"
    assert body["schema_version"] == "2.0-multipv3"
    assert body["games_loaded"] == 13
    assert body["moves_loaded"] == 1128
    assert body["evaluations_loaded"] == 1128
    assert "artifacts_dir" not in body

    meta = client.get("/api/metadata")
    assert meta.status_code == 200
    m_json = meta.json()
    assert m_json["engine_name"] == "Stockfish 19"
    assert m_json["multipv"] == 3
    assert "binary_path" not in m_json


def test_games_moves_multipv_and_evaluation(client: TestClient):
    games = client.get("/api/games")
    assert games.status_code == 200
    assert len(games.json()) == 13

    detail = client.get("/api/games/1")
    assert detail.status_code == 200
    d_json = detail.json()
    assert d_json["game"]["game_id"] == 1
    assert len(d_json["player_stats"]) == 2

    moves = client.get("/api/games/1/moves")
    assert moves.status_code == 200
    m_json = moves.json()
    assert len(m_json) == d_json["game"]["total_plies"]
    assert len(m_json[0]["candidate_moves"]) == 3
    assert m_json[0]["primary_classification"] in {
        "Best",
        "Excellent",
        "Good",
        "Inaccuracy",
        "Mistake",
        "Blunder",
    }
    assert isinstance(m_json[0]["contextual_labels"], list)

    evaluation = client.get("/api/games/1/evaluation")
    assert evaluation.status_code == 200
    assert len(evaluation.json()) == d_json["game"]["total_plies"]

    analysis = client.get("/api/games/1/analysis")
    assert analysis.status_code == 200
    assert analysis.json()["multipv"] == 3


def test_quality_summary_and_category_drilldown(client: TestClient):
    summary = client.get("/api/quality/summary")
    assert summary.status_code == 200
    s_json = summary.json()
    assert s_json["total_plies"] == 1128
    assert len(s_json["primary_categories"]) == 6
    assert sum(c["count"] for c in s_json["primary_categories"]) == 1128
    assert len(s_json["contextual_categories"]) == 4

    brilliant = client.get("/api/quality/moves", params={"category": "Brilliant"})
    assert brilliant.status_code == 200
    b_json = brilliant.json()
    assert b_json["total_matching"] == 2
    assert b_json["layer"] == "contextual"
    assert b_json["moves"][0]["review_link"].startswith("/review/")

    misses = client.get("/api/quality/moves", params={"category": "Miss", "limit": 20})
    assert misses.status_code == 200
    assert misses.json()["total_matching"] == 6

    invalid = client.get("/api/quality/moves", params={"category": "InvalidCategory"})
    assert invalid.status_code == 400


def test_players_comparison_and_overview(client: TestClient):
    comp = client.get("/api/players/comparison")
    assert comp.status_code == 200
    players = comp.json()["players"]
    assert set(players.keys()) == {"Gukesh D", "Javokhir Sindarov"}
    assert players["Javokhir Sindarov"]["total_plies"] == 564

    overview = client.get("/api/insights/overview")
    assert overview.status_code == 200
    o_json = overview.json()
    assert o_json["kpis"]["total_plies"] == 1128
    assert len(o_json["games"]) == 13
    assert "move_quality_overview" in o_json["insights"]
    assert "supporting_moves" not in o_json["insights"]["move_quality_overview"]["primary_categories"][0]


def test_error_paths_and_no_raw_pgn_export(client: TestClient):
    assert client.get("/api/games/99").status_code == 404
    assert client.get("/api/games/999").status_code == 422
    assert client.get("/api/games/1/pgn").status_code == 404
    assert client.get("/api/export").status_code == 404

    app.dependency_overrides[get_store] = lambda: ChessArtifactStore(Path("nonexistent_artifacts_dir"))
    assert client.get("/api/health").status_code == 503

    app.dependency_overrides[get_store] = lambda: ChessArtifactStore(
        Path("nonexistent_artifacts_dir"), allow_bundled_fallback=True
    )
    fallback_health = client.get("/api/health")
    assert fallback_health.status_code == 200
    assert fallback_health.json()["games_loaded"] == 13


def test_cors_allows_production_vercel_origins(client: TestClient):
    for origin in ("https://fwcc-ui-2026.vercel.app", "https://fwcc-2026.vercel.app"):
        preflight = client.options(
            "/api/games/6",
            headers={
                "Origin": origin,
                "Access-Control-Request-Method": "GET",
                "Access-Control-Request-Headers": "Accept",
            },
        )
        assert preflight.status_code == 200
        assert preflight.headers.get("access-control-allow-origin") == origin

        res = client.get("/api/games/6", headers={"Origin": origin})
        assert res.status_code == 200
        assert res.headers.get("access-control-allow-origin") == origin
