import { existsSync, readFileSync } from 'node:fs';
import { resolve } from 'node:path';
import type { MediaAsset } from '$lib/components/PhotoSlot.svelte';
import type {
	AnalysisMetadata,
	GameSummary,
	OverviewResponse,
	PlayerComparisonEntry,
	QualityCategorySummary,
	QualitySummaryResponse
} from '$lib/types';

function resolveArtifactsDir(): string {
	const candidates = [
		resolve(process.cwd(), '../artifacts/chess'),
		resolve(process.cwd(), 'artifacts/chess')
	];
	for (const dir of candidates) {
		if (existsSync(resolve(dir, 'games.json'))) {
			return dir;
		}
	}
	throw new Error('Precomputed artifacts directory (artifacts/chess) not found.');
}

function readJson<T>(filename: string): T {
	const dir = resolveArtifactsDir();
	const raw = readFileSync(resolve(dir, filename), 'utf-8');
	return JSON.parse(raw) as T;
}

type RawCategory = QualityCategorySummary & { supporting_moves?: unknown };
type RawInsights = OverviewResponse['insights'] & {
	move_quality_overview: QualitySummaryResponse & {
		primary_categories: RawCategory[];
		contextual_categories: RawCategory[];
	};
};

function stripSupportingMoves(cat: RawCategory): QualityCategorySummary {
	const { supporting_moves: _ignored, ...rest } = cat;
	return rest;
}

export function loadPrerenderGames(): GameSummary[] {
	const games = readJson<GameSummary[]>('games.json');
	return [...games].sort((a, b) => Number(a.game_id) - Number(b.game_id));
}

export function loadPrerenderPlayers(): Record<string, PlayerComparisonEntry> {
	return readJson<Record<string, PlayerComparisonEntry>>('player_statistics.json');
}

export function loadPrerenderOverview(): OverviewResponse {
	const games = loadPrerenderGames();
	const players = loadPrerenderPlayers();
	const rawInsights = readJson<RawInsights>('insights.json');
	const rawMeta = readJson<AnalysisMetadata & { binary_path?: string }>('analysis_metadata.json');
	const { binary_path: _bp, ...metadata } = rawMeta;

	const mqo = rawInsights.move_quality_overview;
	const move_quality_overview: QualitySummaryResponse = {
		section_title: mqo.section_title,
		total_plies: mqo.total_plies,
		plies_per_player: mqo.plies_per_player,
		double_counting_note: mqo.double_counting_note,
		primary_categories: mqo.primary_categories.map(stripSupportingMoves),
		contextual_categories: mqo.contextual_categories.map(stripSupportingMoves)
	};

	const total_plies = games.reduce((sum, g) => sum + Number(g.total_plies), 0);
	const cls = rawInsights.classification_distribution ?? {};
	const playerAcpls = Object.values(players).map((p) => Number(p.overall_acpl));
	const overall_acpl =
		playerAcpls.length > 0
			? Number((playerAcpls.reduce((a, b) => a + b, 0) / playerAcpls.length).toFixed(2))
			: null;

	return {
		kpis: {
			total_games: games.length,
			total_plies,
			overall_acpl,
			total_best_or_excellent: Number(cls.Best ?? 0) + Number(cls.Excellent ?? 0),
			total_inaccuracies: Number(cls.Inaccuracy ?? 0),
			total_mistakes: Number(cls.Mistake ?? 0),
			total_blunders: Number(cls.Blunder ?? 0),
			final_score: rawInsights.final_score || 'Sindarov 7.5 - 5.5 Gukesh D'
		},
		result_distribution: rawInsights.result_distribution ?? {},
		games,
		players,
		insights: {
			...rawInsights,
			move_quality_overview
		},
		metadata
	};
}

export interface RoundClockVerification {
	game_id: number;
	game_date: string;
	result: string;
	total_moves: number;
	recorded_clocks: number;
	total_plies: number;
	pre40_positive_jumps: number;
	post40_positive_jumps: number;
	anomaly_detail: string | null;
}

export function loadPrerenderClockVerification(): RoundClockVerification[] {
	type RawMove = {
		game_id: number;
		ply: number;
		fullmove_number: number;
		color: 'white' | 'black';
		clock_seconds: number | null;
		clock_anomaly?: boolean | null;
	};
	const games = loadPrerenderGames();
	const moves = readJson<RawMove[]>('moves.json');
	const byGame = new Map<number, RawMove[]>();
	for (const m of moves) {
		const list = byGame.get(m.game_id) ?? [];
		list.push(m);
		byGame.set(m.game_id, list);
	}
	return games.map((g) => {
		const gMoves = (byGame.get(g.game_id) ?? []).sort((a, b) => a.ply - b.ply);
		let recordedClocks = 0;
		let pre40Pos = 0;
		let post40Pos = 0;
		let anomalyDetail: string | null = null;
		const prevByColor: Record<'white' | 'black', number | null> = { white: null, black: null };
		for (const m of gMoves) {
			if (m.clock_seconds !== null && m.clock_seconds !== undefined) {
				recordedClocks += 1;
				const prev = prevByColor[m.color];
				if (prev !== null) {
					const diff = m.clock_seconds - prev;
					if (diff > 0) {
						if (m.fullmove_number <= 40) {
							pre40Pos += 1;
							anomalyDetail = `Langkah ${m.fullmove_number} ${m.color === 'white' ? 'Putih' : 'Hitam'} (+${Math.round(diff)} dtk)`;
						} else {
							post40Pos += 1;
						}
					}
				}
				prevByColor[m.color] = m.clock_seconds;
			}
		}
		return {
			game_id: g.game_id,
			game_date: g.game_date,
			result: g.result,
			total_moves: g.total_moves,
			recorded_clocks: recordedClocks,
			total_plies: g.total_plies,
			pre40_positive_jumps: pre40Pos,
			post40_positive_jumps: post40Pos,
			anomaly_detail: anomalyDetail
		};
	});
}

export function filterAvailableAssets(
	rawAssets: Record<string, MediaAsset>
): Record<string, MediaAsset> {
	const staticDir = existsSync(resolve(process.cwd(), 'static'))
		? resolve(process.cwd(), 'static')
		: resolve(process.cwd(), 'ui/static');
	const out: Record<string, MediaAsset> = {};
	for (const [key, item] of Object.entries(rawAssets)) {
		if (item.src && item.src.startsWith('/')) {
			const filePath = resolve(staticDir, item.src.slice(1));
			out[key] = existsSync(filePath) ? item : { ...item, src: null };
		} else {
			out[key] = item;
		}
	}
	return out;
}
