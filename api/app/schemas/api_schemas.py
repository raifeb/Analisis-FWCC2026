"""Pydantic response schemas for CHESSPULSE Read-Only Chess Analysis API (v2)."""

from __future__ import annotations

from typing import Any, Dict, List, Optional
from pydantic import BaseModel


class HealthResponse(BaseModel):
    status: str
    artifacts_status: str
    schema_version: str
    engine_name: str
    games_loaded: int
    moves_loaded: int
    evaluations_loaded: int


class GameListItem(BaseModel):
    game_id: int
    round_label: str
    game_date: str
    white_player: str
    black_player: str
    white_elo: Optional[int]
    black_elo: Optional[int]
    result: str
    winner: str
    total_plies: int
    total_moves: int
    eco_code: Optional[str]
    opening_name: Optional[str]
    termination_observed: str
    white_acpl: Optional[float] = None
    black_acpl: Optional[float] = None


class PlayerGameStatOut(BaseModel):
    game_id: int
    player: str
    color: str
    plies_played: int
    acpl: float
    accuracy_est: float
    best_count: int
    excellent_count: int
    good_count: int
    inaccuracy_count: int
    mistake_count: int
    blunder_count: int
    best_or_excellent_pct: float
    contextual_counts: Dict[str, int] = {}
    opening_acpl: Optional[float]
    middlegame_acpl: Optional[float]
    endgame_acpl: Optional[float]
    critical_moments_count: int
    avg_emt_sec: Optional[float]
    time_trouble_plies: int


class GameDetailOut(BaseModel):
    game: GameListItem
    time_control: str
    event: str
    site: str
    white_clock_final_sec: Optional[int]
    black_clock_final_sec: Optional[int]
    reference_time_iso: Optional[str]
    player_stats: List[PlayerGameStatOut]
    interpretation: Dict[str, Any]


class CandidateMoveOut(BaseModel):
    rank: int
    move_uci: str
    move_san: str
    cp_white: int
    mate_white: Optional[int] = None
    wdl_white: List[int]
    pv_uci: str
    pv_san: str
    depth: int


class MoveWithEvalOut(BaseModel):
    move_id: str
    game_id: int
    ply: int
    fullmove_number: int
    color: str
    player: str
    san: str
    uci: str
    fen_before: str
    fen_after: str
    clock_remaining_sec: Optional[int]
    emt_sec: Optional[int]
    clock_anomaly: bool
    game_phase: str
    engine_depth_reached: Optional[int] = None
    eval_before_cp_white: Optional[int] = None
    eval_before_mate_white: Optional[int] = None
    eval_after_cp_white: Optional[int] = None
    eval_after_mate_white: Optional[int] = None
    eval_after_cp_capped_white: Optional[int] = None
    best_move_uci: Optional[str] = None
    best_move_san: Optional[str] = None
    pv_top1_uci: Optional[str] = None
    candidate_moves: List[CandidateMoveOut] = []
    eval_gap_top2_cp: Optional[int] = None
    wdl_after_white: Optional[List[int]] = None
    cp_loss: Optional[float] = None
    win_prob_loss: Optional[float] = None
    primary_classification: Optional[str] = None
    move_classification: Optional[str] = None
    contextual_labels: List[str] = []
    is_critical_moment: bool = False
    move_explanation: Optional[str] = None


class EvaluationPointOut(BaseModel):
    ply: int
    fullmove_number: int
    color: str
    san: str
    eval_cp_white: int
    eval_cp_capped_white: int
    eval_mate_white: Optional[int]
    cp_loss: float
    primary_classification: str
    move_classification: str
    contextual_labels: List[str] = []
    is_critical_moment: bool
    wdl_white: List[int]


class QualityCategorySummaryOut(BaseModel):
    key: str
    label_id: str
    layer: str
    overlapping_with_primary: bool
    availability_status: str
    count: int
    denominator: int
    pct: float
    by_player: Dict[str, Dict[str, Any]]
    standout_games: List[Dict[str, int]]


class QualitySummaryResponse(BaseModel):
    section_title: str
    total_plies: int
    plies_per_player: Dict[str, int]
    double_counting_note: str
    primary_categories: List[QualityCategorySummaryOut]
    contextual_categories: List[QualityCategorySummaryOut]


class QualitySupportingMoveOut(BaseModel):
    move_id: str
    game_id: int
    ply: int
    fullmove_number: int
    color: str
    player: str
    san: str
    best_move_san: str
    cp_loss: float
    eval_after_cp_white: int
    primary_classification: str
    contextual_labels: List[str]
    game_phase: str
    review_link: str


class QualityMovesResponse(BaseModel):
    category: str
    label_id: str
    layer: str
    overlapping_with_primary: bool
    availability_status: str
    total_matching: int
    denominator: int
    pct: float
    standout_games: List[Dict[str, int]]
    offset: int
    limit: int
    moves: List[QualitySupportingMoveOut]
