"""PGN ingestion, validation, and opening classification for CHESSPULSE."""

from __future__ import annotations

import glob
import hashlib
import math
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import chess
import chess.pgn
import pandas as pd

CANONICAL_PLAYER_NAMES = {
    "Sindarov, Javokhir": "Javokhir Sindarov",
    "Javokhir Sindarov": "Javokhir Sindarov",
    "Gukesh D": "Gukesh D",
    "Gukesh, Dommaraju": "Gukesh D",
}

PIECE_VALUES = {
    chess.PAWN: 1,
    chess.KNIGHT: 3,
    chess.BISHOP: 3,
    chess.ROOK: 5,
    chess.QUEEN: 9,
}


@dataclass(frozen=True)
class EcoEntry:
    eco: str
    name: str
    pgn_line: str
    ply_count: int


def parse_hms_to_seconds(hms: Optional[str]) -> Optional[int]:
    if not hms:
        return None
    match = re.match(r"^\s*(\d+):(\d{2}):(\d{2})\s*$", hms)
    if not match:
        return None
    hours, minutes, seconds = map(int, match.groups())
    return hours * 3600 + minutes * 60 + seconds


def parse_reference_time(raw: Optional[str]) -> Tuple[Optional[str], Optional[str]]:
    if not raw:
        return None, None
    if "/" in raw:
        side, ts = raw.split("/", 1)
        return side.strip(), ts.strip()
    return None, raw.strip()


def extract_clock_and_emt(comment: str) -> Tuple[Optional[int], Optional[int]]:
    """Extract [%clk] and [%emt] seconds after normalizing wrapped newlines."""
    normalized = re.sub(r"\s+", " ", comment or "")
    clk_match = re.search(r"\[%clk\s+(\d+:\d{2}:\d{2})\]", normalized)
    emt_match = re.search(r"\[%emt\s+(\d+:\d{2}:\d{2})\]", normalized)
    clk_sec = parse_hms_to_seconds(clk_match.group(1)) if clk_match else None
    emt_sec = parse_hms_to_seconds(emt_match.group(1)) if emt_match else None
    return clk_sec, emt_sec


def non_king_material(board: chess.Board) -> Tuple[int, bool]:
    total = 0
    has_queen = False
    for piece_type, value in PIECE_VALUES.items():
        count = len(board.pieces(piece_type, chess.WHITE)) + len(
            board.pieces(piece_type, chess.BLACK)
        )
        total += count * value
        if piece_type == chess.QUEEN and count > 0:
            has_queen = True
    return total, has_queen


def classify_game_phase(
    board_after: chess.Board, ply: int, opening_ply_end: Optional[int]
) -> str:
    total_mat, has_queen = non_king_material(board_after)
    if total_mat <= 24 or (not has_queen and total_mat <= 30):
        return "endgame"
    book_cutoff = opening_ply_end if opening_ply_end is not None else 16
    if ply <= max(book_cutoff, 12) and total_mat >= 66:
        return "opening"
    return "middlegame"


def load_eco_epd_index(eco_dir: Path) -> Dict[str, EcoEntry]:
    index: Dict[str, EcoEntry] = {}
    if not eco_dir.exists():
        return index
    for tsv_path in sorted(eco_dir.glob("*.tsv")):
        df = pd.read_csv(tsv_path, sep="\t")
        has_epd = "epd" in df.columns
        for _, row in df.iterrows():
            eco = str(row.get("eco", "")).strip()
            name = str(row.get("name", "")).strip()
            pgn_line = str(row.get("pgn", "")).strip()
            if not eco or not pgn_line:
                continue
            tokens = [t for t in pgn_line.split() if not re.match(r"^\d+\.+$", t)]
            if has_epd:
                epd = str(row.get("epd", "")).strip()
            else:
                board = chess.Board()
                for san in tokens:
                    board.push_san(san)
                epd = board.epd()
            if epd:
                index[epd] = EcoEntry(
                    eco=eco, name=name, pgn_line=pgn_line, ply_count=len(tokens)
                )
    return index


def detect_opening(
    fens_after: List[str], eco_index: Dict[str, EcoEntry]
) -> Tuple[Optional[str], Optional[str], Optional[int]]:
    if not eco_index:
        return None, None, None
    best_match: Optional[Tuple[int, EcoEntry]] = None
    for idx, fen in enumerate(fens_after, start=1):
        epd = " ".join(fen.split()[:4])
        if epd in eco_index:
            best_match = (idx, eco_index[epd])
    if best_match is None:
        return None, None, None
    ply_idx, entry = best_match
    return entry.eco, entry.name, ply_idx


def infer_winner(result: str, white_player: str, black_player: str) -> Tuple[str, float, float]:
    if result == "1-0":
        label = "Sindarov" if "Sindarov" in white_player else "Gukesh"
        return label, 1.0, 0.0
    if result == "0-1":
        label = "Sindarov" if "Sindarov" in black_player else "Gukesh"
        return label, 0.0, 1.0
    if result == "1/2-1/2":
        return "Draw", 0.5, 0.5
    raise ValueError(f"Unexpected PGN result: {result}")


def determine_termination(board: chess.Board, result: str) -> str:
    outcome = board.outcome(claim_draw=True)
    if outcome is not None:
        return outcome.termination.name.lower()
    if result in ("1-0", "0-1"):
        return "resignation_or_forfeit"
    return "agreement_or_other"


def _extract_game_id(path: Path) -> int:
    m = re.search(r"(?:game_|G)(\d+)", path.name)
    if not m:
        raise ValueError(f"Cannot extract game_id from {path.name}")
    return int(m.group(1))


def audit_and_load_pgns(
    pgn_dir: Path, eco_dir: Optional[Path] = None
) -> Tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    """Audit and parse all PGN files into (audit_df, games_df, moves_df)."""
    pgn_files = sorted(glob.glob(str(pgn_dir / "*.pgn")), key=lambda p: _extract_game_id(Path(p)))
    if not pgn_files:
        raise FileNotFoundError(f"No PGN files found in {pgn_dir}")

    eco_index = load_eco_epd_index(eco_dir) if eco_dir else {}
    audit_rows: List[Dict[str, Any]] = []
    games_rows: List[Dict[str, Any]] = []
    moves_rows: List[Dict[str, Any]] = []

    for pgn_path_str in pgn_files:
        pgn_path = Path(pgn_path_str)
        raw_bytes = pgn_path.read_bytes()
        sha256 = hashlib.sha256(raw_bytes).hexdigest()
        game_id = _extract_game_id(pgn_path)

        with open(pgn_path, encoding="utf-8-sig") as fh:
            game = chess.pgn.read_game(fh)
            extra = chess.pgn.read_game(fh)

        if game is None:
            raise ValueError(f"Empty or unreadable PGN file: {pgn_path}")
        if extra is not None:
            raise ValueError(f"Multiple games in {pgn_path}")

        headers = game.headers
        white_raw = headers.get("White", "").strip()
        black_raw = headers.get("Black", "").strip()
        white_player = CANONICAL_PLAYER_NAMES.get(white_raw, white_raw)
        black_player = CANONICAL_PLAYER_NAMES.get(black_raw, black_raw)
        result = headers.get("Result", "").strip()
        winner, white_score, black_score = infer_winner(result, white_player, black_player)

        board = game.board()
        node = game
        ply = 0
        fens_after: List[str] = []
        temp_moves: List[Dict[str, Any]] = []
        prev_clk: Dict[bool, Optional[int]] = {chess.WHITE: None, chess.BLACK: None}
        clk_count = 0
        emt_count = 0
        anomaly_count = 0

        while node.variations:
            next_node = node.variation(0)
            ply += 1
            color_bool = board.turn
            color = "white" if color_bool == chess.WHITE else "black"
            player = white_player if color_bool == chess.WHITE else black_player
            fullmove = board.fullmove_number
            fen_before = board.fen()
            san = board.san(next_node.move)
            uci = next_node.move.uci()

            board.push(next_node.move)
            fen_after = board.fen()
            fens_after.append(fen_after)

            clk_sec, emt_sec = extract_clock_and_emt(next_node.comment)
            if clk_sec is not None:
                clk_count += 1
            if emt_sec is not None:
                emt_count += 1

            clock_anomaly = False
            if (
                clk_sec is not None
                and prev_clk[color_bool] is not None
                and fullmove < 40
                and clk_sec > prev_clk[color_bool]
            ):
                clock_anomaly = True
                anomaly_count += 1
            if clk_sec is not None:
                prev_clk[color_bool] = clk_sec

            temp_moves.append(
                {
                    "move_id": f"G{game_id:02d}_P{ply:03d}",
                    "game_id": game_id,
                    "ply": ply,
                    "fullmove_number": fullmove,
                    "color": color,
                    "player": player,
                    "san": san,
                    "uci": uci,
                    "fen_before": fen_before,
                    "fen_after": fen_after,
                    "clock_remaining_sec": clk_sec,
                    "emt_sec": emt_sec,
                    "clock_anomaly": clock_anomaly,
                    "board_after_obj": board.copy(stack=False),
                }
            )
            node = next_node

        eco_code, opening_name, opening_ply_end = detect_opening(fens_after, eco_index)
        for mv in temp_moves:
            board_obj = mv.pop("board_after_obj")
            mv["game_phase"] = classify_game_phase(board_obj, mv["ply"], opening_ply_end)
            moves_rows.append(mv)

        ref_side, ref_iso = parse_reference_time(headers.get("ReferenceTime"))
        raw_date = headers.get("Date", "").replace(".", "-")
        termination = determine_termination(board, result)

        audit_rows.append(
            {
                "game_id": game_id,
                "filename": pgn_path.name,
                "size_bytes": len(raw_bytes),
                "sha256_prefix": sha256[:12],
                "parse_errors": len(game.errors),
                "total_plies": ply,
                "total_moves": math.ceil(ply / 2),
                "clk_tags_found": clk_count,
                "clk_coverage_pct": round(100.0 * clk_count / max(1, ply), 1),
                "emt_tags_found": emt_count,
                "emt_coverage_pct": round(100.0 * emt_count / max(1, ply), 1),
                "clock_anomalies": anomaly_count,
                "has_reference_time": ref_iso is not None,
                "termination_observed": termination,
            }
        )

        games_rows.append(
            {
                "game_id": game_id,
                "source_filename": pgn_path.name,
                "event": headers.get("Event", "").strip(),
                "site": headers.get("Site", "").strip(),
                "game_date": raw_date,
                "round_label": headers.get("Round", "").strip(),
                "white_player": white_player,
                "black_player": black_player,
                "white_fide_id": headers.get("WhiteFideId", "").strip(),
                "black_fide_id": headers.get("BlackFideId", "").strip(),
                "white_elo": int(headers["WhiteElo"]) if headers.get("WhiteElo") else None,
                "black_elo": int(headers["BlackElo"]) if headers.get("BlackElo") else None,
                "result": result,
                "winner": winner,
                "white_score": white_score,
                "black_score": black_score,
                "time_control": headers.get("TimeControl", "").strip(),
                "total_plies": ply,
                "total_moves": math.ceil(ply / 2),
                "termination_observed": termination,
                "white_clock_final_sec": parse_hms_to_seconds(headers.get("WhiteClock")),
                "black_clock_final_sec": parse_hms_to_seconds(headers.get("BlackClock")),
                "reference_side": ref_side,
                "reference_time_iso": ref_iso,
                "eco_code": eco_code,
                "opening_name": opening_name,
                "opening_ply_end": opening_ply_end,
            }
        )

    audit_df = pd.DataFrame(audit_rows).sort_values("game_id").reset_index(drop=True)
    games_df = pd.DataFrame(games_rows).sort_values("game_id").reset_index(drop=True)
    moves_df = pd.DataFrame(moves_rows).sort_values(["game_id", "ply"]).reset_index(drop=True)
    return audit_df, games_df, moves_df
