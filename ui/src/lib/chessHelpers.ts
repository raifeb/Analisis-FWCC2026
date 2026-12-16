import { Chess } from 'chess.js';
import type { MoveWithEval } from './types';

export interface PlayerWorkspaceMeta {
	fullName: string;
	initials: string;
	country: string;
	countryCode: 'UZB' | 'IND' | 'UNK';
	title: string;
}

export function getPlayerWorkspaceMeta(playerName: string): PlayerWorkspaceMeta {
	if (playerName.includes('Sindarov')) {
		return {
			fullName: 'Javokhir Sindarov',
			initials: 'JS',
			country: 'Uzbekistan',
			countryCode: 'UZB',
			title: 'GM'
		};
	}
	if (playerName.includes('Gukesh')) {
		return {
			fullName: 'Dommaraju Gukesh',
			initials: 'GD',
			country: 'India',
			countryCode: 'IND',
			title: 'GM'
		};
	}
	return {
		fullName: playerName,
		initials: playerName.slice(0, 2).toUpperCase(),
		country: 'Informasi belum tersedia',
		countryCode: 'UNK',
		title: ''
	};
}

export function getPlayerCountry(playerName: string): string {
	return getPlayerWorkspaceMeta(playerName).country;
}

export function formatTimeControlLabel(tc: string | null | undefined): string {
	if (!tc) return 'Klasik';
	if (tc.includes("120'/40m") && tc.includes("30'/end")) {
		return 'Klasik: 120m/40 langkah + 30m + 30d/langkah mulai langkah 41';
	}
	return tc;
}

export function getLatestPlayerClocks(
	moves: MoveWithEval[],
	plyIndex: number
): {
	whiteClockSec: number | null;
	blackClockSec: number | null;
	whiteAnomaly: boolean;
	blackAnomaly: boolean;
	whiteJumpSec: number | null;
	blackJumpSec: number | null;
} {
	let lastWhiteMove: MoveWithEval | null = null;
	let prevWhiteClock: number | null = null;
	let lastBlackMove: MoveWithEval | null = null;
	let prevBlackClock: number | null = null;

	const limit = Math.min(plyIndex, moves.length);
	for (let i = 0; i < limit; i++) {
		const m = moves[i];
		if (m.color === 'white') {
			if (lastWhiteMove && lastWhiteMove.clock_remaining_sec !== null) {
				prevWhiteClock = lastWhiteMove.clock_remaining_sec;
			}
			lastWhiteMove = m;
		} else {
			if (lastBlackMove && lastBlackMove.clock_remaining_sec !== null) {
				prevBlackClock = lastBlackMove.clock_remaining_sec;
			}
			lastBlackMove = m;
		}
	}

	const whiteClockSec = lastWhiteMove?.clock_remaining_sec ?? null;
	const blackClockSec = lastBlackMove?.clock_remaining_sec ?? null;
	const whiteAnomaly = Boolean(lastWhiteMove?.clock_anomaly);
	const blackAnomaly = Boolean(lastBlackMove?.clock_anomaly);

	const whiteJumpSec =
		whiteAnomaly && whiteClockSec !== null && prevWhiteClock !== null
			? whiteClockSec - prevWhiteClock
			: null;
	const blackJumpSec =
		blackAnomaly && blackClockSec !== null && prevBlackClock !== null
			? blackClockSec - prevBlackClock
			: null;

	return {
		whiteClockSec,
		blackClockSec,
		whiteAnomaly,
		blackAnomaly,
		whiteJumpSec,
		blackJumpSec
	};
}

export function formatWorkspaceClock(seconds: number | null | undefined): string {
	if (seconds === null || seconds === undefined) return 'tidak tercatat';
	const h = Math.floor(seconds / 3600);
	const m = Math.floor((seconds % 3600) / 60);
	const s = seconds % 60;
	return [h, m, s].map((v) => String(v).padStart(2, '0')).join(':');
}

export interface ClockDataWarning {
	recordedCount: number;
	totalPlies: number;
	missingCount: number;
	anomalies: Array<{
		ply: number;
		fullmoveNumber: number;
		color: 'white' | 'black';
		jumpSec: number | null;
	}>;
	title: string;
	message: string;
}

export function analyzeClockDataWarnings(moves: MoveWithEval[]): ClockDataWarning | null {
	if (!moves || moves.length === 0) return null;

	let recordedCount = 0;
	const prevClock: Record<'white' | 'black', number | null> = { white: null, black: null };
	const anomalies: ClockDataWarning['anomalies'] = [];

	for (const m of moves) {
		const c = m.clock_remaining_sec;
		if (c !== null && c !== undefined) {
			recordedCount += 1;
		}
		if (m.clock_anomaly) {
			const prev = prevClock[m.color];
			const jumpSec = c !== null && prev !== null ? c - prev : null;
			anomalies.push({
				ply: m.ply,
				fullmoveNumber: m.fullmove_number,
				color: m.color,
				jumpSec
			});
		}
		if (c !== null && c !== undefined) {
			prevClock[m.color] = c;
		}
	}

	const totalPlies = moves.length;
	const missingCount = totalPlies - recordedCount;
	if (missingCount === 0 && anomalies.length === 0) {
		return null;
	}

	const parts: string[] = [];
	if (missingCount > 0) {
		parts.push(`Jam tercatat ${recordedCount} dari ${totalPlies} langkah.`);
	}
	for (const a of anomalies) {
		const side = a.color === 'white' ? 'Putih' : 'Hitam';
		const jumpText = a.jumpSec !== null && a.jumpSec > 0 ? `+${a.jumpSec} dtk` : 'lonjakan waktu';
		parts.push(`Ada lonjakan ${jumpText} di langkah ${a.fullmoveNumber} ${side}.`);
	}
	parts.push('Kemungkinan galat pencatatan di PGN sumber.');

	return {
		recordedCount,
		totalPlies,
		missingCount,
		anomalies,
		title: 'Peringatan data',
		message: parts.join(' ')
	};
}

export function formatApiLoadError(err: unknown): string {
	if (err instanceof Error && err.message) {
		if (err.message.includes('Failed to fetch') || err.message.includes('NetworkError')) {
			return 'Gagal terhubung ke server data analisis. Pastikan layanan API aktif lalu coba lagi.';
		}
		return `Gagal memuat data pertandingan (${err.message}).`;
	}
	return 'Gagal memuat data pertandingan dari sumber data.';
}

export function applyUciMove(
	fenBefore: string,
	uci: string | null | undefined
): { fenAfter: string; san: string } | null {
	if (!fenBefore || !uci || uci.length < 4) return null;
	try {
		const chess = new Chess(fenBefore);
		const from = uci.slice(0, 2);
		const to = uci.slice(2, 4);
		const promotion = uci.length > 4 ? uci[4] : undefined;
		const move = chess.move({ from, to, promotion });
		if (!move) return null;
		return { fenAfter: chess.fen(), san: move.san };
	} catch {
		return null;
	}
}
