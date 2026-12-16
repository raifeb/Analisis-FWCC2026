"""Artifact-backed read-only service layer for CHESSPULSE REST API."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Dict, List, Optional

from fastapi import HTTPException

from api.app.core.config import get_settings
from api.app.services.artifacts_bundle import has_bundled_artifact, load_bundled_artifact

VALID_CATEGORIES = {
    "Best",
    "Excellent",
    "Good",
    "Inaccuracy",
    "Mistake",
    "Blunder",
    "Brilliant",
    "Great Move",
    "Book",
    "Miss",
}


class ChessArtifactStore:
    """Loads precomputed chess JSON artifacts from ``artifacts/chess/`` (read-only)."""

    def __init__(self, artifacts_dir: Path, allow_bundled_fallback: bool = False):
        self.artifacts_dir = artifacts_dir
        self.allow_bundled_fallback = allow_bundled_fallback

    def _read_json(self, filename: str) -> Any:
        path = self.artifacts_dir / filename
        if path.exists():
            with open(path, encoding="utf-8") as fh:
                return json.load(fh)
        if self.allow_bundled_fallback and has_bundled_artifact(filename):
            return load_bundled_artifact(filename)
        raise HTTPException(
            status_code=503,
            detail=f"Required precomputed artifact not found: {path.name}",
        )

    def get_health(self) -> Dict[str, Any]:
        games = self._read_json("games.json")
        moves = self._read_json("moves.json")
        evals = self._read_json("evaluation.json")
        meta = self._read_json("analysis_metadata.json")
        return {
            "status": "ok",
            "artifacts_status": "loaded",
            "schema_version": meta.get("schema_version", "2.0-multipv3"),
            "engine_name": meta.get("engine_name", "Stockfish 19"),
            "games_loaded": len(games),
            "moves_loaded": len(moves),
            "evaluations_loaded": len(evals),
        }

    def get_metadata(self) -> Dict[str, Any]:
        meta = dict(self._read_json("analysis_metadata.json"))
        # Never expose local filesystem paths in public API responses (PRD Sec 10.7)
        meta.pop("binary_path", None)
        return meta

    def list_games(self) -> List[Dict[str, Any]]:
        games = self._read_json("games.json")
        return sorted(games, key=lambda g: int(g["game_id"]))

    def _find_game(self, game_id: int) -> Dict[str, Any]:
        for g in self.list_games():
            if int(g["game_id"]) == game_id:
                return g
        raise HTTPException(status_code=404, detail=f"Game {game_id} not found.")

    def _find_summary(self, game_id: int) -> Dict[str, Any]:
        summaries = self._read_json("game_summary.json")
        for s in summaries:
            if int(s["game_id"]) == game_id:
                return s
        raise HTTPException(status_code=404, detail=f"Summary for Game {game_id} not found.")

    def get_game_detail(self, game_id: int) -> Dict[str, Any]:
        g = self._find_game(game_id)
        s = self._find_summary(game_id)
        return {
            "game": g,
            "time_control": g.get("time_control", ""),
            "event": g.get("event", ""),
            "site": g.get("site", ""),
            "white_clock_final_sec": g.get("white_clock_final_sec"),
            "black_clock_final_sec": g.get("black_clock_final_sec"),
            "reference_time_iso": g.get("reference_time_iso"),
            "player_stats": [s["white_stats"], s["black_stats"]],
            "interpretation": {
                "game_id": game_id,
                "positional_advantage_summary": s.get("positional_advantage_summary"),
                "largest_eval_swing": s.get("largest_eval_swing"),
                "most_significant_error": s.get("most_significant_error"),
                "decisive_phase": s.get("decisive_phase"),
                "quality_summary": s.get("quality_summary"),
                "critical_moments_total": s.get("critical_moments_total"),
            },
        }

    def get_game_moves(self, game_id: int) -> List[Dict[str, Any]]:
        self._find_game(game_id)
        moves = [m for m in self._read_json("moves.json") if int(m["game_id"]) == game_id]
        evals = {
            e["move_id"]: e
            for e in self._read_json("evaluation.json")
            if int(e["game_id"]) == game_id
        }
        merged: List[Dict[str, Any]] = []
        for mv in sorted(moves, key=lambda m: int(m["ply"])):
            ev = evals.get(mv["move_id"], {})
            primary_cls = ev.get("primary_classification") or ev.get("move_classification")
            merged.append(
                {
                    "move_id": mv["move_id"],
                    "game_id": int(mv["game_id"]),
                    "ply": int(mv["ply"]),
                    "fullmove_number": int(mv["fullmove_number"]),
                    "color": mv["color"],
                    "player": mv["player"],
                    "san": mv["san"],
                    "uci": mv["uci"],
                    "fen_before": mv["fen_before"],
                    "fen_after": mv["fen_after"],
                    "clock_remaining_sec": (
                        None
                        if mv.get("clock_remaining_sec") is None
                        else int(mv["clock_remaining_sec"])
                    ),
                    "emt_sec": (
                        None if mv.get("emt_sec") is None else int(mv["emt_sec"])
                    ),
                    "clock_anomaly": bool(mv.get("clock_anomaly", False)),
                    "game_phase": mv["game_phase"],
                    "engine_depth_reached": ev.get("engine_depth_reached"),
                    "eval_before_cp_white": ev.get("eval_before_cp_white"),
                    "eval_before_mate_white": ev.get("eval_before_mate_white"),
                    "eval_after_cp_white": ev.get("eval_after_cp_white"),
                    "eval_after_mate_white": ev.get("eval_after_mate_white"),
                    "eval_after_cp_capped_white": ev.get("eval_after_cp_capped_white"),
                    "best_move_uci": ev.get("best_move_uci"),
                    "best_move_san": ev.get("best_move_san"),
                    "pv_top1_uci": ev.get("pv_top1_uci"),
                    "candidate_moves": ev.get("candidate_moves", []),
                    "eval_gap_top2_cp": ev.get("eval_gap_top2_cp"),
                    "wdl_after_white": ev.get("wdl_after_white"),
                    "cp_loss": ev.get("cp_loss"),
                    "win_prob_loss": ev.get("win_prob_loss"),
                    "primary_classification": primary_cls,
                    "move_classification": primary_cls,
                    "contextual_labels": ev.get("contextual_labels", []),
                    "is_critical_moment": bool(ev.get("is_critical_moment", False)),
                    "move_explanation": ev.get("move_explanation"),
                }
            )
        return merged

    def get_game_evaluation(self, game_id: int) -> List[Dict[str, Any]]:
        self._find_game(game_id)
        evals = [
            e for e in self._read_json("evaluation.json") if int(e["game_id"]) == game_id
        ]
        return [
            {
                "ply": int(e["ply"]),
                "fullmove_number": int(e["fullmove_number"]),
                "color": e["color"],
                "san": e["san"],
                "eval_cp_white": int(e["eval_after_cp_white"]),
                "eval_cp_capped_white": int(e["eval_after_cp_capped_white"]),
                "eval_mate_white": e.get("eval_after_mate_white"),
                "cp_loss": float(e["cp_loss"]),
                "primary_classification": e.get("primary_classification") or e["move_classification"],
                "move_classification": e.get("primary_classification") or e["move_classification"],
                "contextual_labels": e.get("contextual_labels", []),
                "is_critical_moment": bool(e["is_critical_moment"]),
                "wdl_white": e["wdl_after_white"],
            }
            for e in sorted(evals, key=lambda x: int(x["ply"]))
        ]

    def get_game_analysis(self, game_id: int) -> Dict[str, Any]:
        detail = self.get_game_detail(game_id)
        moves = self.get_game_moves(game_id)
        meta = self.get_metadata()
        return {
            "game_id": game_id,
            "engine_name": meta.get("engine_name", "Stockfish 19"),
            "nodes_per_position": meta.get("nodes_per_position"),
            "multipv": meta.get("multipv", 3),
            "player_stats": detail["player_stats"],
            "critical_moments": [m for m in moves if m.get("is_critical_moment")],
            "interpretation": detail["interpretation"],
        }

    def get_players_comparison(self) -> Dict[str, Any]:
        return {"players": self._read_json("player_statistics.json")}

    def get_quality_summary(self) -> Dict[str, Any]:
        insights = self._read_json("insights.json")
        mqo = insights.get("move_quality_overview")
        if not mqo:
            raise HTTPException(status_code=503, detail="Move quality overview artifact missing.")

        def _strip_moves(cat: Dict[str, Any]) -> Dict[str, Any]:
            return {k: v for k, v in cat.items() if k != "supporting_moves"}

        return {
            "section_title": mqo["section_title"],
            "total_plies": mqo["total_plies"],
            "plies_per_player": mqo["plies_per_player"],
            "double_counting_note": mqo["double_counting_note"],
            "primary_categories": [_strip_moves(c) for c in mqo["primary_categories"]],
            "contextual_categories": [_strip_moves(c) for c in mqo["contextual_categories"]],
        }

    def get_quality_moves(
        self,
        category: str,
        player: Optional[str] = None,
        game_id: Optional[int] = None,
        offset: int = 0,
        limit: int = 50,
    ) -> Dict[str, Any]:
        if category not in VALID_CATEGORIES:
            raise HTTPException(
                status_code=400,
                detail=f"Invalid category '{category}'. Valid values: {sorted(VALID_CATEGORIES)}",
            )

        insights = self._read_json("insights.json")
        mqo = insights.get("move_quality_overview", {})
        all_cats = mqo.get("primary_categories", []) + mqo.get("contextual_categories", [])
        target = next((c for c in all_cats if c["key"] == category), None)
        if target is None:
            raise HTTPException(status_code=404, detail=f"Category '{category}' not found.")

        moves = target.get("supporting_moves", [])
        if player:
            moves = [m for m in moves if m["player"] == player]
        if game_id is not None:
            moves = [m for m in moves if int(m["game_id"]) == game_id]

        total_matching = len(moves)
        paged = moves[offset : offset + limit]
        return {
            "category": target["key"],
            "label_id": target["label_id"],
            "layer": target["layer"],
            "overlapping_with_primary": target["overlapping_with_primary"],
            "availability_status": target["availability_status"],
            "total_matching": total_matching,
            "denominator": target["denominator"],
            "pct": target["pct"],
            "standout_games": target["standout_games"],
            "offset": offset,
            "limit": limit,
            "moves": paged,
        }

    def get_overview_and_insights(self) -> Dict[str, Any]:
        games = self.list_games()
        players = self._read_json("player_statistics.json")
        raw_insights = dict(self._read_json("insights.json"))
        meta = self.get_metadata()

        # Keep overview payload lean: strip per-move supporting arrays (fetched via /api/quality/moves)
        quality_summary = self.get_quality_summary()
        raw_insights["move_quality_overview"] = quality_summary

        total_plies = sum(int(g["total_plies"]) for g in games)
        cls_counts = raw_insights.get("classification_distribution", {})
        p_acpls = [float(p["overall_acpl"]) for p in players.values()]
        overall_acpl = round(sum(p_acpls) / max(1, len(p_acpls)), 2) if p_acpls else None

        return {
            "kpis": {
                "total_games": len(games),
                "total_plies": total_plies,
                "overall_acpl": overall_acpl,
                "total_best_or_excellent": int(
                    cls_counts.get("Best", 0) + cls_counts.get("Excellent", 0)
                ),
                "total_inaccuracies": int(cls_counts.get("Inaccuracy", 0)),
                "total_mistakes": int(cls_counts.get("Mistake", 0)),
                "total_blunders": int(cls_counts.get("Blunder", 0)),
                "final_score": raw_insights.get("final_score", "Sindarov 7.5 - 5.5 Gukesh D"),
            },
            "result_distribution": raw_insights.get("result_distribution", {}),
            "games": games,
            "players": players,
            "insights": raw_insights,
            "metadata": meta,
        }


def get_store() -> ChessArtifactStore:
    settings = get_settings()
    artifacts_path = Path(settings.artifacts_dir)
    if not artifacts_path.is_absolute():
        candidates = [
            settings.project_root / artifacts_path,
            Path.cwd() / artifacts_path,
        ]
        for candidate in candidates:
            if (candidate / "games.json").exists():
                return ChessArtifactStore(candidate, allow_bundled_fallback=True)
        artifacts_path = candidates[0]
    return ChessArtifactStore(artifacts_path, allow_bundled_fallback=True)
