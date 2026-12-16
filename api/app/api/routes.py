"""FastAPI read-only REST endpoints for CHESSPULSE (v2)."""

from __future__ import annotations

from typing import Optional
from fastapi import APIRouter, Depends, Path as ApiPath, Query

from api.app.schemas.api_schemas import (
    EvaluationPointOut,
    GameDetailOut,
    GameListItem,
    HealthResponse,
    MoveWithEvalOut,
    QualityMovesResponse,
    QualitySummaryResponse,
)
from api.app.services.chess_service import ChessArtifactStore, get_store

router = APIRouter(prefix="/api")


@router.get("/health", response_model=HealthResponse, tags=["system"])
def health_check(store: ChessArtifactStore = Depends(get_store)):
    return store.get_health()


@router.get("/metadata", tags=["system"])
def analysis_metadata(store: ChessArtifactStore = Depends(get_store)):
    return store.get_metadata()


@router.get("/games", response_model=list[GameListItem], tags=["games"])
def list_games(store: ChessArtifactStore = Depends(get_store)):
    return store.list_games()


@router.get("/games/{game_id}", response_model=GameDetailOut, tags=["games"])
def get_game(
    game_id: int = ApiPath(..., ge=1, le=100),
    store: ChessArtifactStore = Depends(get_store),
):
    return store.get_game_detail(game_id)


@router.get("/games/{game_id}/moves", response_model=list[MoveWithEvalOut], tags=["games"])
def get_moves(
    game_id: int = ApiPath(..., ge=1, le=100),
    store: ChessArtifactStore = Depends(get_store),
):
    return store.get_game_moves(game_id)


@router.get("/games/{game_id}/analysis", tags=["games"])
def get_analysis(
    game_id: int = ApiPath(..., ge=1, le=100),
    store: ChessArtifactStore = Depends(get_store),
):
    return store.get_game_analysis(game_id)


@router.get(
    "/games/{game_id}/evaluation",
    response_model=list[EvaluationPointOut],
    tags=["games"],
)
def get_evaluation(
    game_id: int = ApiPath(..., ge=1, le=100),
    store: ChessArtifactStore = Depends(get_store),
):
    return store.get_game_evaluation(game_id)


@router.get("/players/comparison", tags=["players"])
def players_comparison(store: ChessArtifactStore = Depends(get_store)):
    return store.get_players_comparison()


@router.get("/insights/overview", tags=["insights"])
def insights_overview(store: ChessArtifactStore = Depends(get_store)):
    return store.get_overview_and_insights()


@router.get("/quality/summary", response_model=QualitySummaryResponse, tags=["quality"])
def quality_summary(store: ChessArtifactStore = Depends(get_store)):
    return store.get_quality_summary()


@router.get("/quality/moves", response_model=QualityMovesResponse, tags=["quality"])
def quality_moves(
    category: str = Query(..., min_length=2, max_length=32),
    player: Optional[str] = Query(default=None, max_length=64),
    game_id: Optional[int] = Query(default=None, ge=1, le=100),
    offset: int = Query(default=0, ge=0, le=2000),
    limit: int = Query(default=50, ge=1, le=100),
    store: ChessArtifactStore = Depends(get_store),
):
    return store.get_quality_moves(
        category=category,
        player=player,
        game_id=game_id,
        offset=offset,
        limit=limit,
    )
