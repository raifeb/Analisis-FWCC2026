import type { GameSummary, MoveWithEval } from './types';

export interface CumulativeScoreSeries {
	labels: string[];
	sindarov: number[];
	gukesh: number[];
	sindarovFinal: number;
	gukeshFinal: number;
}

export type NormalizedWinner = 'sindarov' | 'gukesh' | 'draw';

export function normalizeWinner(g: Pick<GameSummary, 'winner' | 'result' | 'white_player' | 'black_player' | 'white_score' | 'black_score'>): NormalizedWinner {
	if (typeof g.white_score === 'number' && typeof g.black_score === 'number') {
		if (g.white_score > g.black_score) {
			return g.white_player.toLowerCase().includes('sindarov') ? 'sindarov' : 'gukesh';
		}
		if (g.black_score > g.white_score) {
			return g.black_player.toLowerCase().includes('sindarov') ? 'sindarov' : 'gukesh';
		}
		return 'draw';
	}
	if (g.result === '1-0') {
		return g.white_player.toLowerCase().includes('sindarov') ? 'sindarov' : 'gukesh';
	}
	if (g.result === '0-1') {
		return g.black_player.toLowerCase().includes('sindarov') ? 'sindarov' : 'gukesh';
	}
	const w = (g.winner ?? '').toLowerCase();
	if (w.includes('sindarov')) return 'sindarov';
	if (w.includes('gukesh')) return 'gukesh';
	return 'draw';
}

export function getPlayerGameScore(g: GameSummary, playerKey: 'sindarov' | 'gukesh'): number {
	const isWhite = g.white_player.toLowerCase().includes(playerKey);
	if (typeof g.white_score === 'number' && typeof g.black_score === 'number') {
		return isWhite ? g.white_score : g.black_score;
	}
	const winner = normalizeWinner(g);
	if (winner === 'draw') return 0.5;
	return winner === playerKey ? 1 : 0;
}

export function computeCumulativeScores(games: GameSummary[]): CumulativeScoreSeries {
	let sScore = 0;
	let gScore = 0;
	const labels: string[] = [];
	const sScores: number[] = [];
	const gScores: number[] = [];

	const ordered = [...games].sort((a, b) => Number(a.game_id) - Number(b.game_id));
	for (const g of ordered) {
		labels.push(`B${g.game_id}`);
		sScore += getPlayerGameScore(g, 'sindarov');
		gScore += getPlayerGameScore(g, 'gukesh');
		sScores.push(sScore);
		gScores.push(gScore);
	}

	return {
		labels,
		sindarov: sScores,
		gukesh: gScores,
		sindarovFinal: sScore,
		gukeshFinal: gScore
	};
}

export function matchesResultFilter(g: GameSummary, resultFilter: string): boolean {
	const winner = normalizeWinner(g);
	if (resultFilter === 'decisive') return winner !== 'draw';
	if (resultFilter === 'draw') return winner === 'draw';
	if (resultFilter === 'sindarov') return winner === 'sindarov';
	if (resultFilter === 'gukesh') return winner === 'gukesh';
	return true;
}

export interface ResultCounts {
	total: number;
	decisive: number;
	draws: number;
	sindarovWins: number;
	gukeshWins: number;
}

export function computeResultCounts(games: GameSummary[]): ResultCounts {
	let sindarovWins = 0;
	let gukeshWins = 0;
	let draws = 0;
	for (const g of games) {
		const w = normalizeWinner(g);
		if (w === 'sindarov') sindarovWins += 1;
		else if (w === 'gukesh') gukeshWins += 1;
		else draws += 1;
	}
	return {
		total: games.length,
		decisive: sindarovWins + gukeshWins,
		draws,
		sindarovWins,
		gukeshWins
	};
}

export function getDecisiveReviewHref(
	decisiveGames: number[],
	criticalMoments: Array<{ game_id: number; ply: number }>
): string {
	const lastDecisive = decisiveGames.length > 0 ? decisiveGames[decisiveGames.length - 1] : null;
	if (lastDecisive !== null) {
		const match = criticalMoments.find((m) => Number(m.game_id) === Number(lastDecisive));
		if (match) {
			return `/review/${match.game_id}?ply=${match.ply}`;
		}
		return `/review/${lastDecisive}`;
	}
	if (criticalMoments.length > 0) {
		return `/review/${criticalMoments[0].game_id}?ply=${criticalMoments[0].ply}`;
	}
	return '/pertandingan';
}

export interface GroupedImportantMove {
	move: MoveWithEval;
	plies: number[];
	fullmoveLabels: string[];
	count: number;
}

export function groupImportantMoves(
	items: MoveWithEval[],
	selectedCategory: string | null
): GroupedImportantMove[] {
	const groups: GroupedImportantMove[] = [];
	const seenByKey = new Map<string, GroupedImportantMove>();

	for (const hm of items) {
		const badgeKey =
			selectedCategory ||
			hm.contextual_labels.find((l) => ['Brilliant', 'Great Move', 'Miss'].includes(l)) ||
			hm.primary_classification ||
			'Good';
		const key = `${hm.color}|${hm.san}|${badgeKey}`;
		const existing = seenByKey.get(key);
		const numLbl = String(hm.fullmove_number);
		if (existing) {
			existing.plies.push(hm.ply);
			existing.fullmoveLabels.push(numLbl);
			existing.count += 1;
		} else {
			const entry: GroupedImportantMove = {
				move: hm,
				plies: [hm.ply],
				fullmoveLabels: [numLbl],
				count: 1
			};
			seenByKey.set(key, entry);
			groups.push(entry);
		}
	}

	return groups;
}

export function shortPlayerName(name: string): string {
	if (name.includes('Sindarov')) return 'Sindarov';
	if (name.includes('Gukesh')) return 'Gukesh';
	return name;
}

export function formatReviewOutcome(
	g: Pick<GameSummary, 'winner' | 'result' | 'white_player' | 'black_player' | 'white_score' | 'black_score'>
): string {
	const w = normalizeWinner(g);
	if (w === 'draw' || g.result === '1/2-1/2') return 'Remis';
	return `${g.result} (${w === 'sindarov' ? 'Sindarov' : 'Gukesh'})`;
}

export function formatReviewHeaderTitle(
	g: Pick<
		GameSummary,
		'game_id' | 'winner' | 'result' | 'white_player' | 'black_player' | 'white_score' | 'black_score'
	>
): string {
	return `${shortPlayerName(g.white_player)} vs ${shortPlayerName(g.black_player)} · Babak ${g.game_id} · ${formatReviewOutcome(g)}`;
}

export function formatShortOpening(
	openingName: string | null | undefined,
	ecoCode: string | null | undefined
): string {
	const clean = (openingName || '').split(',')[0].trim();
	if (!clean && !ecoCode) return '-';
	if (!clean) return String(ecoCode);
	return ecoCode ? `${clean} (${ecoCode})` : clean;
}

export type NotationFilterMode = 'all' | 'highlights';

const HIDDEN_IN_HIGHLIGHTS = new Set(['Best', 'Excellent', 'Good', 'Book']);

export function getSquareOverlayCoords(
	square: string | null | undefined,
	orientation: 'white' | 'black'
): { col: number; row: number } | null {
	if (!square || square.length < 2) return null;
	const fileIdx = 'abcdefgh'.indexOf(square[0].toLowerCase());
	const rankNum = Number(square[1]);
	if (fileIdx < 0 || Number.isNaN(rankNum) || rankNum < 1 || rankNum > 8) return null;
	const rankIdx = rankNum - 1;
	return orientation === 'white'
		? { col: fileIdx, row: 7 - rankIdx }
		: { col: 7 - fileIdx, row: rankIdx };
}

export function resolveMoveBadgeCategory(
	primaryClassification: string | null | undefined,
	contextualLabels: string[] | null | undefined
): string | null {
	const ctx = contextualLabels || [];
	for (const priority of ['Brilliant', 'Great Move', 'Miss', 'Book']) {
		if (ctx.includes(priority)) return priority;
	}
	return primaryClassification || null;
}

export function shouldShowBoardBadge(
	badgeCategory: string | null | undefined,
	filterMode: NotationFilterMode
): boolean {
	if (!badgeCategory) return false;
	if (filterMode === 'all') return true;
	return !HIDDEN_IN_HIGHLIGHTS.has(badgeCategory);
}

export function computeAgeAtDate(birthDateIso: string, targetDateIso: string): number {
	const [by, bm, bd] = birthDateIso.split('-').map(Number);
	const [ty, tm, td] = targetDateIso.split('-').map(Number);
	let age = ty - by;
	if (tm < bm || (tm === bm && td < bd)) {
		age -= 1;
	}
	return age;
}
