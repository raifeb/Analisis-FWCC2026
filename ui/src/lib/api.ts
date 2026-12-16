import type {
	AnalysisMetadata,
	GameDetailResponse,
	GameSummary,
	HealthResponse,
	MoveWithEval,
	OverviewResponse,
	PlayerComparisonEntry,
	QualityMovesResponse,
	QualitySummaryResponse
} from './types';

const API_BASE =
	(typeof import.meta !== 'undefined' && import.meta.env?.VITE_API_BASE_URL) ||
	'http://127.0.0.1:8000';

async function fetchJson<T>(path: string): Promise<T> {
	const res = await fetch(`${API_BASE}${path}`, {
		headers: { Accept: 'application/json' }
	});
	if (!res.ok) {
		const text = await res.text().catch(() => res.statusText);
		throw new Error(`API ${res.status}: ${text}`);
	}
	return (await res.json()) as T;
}

export const api = {
	health: () => fetchJson<HealthResponse>('/api/health'),
	overview: () => fetchJson<OverviewResponse>('/api/insights/overview'),
	metadata: () => fetchJson<AnalysisMetadata>('/api/metadata'),
	games: () => fetchJson<GameSummary[]>('/api/games'),
	gameDetail: (gameId: number) => fetchJson<GameDetailResponse>(`/api/games/${gameId}`),
	gameMoves: (gameId: number) => fetchJson<MoveWithEval[]>(`/api/games/${gameId}/moves`),
	playersComparison: () =>
		fetchJson<{ players: Record<string, PlayerComparisonEntry> }>('/api/players/comparison'),
	qualitySummary: () => fetchJson<QualitySummaryResponse>('/api/quality/summary'),
	qualityMoves: (
		category: string,
		opts?: { player?: string; gameId?: number; offset?: number; limit?: number }
	) => {
		const params = new URLSearchParams({ category });
		if (opts?.player) params.set('player', opts.player);
		if (opts?.gameId !== undefined) params.set('game_id', String(opts.gameId));
		if (opts?.offset !== undefined) params.set('offset', String(opts.offset));
		if (opts?.limit !== undefined) params.set('limit', String(opts.limit));
		return fetchJson<QualityMovesResponse>(`/api/quality/moves?${params.toString()}`);
	}
};
