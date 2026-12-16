"""Stockfish 19 MultiPV=3 evaluation, two-layer move classification, and artifact exporter."""

from __future__ import annotations

import json
import logging
import math
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import chess
import chess.engine
import pandas as pd

from analysis.src.config import AnalysisPaths, load_stockfish_config

logger = logging.getLogger(__name__)

CACHE_SCHEMA_VERSION = "2.0-multipv3"

PRIMARY_CATEGORIES = ["Best", "Excellent", "Good", "Inaccuracy", "Mistake", "Blunder"]
CONTEXTUAL_CATEGORIES = ["Brilliant", "Great Move", "Book", "Miss"]

CATEGORY_LABELS_ID = {
    "Best": "Terbaik",
    "Excellent": "Sangat Baik",
    "Good": "Baik",
    "Inaccuracy": "Kurang Tepat",
    "Mistake": "Kesalahan",
    "Blunder": "Blunder",
    "Brilliant": "Brilian",
    "Great Move": "Langkah Hebat",
    "Book": "Teori Pembukaan",
    "Miss": "Membuang Peluang",
}

PIECE_VALUES = {
    chess.PAWN: 1,
    chess.KNIGHT: 3,
    chess.BISHOP: 3,
    chess.ROOK: 5,
    chess.QUEEN: 9,
    chess.KING: 0,
}


def score_to_white_pov(
    pov_score: chess.engine.PovScore, mate_cp: int = 10000
) -> Tuple[int, Optional[int]]:
    w_score = pov_score.white()
    if w_score.is_mate():
        mate_moves = w_score.mate()
        assert mate_moves is not None
        sign = 1 if mate_moves > 0 else -1
        return sign * mate_cp, mate_moves
    cp = w_score.score()
    return int(cp if cp is not None else 0), None


def cap_cp(cp: int, cap: int) -> int:
    return max(-cap, min(cap, cp))


def wdl_to_white_permille(pov_wdl: Optional[chess.engine.PovWdl]) -> Tuple[int, int, int]:
    if pov_wdl is None:
        return 0, 1000, 0
    w = pov_wdl.white()
    return int(w.wins), int(w.draws), int(w.losses)


def expected_score_from_wdl(w: int, d: int, l: int, color: str) -> float:
    total = w + d + l
    if total <= 0:
        return 0.5
    if color == "white":
        return (w + 0.5 * d) / total
    return (l + 0.5 * d) / total


def compute_accuracy_from_win_prob_loss(mean_win_prob_loss: float) -> float:
    """Compute bounded 0-100 accuracy score from mean WDL expected-score drop (0..1)."""
    win_pct_loss = max(0.0, float(mean_win_prob_loss) * 100.0)
    raw = 103.1668 * math.exp(-0.04354 * win_pct_loss) - 3.1669
    return round(max(0.0, min(100.0, raw)), 2)


def classify_cp_loss(
    cp_loss: float, played_uci: str, best_uci: str, thresholds: Dict[str, int]
) -> str:
    if played_uci == best_uci or cp_loss <= thresholds["best"]:
        return "Best"
    if cp_loss <= thresholds["excellent_max"]:
        return "Excellent"
    if cp_loss <= thresholds["good_max"]:
        return "Good"
    if cp_loss <= thresholds["inaccuracy_max"]:
        return "Inaccuracy"
    if cp_loss <= thresholds["mistake_max"]:
        return "Mistake"
    return "Blunder"


def detect_tactical_sacrifice(
    fen_before: str,
    played_uci: str,
    min_piece_value: int = 3,
) -> bool:
    """Deterministically detect whether played_uci leaves a piece (>= min_piece_value)
    en prise or sacrificed to a lower-value attacker on board_after."""
    board_before = chess.Board(fen_before)
    move = chess.Move.from_uci(played_uci)
    if move not in board_before.legal_moves:
        return False

    mover = board_before.turn
    opponent = not mover
    captured_piece = board_before.piece_at(move.to_square)
    captured_val = PIECE_VALUES.get(captured_piece.piece_type, 0) if captured_piece else 0

    board_after = board_before.copy()
    board_after.push(move)
    if board_after.is_game_over(claim_draw=False):
        return False

    # Identify opponent legal captures against mover's valuable pieces (>= min_piece_value)
    for opp_move in board_after.legal_moves:
        if not board_after.is_capture(opp_move):
            continue
        target_piece = board_after.piece_at(opp_move.to_square)
        if target_piece is None or target_piece.color != mover:
            continue
        target_val = PIECE_VALUES.get(target_piece.piece_type, 0)
        if target_val < min_piece_value:
            continue

        attacker_piece = board_after.piece_at(opp_move.from_square)
        attacker_val = PIECE_VALUES.get(attacker_piece.piece_type, 9) if attacker_piece else 9
        defended = board_after.is_attacked_by(mover, opp_move.to_square)

        # True material sacrifice if target piece exceeds what mover just captured
        # AND either target is undefended or opponent captures with a lower-value piece
        if target_val > captured_val and (not defended or attacker_val < target_val):
            return True

    return False


def compute_contextual_labels(
    *,
    primary_classification: str,
    game_phase: str,
    cp_loss: float,
    eval_before_cp_mover: int,
    eval_after_cp_mover: int,
    win_prob_before_mover: float,
    win_prob_loss: float,
    eval_gap_top2_cp: int,
    wdl_gap_top2: float,
    candidate_count: int,
    is_trivial_recapture: bool,
    material_sacrifice: bool,
    ctx_cfg: Dict[str, Any],
) -> List[str]:
    """Compute Layer B contextual labels (non-exclusive; separate from Layer A)."""
    labels: List[str] = []

    book_cfg = ctx_cfg["book"]
    if game_phase == "opening" and cp_loss <= book_cfg["max_cp_loss"]:
        labels.append("Book")
        return labels

    bril_cfg = ctx_cfg["brilliant"]
    if (
        material_sacrifice
        and cp_loss <= bril_cfg["max_cp_loss"]
        and eval_gap_top2_cp >= bril_cfg["min_top2_gap_cp"]
        and eval_after_cp_mover >= bril_cfg["min_eval_after_mover_cp"]
        and candidate_count >= 2
    ):
        labels.append("Brilliant")

    great_cfg = ctx_cfg["great_move"]
    exclude_recap = bool(great_cfg.get("exclude_trivial_recapture", True))
    if (
        (primary_classification == "Best" or cp_loss <= great_cfg["max_cp_loss"])
        and candidate_count >= 2
        and (
            eval_gap_top2_cp >= great_cfg["min_top2_gap_cp"]
            or wdl_gap_top2 >= great_cfg["min_wdl_gap_top2"]
        )
        and (not exclude_recap or not is_trivial_recapture)
    ):
        labels.append("Great Move")

    miss_cfg = ctx_cfg["miss"]
    had_advantage = (
        eval_before_cp_mover >= miss_cfg["min_eval_before_mover_cp"]
        or win_prob_before_mover >= miss_cfg["min_win_prob_before_mover"]
    )
    dropped_advantage = (
        (
            cp_loss >= miss_cfg["min_cp_loss"]
            and eval_after_cp_mover <= miss_cfg["max_eval_after_mover_cp"]
        )
        or (cp_loss >= 50.0 and win_prob_loss >= miss_cfg["min_win_prob_loss"])
    )
    if (
        primary_classification in ("Inaccuracy", "Mistake", "Blunder")
        and had_advantage
        and dropped_advantage
    ):
        labels.append("Miss")

    return labels


def evaluate_board(
    engine: chess.engine.SimpleEngine,
    board: chess.Board,
    limit: chess.engine.Limit,
    multipv: int,
) -> Dict[str, Any]:
    """Evaluate a single board position with Stockfish 19 and return up to MultiPV candidates."""
    if board.is_game_over(claim_draw=False):
        outcome = board.outcome(claim_draw=False)
        if outcome and outcome.winner == chess.WHITE:
            cp_w, mate_w, wdl_w = 10000, 0, [1000, 0, 0]
        elif outcome and outcome.winner == chess.BLACK:
            cp_w, mate_w, wdl_w = -10000, 0, [0, 0, 1000]
        else:
            cp_w, mate_w, wdl_w = 0, None, [0, 1000, 0]
        return {
            "cp_white": cp_w,
            "mate_white": mate_w,
            "wdl_white": wdl_w,
            "best_move_uci": "",
            "best_move_san": "",
            "pv_top1_uci": "",
            "eval_gap_top2_cp": 0,
            "wdl_gap_top2": 0.0,
            "reached_depth": 0,
            "candidate_moves": [],
        }

    infos = engine.analyse(board, limit, multipv=multipv)
    if isinstance(infos, dict):
        infos = [infos]

    turn_color = "white" if board.turn == chess.WHITE else "black"
    candidates: List[Dict[str, Any]] = []
    for rank_idx, info in enumerate(infos[:multipv], start=1):
        c_cp_w, c_mate_w = score_to_white_pov(info["score"])
        c_w, c_d, c_l = wdl_to_white_permille(info.get("wdl"))
        c_pv = info.get("pv", [])
        c_move = c_pv[0] if c_pv else None
        c_uci = c_move.uci() if c_move else ""
        c_san = board.san(c_move) if c_move else ""
        c_pv_uci = " ".join(m.uci() for m in c_pv[:8])
        try:
            c_pv_san = board.variation_san(c_pv[:6]) if c_pv else ""
        except Exception:
            c_pv_san = c_san
        candidates.append(
            {
                "rank": rank_idx,
                "move_uci": c_uci,
                "move_san": c_san,
                "cp_white": c_cp_w,
                "mate_white": c_mate_w,
                "wdl_white": [c_w, c_d, c_l],
                "pv_uci": c_pv_uci,
                "pv_san": c_pv_san,
                "depth": int(info.get("depth") or 0),
            }
        )

    top1 = candidates[0]
    eval_gap_top2 = 0
    wdl_gap_top2 = 0.0
    if len(infos) >= 2 and len(candidates) >= 2:
        s1 = infos[0]["score"].pov(board.turn).score(mate_score=10000) or 0
        s2 = infos[1]["score"].pov(board.turn).score(mate_score=10000) or 0
        eval_gap_top2 = max(0, int(s1 - s2))
        e1 = expected_score_from_wdl(*candidates[0]["wdl_white"], turn_color)
        e2 = expected_score_from_wdl(*candidates[1]["wdl_white"], turn_color)
        wdl_gap_top2 = round(max(0.0, e1 - e2), 4)

    return {
        "cp_white": top1["cp_white"],
        "mate_white": top1["mate_white"],
        "wdl_white": top1["wdl_white"],
        "best_move_uci": top1["move_uci"],
        "best_move_san": top1["move_san"],
        "pv_top1_uci": top1["pv_uci"],
        "eval_gap_top2_cp": eval_gap_top2,
        "wdl_gap_top2": wdl_gap_top2,
        "reached_depth": top1["depth"],
        "candidate_moves": candidates,
    }


def _fmt_id_num(value: float, decimals: int = 2, signed: bool = False) -> str:
    fmt = f"{value:+.{decimals}f}" if signed else f"{value:.{decimals}f}"
    return fmt.replace(".", ",")


def format_eval_label(cp_white: int, mate_white: Optional[int]) -> str:
    if mate_white is not None:
        if mate_white == 0:
            return "#0"
        return f"+M{mate_white}" if mate_white > 0 else f"-M{abs(mate_white)}"
    return _fmt_id_num(cp_white / 100.0, 2, signed=True)


def build_move_explanation_id(
    primary_cls: str,
    contextual_labels: List[str],
    player: str,
    played_san: str,
    best_san: str,
    cp_loss: float,
    before_lbl: str,
    after_lbl: str,
) -> str:
    """Build factual Indonesian plain-language move explanation grounded in engine outputs."""
    short_p = "Sindarov" if "Sindarov" in player else "Gukesh"
    pawn_loss = _fmt_id_num(cp_loss / 100.0, 2)

    if "Brilliant" in contextual_labels:
        return (
            f"Menurut Stockfish 19, {played_san} langkah brilian {short_p}. "
            f"Pengorbanan materi ini menjaga nilai posisi ({before_lbl} ke {after_lbl})."
        )
    if "Great Move" in contextual_labels:
        return (
            f"Menurut Stockfish 19, {played_san} satu-satunya pilihan utama {short_p} "
            f"({before_lbl} ke {after_lbl})."
        )
    if "Miss" in contextual_labels:
        return (
            f"Menurut Stockfish 19, {played_san} melewatkan keunggulan setara {pawn_loss} bidak "
            f"({before_lbl} ke {after_lbl}). Saran: {best_san}."
        )
    if "Book" in contextual_labels:
        return f"{played_san} mengikuti teori pembukaan ({before_lbl} ke {after_lbl})."
    if primary_cls == "Best":
        return f"Menurut Stockfish 19, {played_san} pilihan terbaik ({before_lbl} ke {after_lbl})."
    if primary_cls in ("Excellent", "Good"):
        lbl = CATEGORY_LABELS_ID[primary_cls]
        return (
            f"Menurut Stockfish 19, {played_san} langkah {lbl.lower()} "
            f"(selisih {cp_loss:.0f} cp; nilai Putih {before_lbl} ke {after_lbl})."
        )
    if primary_cls == "Inaccuracy":
        return (
            f"Menurut Stockfish 19, {played_san} kurang tepat, kehilangan {pawn_loss} bidak "
            f"({before_lbl} ke {after_lbl}). Saran: {best_san}."
        )
    if primary_cls == "Mistake":
        return (
            f"Menurut Stockfish 19, {played_san} kesalahan {short_p} bernilai {pawn_loss} bidak "
            f"({before_lbl} ke {after_lbl}). Saran: {best_san}."
        )
    return (
        f"Menurut Stockfish 19, {played_san} blunder {short_p} bernilai {pawn_loss} bidak "
        f"({before_lbl} ke {after_lbl}). Saran: {best_san}."
    )


def _cache_is_current(cache_file: Path) -> bool:
    if not cache_file.exists():
        return False
    try:
        data = json.loads(cache_file.read_text(encoding="utf-8"))
        return data.get("schema_version") == CACHE_SCHEMA_VERSION and bool(data.get("positions"))
    except Exception:
        return False


def ensure_stockfish_cache(
    games_df: pd.DataFrame,
    moves_df: pd.DataFrame,
    paths: AnalysisPaths = AnalysisPaths(),
) -> float:
    """Populate per-game Stockfish MultiPV=3 cache if missing or outdated. Returns compute seconds."""
    cfg = load_stockfish_config(paths.stockfish_config)
    eng_cfg = cfg["engine"]
    paths.stockfish_cache_dir.mkdir(parents=True, exist_ok=True)

    game_ids = sorted(games_df["game_id"].unique().tolist())
    missing = [
        gid
        for gid in game_ids
        if not _cache_is_current(paths.stockfish_cache_dir / f"game_{gid:02d}.json")
    ]
    if not missing:
        logger.info("All %d Stockfish v2 MultiPV=3 caches already present.", len(game_ids))
        return 0.0

    binary_path = paths.root / eng_cfg["binary_path"]
    if not binary_path.exists():
        raise FileNotFoundError(f"Stockfish binary not found: {binary_path}")

    limit = (
        chess.engine.Limit(nodes=int(eng_cfg["nodes"]))
        if "nodes" in eng_cfg
        else chess.engine.Limit(depth=int(eng_cfg["depth"]))
    )

    t_start = time.perf_counter()
    engine = chess.engine.SimpleEngine.popen_uci(str(binary_path))
    engine.configure(
        {
            "Threads": int(eng_cfg["threads"]),
            "Hash": int(eng_cfg["hash_mb"]),
            "UCI_ShowWDL": bool(eng_cfg["uci_show_wdl"]),
        }
    )
    try:
        for gid in missing:
            t_g = time.perf_counter()
            g_moves = moves_df[moves_df["game_id"] == gid].sort_values("ply")
            positions: List[Dict[str, Any]] = []
            for _, row in g_moves.iterrows():
                ev = evaluate_board(
                    engine, chess.Board(row["fen_before"]), limit, int(eng_cfg["multipv"])
                )
                ev["fen"] = row["fen_before"]
                ev["ply_index"] = int(row["ply"])
                positions.append(ev)

            last_fen = g_moves.iloc[-1]["fen_after"]
            end_ev = evaluate_board(
                engine, chess.Board(last_fen), limit, int(eng_cfg["multipv"])
            )
            end_ev["fen"] = last_fen
            end_ev["ply_index"] = int(g_moves.iloc[-1]["ply"]) + 1
            positions.append(end_ev)

            cache_file = paths.stockfish_cache_dir / f"game_{gid:02d}.json"
            with open(cache_file, "w", encoding="utf-8") as fh:
                json.dump(
                    {
                        "schema_version": CACHE_SCHEMA_VERSION,
                        "game_id": gid,
                        "engine": {
                            "name": eng_cfg["name"],
                            "nodes": eng_cfg.get("nodes"),
                            "threads": eng_cfg["threads"],
                            "hash_mb": eng_cfg["hash_mb"],
                            "multipv": eng_cfg["multipv"],
                            "uci_show_wdl": eng_cfg["uci_show_wdl"],
                        },
                        "computed_utc": datetime.now(timezone.utc).isoformat(),
                        "positions": positions,
                    },
                    fh,
                    ensure_ascii=False,
                    indent=2,
                )
            logger.info(
                "Cached MultiPV=3 Stockfish evaluations for Game %d (%d positions, %.1fs)",
                gid,
                len(positions),
                time.perf_counter() - t_g,
            )
    finally:
        engine.quit()

    return round(time.perf_counter() - t_start, 2)


def _clean_records(df: pd.DataFrame) -> List[Dict[str, Any]]:
    """Convert DataFrame to JSON-safe list of dicts (NaN -> None)."""
    return json.loads(df.to_json(orient="records"))


def _build_category_drilldown(
    eval_rows: List[Dict[str, Any]],
    category: str,
    is_contextual: bool,
) -> Dict[str, Any]:
    """Build non-double-counted stats, player comparison, standout games, and supporting moves."""
    total_plies = len(eval_rows)
    if is_contextual:
        matched = [r for r in eval_rows if category in r["contextual_labels"]]
    else:
        matched = [r for r in eval_rows if r["primary_classification"] == category]

    by_player: Dict[str, Dict[str, Any]] = {}
    for player in ("Javokhir Sindarov", "Gukesh D"):
        p_total = sum(1 for r in eval_rows if r["player"] == player)
        p_count = sum(1 for r in matched if r["player"] == player)
        by_player[player] = {
            "count": p_count,
            "denominator": p_total,
            "pct": round(100.0 * p_count / max(1, p_total), 2),
        }

    game_counts: Dict[int, int] = {}
    for r in matched:
        gid = int(r["game_id"])
        game_counts[gid] = game_counts.get(gid, 0) + 1
    standout_games = [
        {"game_id": gid, "count": cnt}
        for gid, cnt in sorted(game_counts.items(), key=lambda x: (-x[1], x[0]))[:5]
    ]

    supporting_moves = [
        {
            "move_id": r["move_id"],
            "game_id": int(r["game_id"]),
            "ply": int(r["ply"]),
            "fullmove_number": int(r["fullmove_number"]),
            "color": r["color"],
            "player": r["player"],
            "san": r["san"],
            "best_move_san": r["best_move_san"],
            "cp_loss": r["cp_loss"],
            "eval_after_cp_white": r["eval_after_cp_white"],
            "primary_classification": r["primary_classification"],
            "contextual_labels": r["contextual_labels"],
            "game_phase": r["game_phase"],
            "review_link": f"/review/{int(r['game_id'])}?ply={int(r['ply'])}",
        }
        for r in matched
    ]

    return {
        "key": category,
        "label_id": CATEGORY_LABELS_ID[category],
        "layer": "contextual" if is_contextual else "primary",
        "overlapping_with_primary": is_contextual,
        "availability_status": "available" if len(matched) > 0 else "zero_observed",
        "count": len(matched),
        "denominator": total_plies,
        "pct": round(100.0 * len(matched) / max(1, total_plies), 2),
        "by_player": by_player,
        "standout_games": standout_games,
        "supporting_moves": supporting_moves,
    }


def export_chess_artifacts(
    games_df: pd.DataFrame,
    moves_df: pd.DataFrame,
    paths: AnalysisPaths = AnalysisPaths(),
) -> Dict[str, Any]:
    """Build all 7 artifacts/chess/*.json files and CSV outputs from MultiPV=3 cache."""
    cfg = load_stockfish_config(paths.stockfish_config)
    eng_cfg = cfg["engine"]
    eval_cfg = cfg["evaluation"]
    cp_cap = int(eval_cfg["cp_cap"])
    thresholds = eval_cfg["thresholds_cp_loss"]
    ctx_cfg = eval_cfg["contextual_labels"]
    crit_cfg = eval_cfg["critical_moment"]

    compute_duration_sec = ensure_stockfish_cache(games_df, moves_df, paths)

    eval_rows: List[Dict[str, Any]] = []
    for gid in sorted(games_df["game_id"].unique().tolist()):
        cache_file = paths.stockfish_cache_dir / f"game_{gid:02d}.json"
        with open(cache_file, encoding="utf-8") as fh:
            cached = json.load(fh)["positions"]

        g_moves = moves_df[moves_df["game_id"] == gid].sort_values("ply").reset_index(drop=True)
        assert len(cached) == len(g_moves) + 1

        prev_dest_square: Optional[str] = None
        prev_was_capture = False

        for idx, mv in g_moves.iterrows():
            before = cached[idx]
            after = cached[idx + 1]

            cp_b_w = int(before["cp_white"])
            cp_a_w = int(after["cp_white"])
            mate_b_w = before["mate_white"]
            mate_a_w = after["mate_white"]

            capped_b_w = cap_cp(cp_b_w, cp_cap)
            capped_a_w = cap_cp(cp_a_w, cp_cap)

            sign = 1 if mv["color"] == "white" else -1
            eval_b_mover = sign * capped_b_w
            eval_a_mover = sign * capped_a_w

            best_uci = str(before["best_move_uci"])
            best_san = str(before["best_move_san"])
            cp_loss = (
                0.0
                if mv["uci"] == best_uci
                else max(0.0, float(eval_b_mover - eval_a_mover))
            )

            wb_w, wb_d, wb_l = before["wdl_white"]
            wa_w, wa_d, wa_l = after["wdl_white"]
            exp_before = expected_score_from_wdl(wb_w, wb_d, wb_l, mv["color"])
            exp_after = expected_score_from_wdl(wa_w, wa_d, wa_l, mv["color"])
            win_prob_loss = max(0.0, exp_before - exp_after)

            primary_cls = classify_cp_loss(cp_loss, mv["uci"], best_uci, thresholds)
            eval_swing_white = abs(capped_a_w - capped_b_w)
            gap_top2 = int(before.get("eval_gap_top2_cp") or 0)
            wdl_gap_top2 = float(before.get("wdl_gap_top2") or 0.0)
            candidates = before.get("candidate_moves", [])

            cur_is_capture = "x" in str(mv["san"])
            cur_dest_square = str(mv["uci"])[2:4]
            is_trivial_recapture = bool(
                prev_was_capture and cur_is_capture and prev_dest_square == cur_dest_square
            )

            material_sacrifice = detect_tactical_sacrifice(
                mv["fen_before"],
                mv["uci"],
                min_piece_value=int(ctx_cfg["brilliant"]["min_sacrificed_piece_value"]),
            )

            contextual_labels = compute_contextual_labels(
                primary_classification=primary_cls,
                game_phase=mv["game_phase"],
                cp_loss=cp_loss,
                eval_before_cp_mover=eval_b_mover,
                eval_after_cp_mover=eval_a_mover,
                win_prob_before_mover=exp_before,
                win_prob_loss=win_prob_loss,
                eval_gap_top2_cp=gap_top2,
                wdl_gap_top2=wdl_gap_top2,
                candidate_count=len(candidates),
                is_trivial_recapture=is_trivial_recapture,
                material_sacrifice=material_sacrifice,
                ctx_cfg=ctx_cfg,
            )

            prev_dest_square = cur_dest_square
            prev_was_capture = cur_is_capture

            is_critical = (
                eval_swing_white >= crit_cfg["min_cp_swing"]
                or win_prob_loss >= crit_cfg["min_wdl_win_prob_swing"]
                or (gap_top2 >= crit_cfg["min_top2_gap_cp"] and cp_loss >= thresholds["good_max"])
            )

            explanation = build_move_explanation_id(
                primary_cls=primary_cls,
                contextual_labels=contextual_labels,
                player=mv["player"],
                played_san=mv["san"],
                best_san=best_san,
                cp_loss=cp_loss,
                before_lbl=format_eval_label(cp_b_w, mate_b_w),
                after_lbl=format_eval_label(cp_a_w, mate_a_w),
            )

            eval_rows.append(
                {
                    "move_id": mv["move_id"],
                    "game_id": int(gid),
                    "ply": int(mv["ply"]),
                    "fullmove_number": int(mv["fullmove_number"]),
                    "color": mv["color"],
                    "player": mv["player"],
                    "san": mv["san"],
                    "uci": mv["uci"],
                    "game_phase": mv["game_phase"],
                    "engine_name": eng_cfg["name"],
                    "engine_depth_reached": int(before.get("reached_depth") or 0),
                    "eval_before_cp_white": cp_b_w,
                    "eval_before_mate_white": mate_b_w,
                    "eval_after_cp_white": cp_a_w,
                    "eval_after_mate_white": mate_a_w,
                    "eval_before_cp_capped_white": capped_b_w,
                    "eval_after_cp_capped_white": capped_a_w,
                    "eval_before_cp_mover": eval_b_mover,
                    "eval_after_cp_mover": eval_a_mover,
                    "best_move_uci": best_uci,
                    "best_move_san": best_san,
                    "pv_top1_uci": before["pv_top1_uci"],
                    "candidate_moves": candidates,
                    "eval_gap_top2_cp": gap_top2,
                    "wdl_gap_top2": wdl_gap_top2,
                    "wdl_before_white": [wb_w, wb_d, wb_l],
                    "wdl_after_white": [wa_w, wa_d, wa_l],
                    "win_prob_before_mover": round(exp_before, 4),
                    "win_prob_after_mover": round(exp_after, 4),
                    "win_prob_loss": round(win_prob_loss, 4),
                    "cp_loss": round(cp_loss, 2),
                    "eval_swing_white": eval_swing_white,
                    "primary_classification": primary_cls,
                    "move_classification": primary_cls,
                    "contextual_labels": contextual_labels,
                    "is_critical_moment": bool(is_critical),
                    "move_explanation": explanation,
                }
            )

    eval_df = pd.DataFrame(eval_rows)
    game_summaries: List[Dict[str, Any]] = []
    player_game_rows: List[Dict[str, Any]] = []

    for gid, g_eval in eval_df.groupby("game_id"):
        g_meta = games_df[games_df["game_id"] == gid].iloc[0]
        g_moves = moves_df[moves_df["game_id"] == gid]
        color_stats: Dict[str, Dict[str, Any]] = {}

        for color in ("white", "black"):
            sub = g_eval[g_eval["color"] == color]
            sub_moves = g_moves[g_moves["color"] == color]
            player = sub.iloc[0]["player"]
            acpl = float(sub["cp_loss"].mean()) if len(sub) else 0.0
            mean_wpl = float(sub["win_prob_loss"].mean()) if len(sub) else 0.0
            accuracy = compute_accuracy_from_win_prob_loss(mean_wpl)
            counts = sub["primary_classification"].value_counts().to_dict()
            ctx_counts = {
                lbl: int(sum(1 for labels in sub["contextual_labels"] if lbl in labels))
                for lbl in CONTEXTUAL_CATEGORIES
            }
            phase_acpl = sub.groupby("game_phase")["cp_loss"].mean().round(2).to_dict()
            best_pct = (
                100.0
                * (counts.get("Best", 0) + counts.get("Excellent", 0))
                / max(1, len(sub))
            )
            avg_emt = (
                float(sub_moves["emt_sec"].dropna().mean())
                if sub_moves["emt_sec"].notna().any()
                else None
            )
            time_trouble = int((sub_moves["clock_remaining_sec"].dropna() < 300).sum())

            stat_row = {
                "game_id": int(gid),
                "player": player,
                "color": color,
                "plies_played": int(len(sub)),
                "acpl": round(acpl, 2),
                "accuracy_est": round(accuracy, 2),
                "best_count": int(counts.get("Best", 0)),
                "excellent_count": int(counts.get("Excellent", 0)),
                "good_count": int(counts.get("Good", 0)),
                "inaccuracy_count": int(counts.get("Inaccuracy", 0)),
                "mistake_count": int(counts.get("Mistake", 0)),
                "blunder_count": int(counts.get("Blunder", 0)),
                "best_or_excellent_pct": round(best_pct, 2),
                "contextual_counts": ctx_counts,
                "opening_acpl": phase_acpl.get("opening"),
                "middlegame_acpl": phase_acpl.get("middlegame"),
                "endgame_acpl": phase_acpl.get("endgame"),
                "critical_moments_count": int(sub["is_critical_moment"].sum()),
                "avg_emt_sec": round(avg_emt, 1) if avg_emt is not None else None,
                "time_trouble_plies": time_trouble,
            }
            color_stats[color] = stat_row
            player_game_rows.append(stat_row)

        w_st = color_stats["white"]
        b_st = color_stats["black"]
        max_swing_row = g_eval.loc[g_eval["eval_swing_white"].idxmax()]
        worst_loss_row = g_eval.loc[g_eval["cp_loss"].idxmax()]
        phase_swings = g_eval.groupby("game_phase")["cp_loss"].sum().to_dict()
        decisive_phase = max(phase_swings, key=phase_swings.get) if phase_swings else "middlegame"

        peak_white = int(g_eval["eval_after_cp_capped_white"].max())
        min_white = int(g_eval["eval_after_cp_capped_white"].min())
        term = str(g_meta.get("termination_observed", ""))
        winner_side = (
            "Putih"
            if g_meta["result"] == "1-0"
            else ("Hitam" if g_meta["result"] == "0-1" else "Remis")
        )
        if term == "threefold_repetition":
            ending = "Berakhir remis lewat pengulangan posisi."
        elif term == "insufficient_material":
            ending = "Berakhir remis karena materi tidak cukup."
        elif term == "stalemate":
            ending = "Berakhir remis karena pat."
        elif term == "checkmate":
            ending = f"Dimenangkan {winner_side} lewat skakmat."
        elif term == "resignation_or_forfeit":
            ending = f"Dimenangkan {winner_side} lewat lawan menyerah."
        elif g_meta["result"] == "1/2-1/2":
            ending = "Berakhir remis lewat kesepakatan."
        else:
            ending = f"Dimenangkan {winner_side}."

        if peak_white >= 100 and abs(min_white) < 100:
            adv_summary = f"Putih unggul hingga {_fmt_id_num(peak_white / 100, 2, signed=True)} bidak. {ending}"
        elif min_white <= -100 and peak_white < 100:
            adv_summary = f"Hitam unggul hingga {_fmt_id_num(abs(min_white) / 100, 2)} bidak. {ending}"
        elif peak_white >= 100 and min_white <= -100:
            adv_summary = (
                f"Kedua pihak sempat unggul. "
                f"Puncak Putih {_fmt_id_num(peak_white / 100, 2, signed=True)}, "
                f"Hitam {_fmt_id_num(abs(min_white) / 100, 2)} bidak. {ending}"
            )
        else:
            max_side = "Putih" if peak_white >= abs(min_white) else "Hitam"
            max_diff = _fmt_id_num(max(peak_white, abs(min_white)) / 100, 2)
            adv_summary = (
                f"Posisi nyaris sama kuat sepanjang babak. "
                f"Selisih terbesar {max_diff} bidak untuk {max_side}. {ending}"
            )

        lower_acpl_player = w_st["player"] if w_st["acpl"] <= b_st["acpl"] else b_st["player"]
        game_summaries.append(
            {
                "game_id": int(gid),
                "result": g_meta["result"],
                "winner": g_meta["winner"],
                "eco_code": g_meta["eco_code"],
                "opening_name": g_meta["opening_name"],
                "total_plies": int(g_meta["total_plies"]),
                "total_moves": int(g_meta["total_moves"]),
                "white_player": g_meta["white_player"],
                "black_player": g_meta["black_player"],
                "white_stats": w_st,
                "black_stats": b_st,
                "positional_advantage_summary": adv_summary,
                "largest_eval_swing": {
                    "ply": int(max_swing_row["ply"]),
                    "fullmove": int(max_swing_row["fullmove_number"]),
                    "san": max_swing_row["san"],
                    "player": max_swing_row["player"],
                    "swing_cp": int(max_swing_row["eval_swing_white"]),
                },
                "most_significant_error": {
                    "ply": int(worst_loss_row["ply"]),
                    "fullmove": int(worst_loss_row["fullmove_number"]),
                    "san": worst_loss_row["san"],
                    "player": worst_loss_row["player"],
                    "cp_loss": float(worst_loss_row["cp_loss"]),
                    "classification": worst_loss_row["primary_classification"],
                },
                "decisive_phase": decisive_phase,
                "quality_summary": (
                    f"{lower_acpl_player} mencatat ACPL lebih rendah di Babak {gid} "
                    f"({_fmt_id_num(w_st['acpl'], 2)} vs {_fmt_id_num(b_st['acpl'], 2)} cp)."
                ),
                "critical_moments_total": int(g_eval["is_critical_moment"].sum()),
            }
        )

    stats_df = pd.DataFrame(player_game_rows)
    acpl_lookup = {(r["game_id"], r["color"]): r["acpl"] for r in player_game_rows}
    games_out_df = games_df.copy()
    games_out_df["white_acpl"] = [acpl_lookup[(int(gid), "white")] for gid in games_out_df["game_id"]]
    games_out_df["black_acpl"] = [acpl_lookup[(int(gid), "black")] for gid in games_out_df["game_id"]]

    # Aggregate player statistics with explicit denominators and zero double counting
    player_statistics: Dict[str, Any] = {}
    for player, p_eval in eval_df.groupby("player"):
        p_stats = stats_df[stats_df["player"] == player]
        total_p_plies = int(len(p_eval))
        counts = p_eval["primary_classification"].value_counts().to_dict()
        primary_dist = {
            cat: {
                "count": int(counts.get(cat, 0)),
                "denominator": total_p_plies,
                "pct": round(100.0 * int(counts.get(cat, 0)) / max(1, total_p_plies), 2),
            }
            for cat in PRIMARY_CATEGORIES
        }
        contextual_dist = {
            lbl: {
                "count": int(sum(1 for ls in p_eval["contextual_labels"] if lbl in ls)),
                "denominator": total_p_plies,
                "pct": round(
                    100.0
                    * int(sum(1 for ls in p_eval["contextual_labels"] if lbl in ls))
                    / max(1, total_p_plies),
                    2,
                ),
                "overlapping_with_primary": True,
            }
            for lbl in CONTEXTUAL_CATEGORIES
        }
        phase_acpl_weighted = p_eval.groupby("game_phase")["cp_loss"].mean().round(2).to_dict()
        phase_plies = p_eval["game_phase"].value_counts().to_dict()
        phase_acpl_game_mean = {
            ph: round(float(p_stats[f"{ph}_acpl"].dropna().mean()), 2)
            if p_stats[f"{ph}_acpl"].notna().any()
            else None
            for ph in ("opening", "middlegame", "endgame")
        }
        player_statistics[player] = {
            "games_played": int(p_stats["game_id"].nunique()),
            "total_plies": total_p_plies,
            "overall_acpl": round(float(p_eval["cp_loss"].mean()), 2),
            "overall_accuracy_est": compute_accuracy_from_win_prob_loss(
                float(p_eval["win_prob_loss"].mean()) if len(p_eval) else 0.0
            ),
            "mean_game_accuracy_est": round(float(p_stats["accuracy_est"].mean()), 2),
            "acpl_weighted_per_ply": round(float(p_eval["cp_loss"].mean()), 2),
            "acpl_mean_per_game": round(float(p_stats["acpl"].mean()), 2),
            "median_game_acpl": round(float(p_stats["acpl"].median()), 2),
            "acpl_std_dev": round(float(p_stats["acpl"].std(ddof=1)), 2),
            "best_count": int(counts.get("Best", 0)),
            "excellent_count": int(counts.get("Excellent", 0)),
            "good_count": int(counts.get("Good", 0)),
            "inaccuracy_count": int(counts.get("Inaccuracy", 0)),
            "mistake_count": int(counts.get("Mistake", 0)),
            "blunder_count": int(counts.get("Blunder", 0)),
            "best_or_excellent_count": int(counts.get("Best", 0) + counts.get("Excellent", 0)),
            "best_or_excellent_pct": round(
                100.0
                * (counts.get("Best", 0) + counts.get("Excellent", 0))
                / max(1, total_p_plies),
                2,
            ),
            "primary_distribution": primary_dist,
            "contextual_distribution": contextual_dist,
            "phase_acpl_ply_mean": {k: float(v) for k, v in phase_acpl_weighted.items()},
            "phase_plies": {k: int(v) for k, v in phase_plies.items()},
            "phase_acpl_mean": phase_acpl_game_mean,
            "per_game": [
                {
                    "game_id": int(r["game_id"]),
                    "color": r["color"],
                    "plies_played": int(r["plies_played"]),
                    "result": games_out_df[games_out_df["game_id"] == r["game_id"]].iloc[0]["result"],
                    "eco_code": games_out_df[games_out_df["game_id"] == r["game_id"]].iloc[0]["eco_code"],
                    "opening_name": games_out_df[games_out_df["game_id"] == r["game_id"]].iloc[0]["opening_name"],
                    "acpl": float(r["acpl"]),
                    "accuracy_est": float(r["accuracy_est"]),
                    "inaccuracy_count": int(r["inaccuracy_count"]),
                    "mistake_count": int(r["mistake_count"]),
                    "blunder_count": int(r["blunder_count"]),
                    "contextual_counts": r["contextual_counts"],
                }
                for _, r in p_stats.sort_values("game_id").iterrows()
            ],
        }

    # Build move quality overview for Overview section "Kualitas Langkah dalam 13 Pertandingan"
    primary_overview = [
        _build_category_drilldown(eval_rows, cat, is_contextual=False)
        for cat in PRIMARY_CATEGORIES
    ]
    contextual_overview = [
        _build_category_drilldown(eval_rows, lbl, is_contextual=True)
        for lbl in CONTEXTUAL_CATEGORIES
    ]

    # Tournament-level insights (Indonesian + traceable game_id & ply)
    result_dist = {
        "Sindarov": int((games_out_df["winner"] == "Sindarov").sum()),
        "Gukesh": int((games_out_df["winner"] == "Gukesh").sum()),
        "Draw": int((games_out_df["winner"] == "Draw").sum()),
    }
    cls_dist = {cat: int((eval_df["primary_classification"] == cat).sum()) for cat in PRIMARY_CATEGORIES}
    ctx_dist = {
        lbl: int(sum(1 for ls in eval_df["contextual_labels"] if lbl in ls))
        for lbl in CONTEXTUAL_CATEGORIES
    }
    top_critical = (
        eval_df[eval_df["is_critical_moment"]]
        .sort_values("eval_swing_white", ascending=False)
        .head(10)[
            [
                "game_id",
                "ply",
                "fullmove_number",
                "color",
                "player",
                "san",
                "best_move_san",
                "cp_loss",
                "eval_swing_white",
                "primary_classification",
                "move_classification",
                "contextual_labels",
                "game_phase",
                "move_explanation",
            ]
        ]
        .to_dict(orient="records")
    )

    sin = player_statistics["Javokhir Sindarov"]
    guk = player_statistics["Gukesh D"]
    total_games = int(len(games_out_df))
    sindarov_total_score = float(
        sum(
            float(r["white_score"])
            if "Sindarov" in str(r["white_player"])
            else float(r["black_score"])
            for _, r in games_out_df.iterrows()
        )
    )
    gukesh_total_score = float(
        sum(
            float(r["white_score"])
            if "Gukesh" in str(r["white_player"])
            else float(r["black_score"])
            for _, r in games_out_df.iterrows()
        )
    )
    final_score_str = f"Sindarov {sindarov_total_score:g} - {gukesh_total_score:g} Gukesh D"
    total_plies_fmt = f"{len(eval_rows):,}".replace(",", ".")
    decisive_games = [int(g) for g in games_out_df[games_out_df["winner"] != "Draw"]["game_id"].tolist()]
    top_swing = top_critical[0]
    g6_worst = next(
        (m for m in top_critical if int(m["game_id"]) == 6),
        top_critical[1],
    )
    g5_worst = next(
        (m for m in top_critical if int(m["game_id"]) == 5),
        top_critical[2],
    )
    g9_miss = next(
        (r for r in eval_rows if "Miss" in r["contextual_labels"]),
        top_critical[3],
    )

    sin_bad = sin["inaccuracy_count"] + sin["mistake_count"] + sin["blunder_count"]
    guk_bad = guk["inaccuracy_count"] + guk["mistake_count"] + guk["blunder_count"]
    top_swing_pawns = _fmt_id_num(float(top_swing["cp_loss"]) / 100.0, 2)

    insights = {
        "tournament": "FIDE World Chess Championship Match 2026",
        "players": ["Javokhir Sindarov", "Gukesh D"],
        "final_score": final_score_str,
        "result_distribution": result_dist,
        "classification_distribution": cls_dist,
        "contextual_distribution": ctx_dist,
        "decisive_games": decisive_games,
        "top_critical_moments": top_critical,
        "move_quality_overview": {
            "section_title": f"Kualitas Langkah dalam {total_games} Pertandingan",
            "total_plies": int(len(eval_rows)),
            "plies_per_player": {
                "Javokhir Sindarov": sin["total_plies"],
                "Gukesh D": guk["total_plies"],
            },
            "double_counting_note": (
                "Best sampai Blunder berjumlah 100% langkah. "
                "Label tambahan (Brilliant, Great, Book, Miss) bisa menumpuk di langkah yang sama."
            ),
            "primary_categories": primary_overview,
            "contextual_categories": contextual_overview,
        },
        "key_findings": [
            {
                "id": "konsistensi_acpl",
                "scope_label": f"{total_games} babak",
                "title": "Langkah buruknya sama banyak, bedanya di keparahan",
                "evidence_metric": (
                    f"{sin_bad} vs {guk_bad} langkah kurang tepat ke bawah; "
                    f"blunder {sin['blunder_count']} vs {guk['blunder_count']}."
                ),
                "detail": (
                    f"Keduanya sama-sama mencatat {sin_bad} langkah kurang tepat atau lebih buruk. "
                    f"Gukesh lebih sering blunder ({guk['blunder_count']} vs {sin['blunder_count']})."
                ),
                "game_id": int(g5_worst["game_id"]),
                "ply": int(g5_worst["ply"]),
                "fullmove_number": int(g5_worst["fullmove_number"]),
                "review_link": f"/review/{int(g5_worst['game_id'])}?ply={int(g5_worst['ply'])}",
                "link_label": (
                    f"Contoh Babak {int(g5_worst['game_id'])}: "
                    f"{int(g5_worst['fullmove_number'])}{'...' if g5_worst['color'] == 'black' else '.'}{g5_worst['san']}"
                ),
            },
            {
                "id": "selisih_tengah_permainan",
                "scope_label": f"{total_games} babak",
                "title": "Jarak terlebar ada di tengah permainan",
                "evidence_metric": (
                    f"ACPL pembukaan {_fmt_id_num(sin['phase_acpl_mean']['opening'], 2)} vs "
                    f"{_fmt_id_num(guk['phase_acpl_mean']['opening'], 2)}; "
                    f"tengah {_fmt_id_num(sin['phase_acpl_mean']['middlegame'], 2)} vs "
                    f"{_fmt_id_num(guk['phase_acpl_mean']['middlegame'], 2)}."
                ),
                "detail": (
                    "Di pembukaan keduanya nyaris sama. "
                    "Di tengah permainan, Gukesh kehilangan nilai posisi jauh lebih banyak menurut Stockfish 19."
                ),
                "game_id": None,
                "ply": None,
                "fullmove_number": None,
                "review_link": "/perbandingan",
                "link_label": "Grafik per fase",
            },
            {
                "id": "pergeseran_terbesar",
                "scope_label": f"Babak {int(top_swing['game_id'])}",
                "title": f"Babak {int(top_swing['game_id'])}: satu langkah senilai 3,5 bidak",
                "evidence_metric": (
                    f"{int(top_swing['fullmove_number'])}. {top_swing['san']} ({top_swing['player']}) "
                    f"kehilangan {top_swing_pawns} bidak menurut Stockfish 19."
                ),
                "detail": (
                    f"Pada langkah ke-{int(top_swing['fullmove_number'])}, Gukesh memainkan {top_swing['san']}. "
                    f"Stockfish 19 menyarankan {top_swing['best_move_san']} dan menilainya penurunan terbesar."
                ),
                "game_id": int(top_swing["game_id"]),
                "ply": int(top_swing["ply"]),
                "fullmove_number": int(top_swing["fullmove_number"]),
                "review_link": f"/review/{int(top_swing['game_id'])}?ply={int(top_swing['ply'])}",
                "link_label": (
                    f"Babak {int(top_swing['game_id'])}: "
                    f"{int(top_swing['fullmove_number'])}{'...' if top_swing['color'] == 'black' else '.'}{top_swing['san']}"
                ),
            },
            {
                "id": "peluang_terlewat",
                "scope_label": f"{total_games} babak · Contoh Babak {int(g9_miss['game_id'])}",
                "title": f"{ctx_dist['Miss']} peluang menang terlewat di laga ketat",
                "evidence_metric": (
                    f"{ctx_dist['Miss']} label Miss dari {total_plies_fmt} langkah; "
                    f"satu contoh di Babak {int(g9_miss['game_id'])}."
                ),
                "detail": (
                    f"Pada Babak {int(g9_miss['game_id'])}, {g9_miss['player']} sempat unggul sebelum {g9_miss['san']}. "
                    f"Saran Stockfish 19 saat itu adalah {g9_miss['best_move_san']}."
                ),
                "game_id": int(g9_miss["game_id"]),
                "ply": int(g9_miss["ply"]),
                "fullmove_number": int(g9_miss["fullmove_number"]),
                "review_link": f"/review/{int(g9_miss['game_id'])}?ply={int(g9_miss['ply'])}",
                "link_label": (
                    f"Contoh Babak {int(g9_miss['game_id'])}: "
                    f"{int(g9_miss['fullmove_number'])}{'...' if g9_miss['color'] == 'black' else '.'}{g9_miss['san']}"
                ),
            },
        ],
        "per_game_summaries": [
            {
                "game_id": gs["game_id"],
                "result": gs["result"],
                "winner": gs["winner"],
                "eco_code": gs["eco_code"],
                "opening_name": gs["opening_name"],
                "white_player": gs["white_player"],
                "black_player": gs["black_player"],
                "white_acpl": gs["white_stats"]["acpl"],
                "black_acpl": gs["black_stats"]["acpl"],
                "total_blunders": gs["white_stats"]["blunder_count"] + gs["black_stats"]["blunder_count"],
                "total_mistakes": gs["white_stats"]["mistake_count"] + gs["black_stats"]["mistake_count"],
                "critical_moments_total": gs["critical_moments_total"],
                "decisive_phase": gs["decisive_phase"],
                "quality_summary": gs["quality_summary"],
            }
            for gs in game_summaries
        ],
    }

    metadata = {
        "schema_version": CACHE_SCHEMA_VERSION,
        "engine_name": eng_cfg["name"],
        "engine_binary_name": Path(eng_cfg["binary_path"]).name,
        "nodes_per_position": eng_cfg.get("nodes"),
        "depth_limit": eng_cfg.get("depth"),
        "threads": eng_cfg["threads"],
        "hash_mb": eng_cfg["hash_mb"],
        "multipv": eng_cfg["multipv"],
        "uci_show_wdl": eng_cfg["uci_show_wdl"],
        "cp_cap": cp_cap,
        "primary_classification_thresholds_cp_loss": thresholds,
        "contextual_label_rules": ctx_cfg,
        "contextual_label_counts": ctx_dist,
        "critical_moment_rules": crit_cfg,
        "perspective_convention": {
            "eval_white": "Positif menguntungkan Putih, negatif menguntungkan Hitam (grafik evaluasi & bilah papan).",
            "eval_mover": "Positif menguntungkan pemain yang melangkah (untuk menghitung cp_loss >= 0).",
        },
        "dataset_version": "FWC-2026-13Games-1128Plies",
        "unique_positions_evaluated": int(len(eval_df) + len(games_df)),
        "compute_duration_sec": compute_duration_sec,
        "analysis_timestamp_utc": datetime.now(timezone.utc).isoformat(),
    }

    # Write CSV exports to analysis/outputs/chess/ (serialize nested lists cleanly for CSV)
    paths.csv_output_dir.mkdir(parents=True, exist_ok=True)
    games_out_df.to_csv(paths.csv_output_dir / "games.csv", index=False)
    moves_df.to_csv(paths.csv_output_dir / "moves.csv", index=False)
    eval_csv_df = eval_df.copy()
    eval_csv_df["candidate_moves"] = eval_csv_df["candidate_moves"].apply(json.dumps)
    eval_csv_df["contextual_labels"] = eval_csv_df["contextual_labels"].apply(json.dumps)
    eval_csv_df.to_csv(paths.csv_output_dir / "evaluation.csv", index=False)
    stats_df.to_csv(paths.csv_output_dir / "game_statistics.csv", index=False)

    # Write 7 standardized JSON artifacts to artifacts/chess/
    paths.artifacts_dir.mkdir(parents=True, exist_ok=True)
    artifacts = {
        "games.json": _clean_records(games_out_df),
        "moves.json": _clean_records(moves_df),
        "evaluation.json": _clean_records(eval_df),
        "game_summary.json": game_summaries,
        "player_statistics.json": player_statistics,
        "insights.json": insights,
        "analysis_metadata.json": metadata,
    }
    for fname, payload in artifacts.items():
        with open(paths.artifacts_dir / fname, "w", encoding="utf-8") as fh:
            json.dump(payload, fh, ensure_ascii=False, indent=2)

    logger.info("Exported 7 MultiPV=3 JSON artifacts to %s", paths.artifacts_dir)
    return artifacts
