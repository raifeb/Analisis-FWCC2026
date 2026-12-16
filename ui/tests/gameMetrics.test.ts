import { describe, it } from 'node:test';
import assert from 'node:assert/strict';
import { existsSync, readFileSync } from 'node:fs';
import { resolve } from 'node:path';
import type { GameSummary, MoveWithEval, OverviewResponse } from '../src/lib/types.ts';
import {
	analyzeClockDataWarnings,
	formatApiLoadError,
	formatWorkspaceClock,
	getLatestPlayerClocks
} from '../src/lib/chessHelpers.ts';
import {
	computeAgeAtDate,
	computeCumulativeScores,
	computeResultCounts,
	formatReviewHeaderTitle,
	formatReviewOutcome,
	formatShortOpening,
	getDecisiveReviewHref,
	getSquareOverlayCoords,
	groupImportantMoves,
	matchesResultFilter,
	resolveMoveBadgeCategory,
	shouldShowBoardBadge
} from '../src/lib/gameMetrics.ts';
import { MATCH_PLAYERS } from '../src/lib/players.ts';

const games: GameSummary[] = JSON.parse(
	readFileSync(resolve(process.cwd(), '../artifacts/chess/games.json'), 'utf-8')
);
const moves: MoveWithEval[] = JSON.parse(
	readFileSync(resolve(process.cwd(), '../artifacts/chess/moves.json'), 'utf-8')
);
const insights: OverviewResponse['insights'] = JSON.parse(
	readFileSync(resolve(process.cwd(), '../artifacts/chess/insights.json'), 'utf-8')
);
const editorial = JSON.parse(
	readFileSync(resolve(process.cwd(), 'src/lib/data/editorial.json'), 'utf-8')
);
const assets = JSON.parse(
	readFileSync(resolve(process.cwd(), 'src/lib/data/assets.json'), 'utf-8')
);

describe('computeCumulativeScores', () => {
	it('produces the exact round 1-13 cumulative scores from artifacts/chess/games.json', () => {
		const res = computeCumulativeScores(games);
		assert.deepEqual(res.labels, [
			'B1',
			'B2',
			'B3',
			'B4',
			'B5',
			'B6',
			'B7',
			'B8',
			'B9',
			'B10',
			'B11',
			'B12',
			'B13'
		]);
		assert.deepEqual(res.sindarov, [0.5, 1, 1.5, 2, 3, 4, 4.5, 5, 5.5, 6, 6, 7, 7.5]);
		assert.deepEqual(res.gukesh, [0.5, 1, 1.5, 2, 2, 2, 2.5, 3, 3.5, 4, 5, 5, 5.5]);
		assert.equal(res.sindarovFinal, 7.5);
		assert.equal(res.gukeshFinal, 5.5);
	});
});

describe('matchesResultFilter', () => {
	it('filters Sindarov wins, Gukesh wins, draws, and decisive games accurately from artifacts', () => {
		const sindarovIds = games.filter((g) => matchesResultFilter(g, 'sindarov')).map((g) => g.game_id);
		const gukeshIds = games.filter((g) => matchesResultFilter(g, 'gukesh')).map((g) => g.game_id);
		const drawIds = games.filter((g) => matchesResultFilter(g, 'draw')).map((g) => g.game_id);
		const decisiveIds = games.filter((g) => matchesResultFilter(g, 'decisive')).map((g) => g.game_id);

		assert.deepEqual(sindarovIds, [5, 6, 12]);
		assert.deepEqual(gukeshIds, [11]);
		assert.equal(drawIds.length, 9);
		assert.deepEqual(decisiveIds, [5, 6, 11, 12]);
	});
});

describe('derived metrics from artifacts', () => {
	it('computes match result counts dynamically from games.json', () => {
		assert.deepEqual(computeResultCounts(games), {
			total: 13,
			decisive: 4,
			draws: 9,
			sindarovWins: 3,
			gukeshWins: 1
		});
	});

	it('derives the championship-clinching review href from decisive games & critical moments', () => {
		const href = getDecisiveReviewHref(insights.decisive_games, insights.top_critical_moments);
		assert.equal(href, '/review/12?ply=63');
	});
});

describe('editorial.json and assets.json integrity', () => {
	it('covers decisive games 5, 6, 11, 12 with FENs matching moves.json and valid media metadata', () => {
		const storyIds = editorial.decisive_stories.map((s: { game_id: number }) => s.game_id);
		assert.deepEqual(storyIds, [5, 6, 11, 12]);

		const moveMap = new Map(moves.map((m) => [`${m.game_id}:${m.ply}`, m]));
		for (const story of editorial.decisive_stories) {
			const mv = moveMap.get(`${story.game_id}:${story.ply}`);
			assert.ok(mv, `Missing move for game ${story.game_id} ply ${story.ply}`);
			assert.equal(story.diagram.fen, mv.fen_after);
			assert.equal(story.review_link, `/review/${story.game_id}?ply=${story.ply}`);
			assert.ok(story.sentences.length >= 2 && story.sentences.length <= 3);
			assert.ok(story.news_links.length >= 1);
			assert.ok(assets[story.photo_slot_id], `Missing asset ${story.photo_slot_id}`);
		}

		for (const [id, item] of Object.entries(assets) as Array<[string, Record<string, unknown>]>) {
			for (const field of ['src', 'credit', 'source_url', 'license', 'accessed_at']) {
				assert.ok(field in item, `Asset ${id} missing required field ${field}`);
			}
			assert.ok(!JSON.stringify(item).includes('gstatic.com'), `Asset ${id} must not use gstatic.com`);
			if (item.permission_status === 'menunggu') {
				assert.equal(item.src, null, `Asset ${id} with permission_status=menunggu must keep src=null for prod`);
			}
		}

		assert.equal(assets['hero-match'].permission_status, 'disetujui');
		assert.equal(assets['hero-match'].src, '/images/match-hero-fide.jpg');
		assert.ok(existsSync(resolve(process.cwd(), 'static/images/match-hero-fide.jpg')));
		assert.equal(assets['player-sindarov'].src, '/images/player-sindarov.webp');
		assert.equal(assets['player-gukesh'].src, '/images/player-gukesh.webp');
		assert.ok(existsSync(resolve(process.cwd(), 'static/images/player-sindarov.webp')));
		assert.ok(existsSync(resolve(process.cwd(), 'static/images/player-gukesh.webp')));
	});
});

describe('groupImportantMoves', () => {
	it('collapses repeated identical moves such as 34/36/38 Rh5 in Game 1 into one row', () => {
		const mockMoves = [
			{
				move_id: 'G01_P067',
				game_id: 1,
				ply: 67,
				fullmove_number: 34,
				color: 'white' as const,
				player: 'Javokhir Sindarov',
				san: 'Rh5',
				uci: 'g5h5',
				fen_before: '',
				fen_after: '',
				clock_remaining_sec: null,
				emt_sec: null,
				clock_anomaly: false,
				game_phase: 'middlegame',
				engine_depth_reached: 12,
				eval_before_cp_white: 0,
				eval_before_mate_white: null,
				eval_after_cp_white: 0,
				eval_after_mate_white: null,
				eval_after_cp_capped_white: 0,
				best_move_uci: 'g5h5',
				best_move_san: 'Rh5',
				pv_top1_uci: 'g5h5',
				candidate_moves: [],
				eval_gap_top2_cp: 483,
				wdl_after_white: [0, 1000, 0] as [number, number, number],
				cp_loss: 0,
				win_prob_loss: 0,
				primary_classification: 'Best',
				move_classification: 'Best',
				contextual_labels: ['Great Move'],
				is_critical_moment: false,
				move_explanation: ''
			},
			{
				move_id: 'G01_P071',
				game_id: 1,
				ply: 71,
				fullmove_number: 36,
				color: 'white' as const,
				player: 'Javokhir Sindarov',
				san: 'Rh5',
				uci: 'g5h5',
				fen_before: '',
				fen_after: '',
				clock_remaining_sec: null,
				emt_sec: null,
				clock_anomaly: false,
				game_phase: 'middlegame',
				engine_depth_reached: 12,
				eval_before_cp_white: 0,
				eval_before_mate_white: null,
				eval_after_cp_white: 0,
				eval_after_mate_white: null,
				eval_after_cp_capped_white: 0,
				best_move_uci: 'g5h5',
				best_move_san: 'Rh5',
				pv_top1_uci: 'g5h5',
				candidate_moves: [],
				eval_gap_top2_cp: 359,
				wdl_after_white: [0, 1000, 0] as [number, number, number],
				cp_loss: 0,
				win_prob_loss: 0,
				primary_classification: 'Best',
				move_classification: 'Best',
				contextual_labels: ['Great Move'],
				is_critical_moment: false,
				move_explanation: ''
			},
			{
				move_id: 'G01_P075',
				game_id: 1,
				ply: 75,
				fullmove_number: 38,
				color: 'white' as const,
				player: 'Javokhir Sindarov',
				san: 'Rh5',
				uci: 'g5h5',
				fen_before: '',
				fen_after: '',
				clock_remaining_sec: null,
				emt_sec: null,
				clock_anomaly: false,
				game_phase: 'middlegame',
				engine_depth_reached: 12,
				eval_before_cp_white: 0,
				eval_before_mate_white: null,
				eval_after_cp_white: 0,
				eval_after_mate_white: null,
				eval_after_cp_capped_white: 0,
				best_move_uci: 'g5h5',
				best_move_san: 'Rh5',
				pv_top1_uci: 'g5h5',
				candidate_moves: [],
				eval_gap_top2_cp: 446,
				wdl_after_white: [0, 1000, 0] as [number, number, number],
				cp_loss: 0,
				win_prob_loss: 0,
				primary_classification: 'Best',
				move_classification: 'Best',
				contextual_labels: ['Great Move'],
				is_critical_moment: false,
				move_explanation: ''
			}
		];

		const grouped = groupImportantMoves(mockMoves, null);
		assert.equal(grouped.length, 1);
		assert.deepEqual(grouped[0].fullmoveLabels, ['34', '36', '38']);
		assert.equal(grouped[0].count, 3);
	});
});

describe('Game Review header formatting', () => {
	it('formats titles with Remis or winner name and shortens opening names with ECO', () => {
		const g1 = games.find((g) => g.game_id === 1)!;
		const g5 = games.find((g) => g.game_id === 5)!;
		const g6 = games.find((g) => g.game_id === 6)!;
		const g11 = games.find((g) => g.game_id === 11)!;

		assert.equal(formatReviewOutcome(g1), 'Remis');
		assert.equal(formatReviewHeaderTitle(g1), 'Sindarov vs Gukesh · Babak 1 · Remis');
		assert.equal(formatShortOpening(g1.opening_name, g1.eco_code), 'Ruy Lopez: Berlin Defense (C67)');

		assert.equal(formatReviewHeaderTitle(g5), 'Sindarov vs Gukesh · Babak 5 · 1-0 (Sindarov)');
		assert.equal(formatReviewHeaderTitle(g6), 'Gukesh vs Sindarov · Babak 6 · 0-1 (Sindarov)');
		assert.equal(formatReviewHeaderTitle(g11), 'Sindarov vs Gukesh · Babak 11 · 0-1 (Gukesh)');
	});
});

describe('Part D: clocks, missing data, warnings, and API errors', () => {
	it('displays tidak tercatat instead of --:--:-- when clock is missing', () => {
		assert.equal(formatWorkspaceClock(null), 'tidak tercatat');
		assert.equal(formatWorkspaceClock(undefined), 'tidak tercatat');
		assert.equal(formatWorkspaceClock(923), '00:15:23');
	});

	it('detects missing clock on active move and +114s anomaly in Game 1', () => {
		const g1Moves = moves.filter((m) => m.game_id === 1);
		const start = getLatestPlayerClocks(g1Moves, 0);
		assert.equal(start.whiteClockSec, null);
		assert.equal(start.blackClockSec, null);

		const atPly1 = getLatestPlayerClocks(g1Moves, 1);
		assert.equal(atPly1.whiteClockSec, null);

		const atPly74 = getLatestPlayerClocks(g1Moves, 74);
		assert.equal(atPly74.blackAnomaly, true);
		assert.equal(atPly74.blackJumpSec, 114);
	});

	it('generates data-driven warning banner for Game 1 and Game 2, and null for Game 5', () => {
		const g1Warn = analyzeClockDataWarnings(moves.filter((m) => m.game_id === 1));
		assert.ok(g1Warn);
		assert.equal(g1Warn.recordedCount, 26);
		assert.equal(g1Warn.totalPlies, 76);
		assert.ok(g1Warn.message.includes('26 dari 76 langkah'));
		assert.ok(g1Warn.message.includes('+114 dtk di langkah 37 Hitam'));
		assert.ok(g1Warn.message.includes('Kemungkinan galat pencatatan di PGN sumber'));

		const g2Warn = analyzeClockDataWarnings(moves.filter((m) => m.game_id === 2));
		assert.ok(g2Warn);
		assert.ok(g2Warn.message.includes('38 dari 40 langkah'));

		const g5Warn = analyzeClockDataWarnings(moves.filter((m) => m.game_id === 5));
		assert.equal(g5Warn, null);
	});

	it('formats API load errors clearly in Indonesian', () => {
		const msg = formatApiLoadError(new Error('Failed to fetch'));
		assert.ok(msg.includes('Gagal terhubung ke server data analisis'));
		const httpMsg = formatApiLoadError(new Error('API 404: Game 99 not found'));
		assert.ok(httpMsg.includes('API 404'));
	});
});

describe('Part E: board badge coordinates and notation filter', () => {
	it('computes square coordinates accurately for white and black orientation', () => {
		assert.deepEqual(getSquareOverlayCoords('e4', 'white'), { col: 4, row: 4 });
		assert.deepEqual(getSquareOverlayCoords('a1', 'white'), { col: 0, row: 7 });
		assert.deepEqual(getSquareOverlayCoords('a1', 'black'), { col: 7, row: 0 });
		assert.deepEqual(getSquareOverlayCoords('h8', 'white'), { col: 7, row: 0 });
		assert.deepEqual(getSquareOverlayCoords('h8', 'black'), { col: 0, row: 7 });
	});

	it('prioritizes contextual highlights and hides Best/Excellent/Good/Book in highlights filter', () => {
		assert.equal(resolveMoveBadgeCategory('Best', ['Great Move']), 'Great Move');
		assert.equal(resolveMoveBadgeCategory('Best', ['Brilliant', 'Great Move']), 'Brilliant');
		assert.equal(resolveMoveBadgeCategory('Best', []), 'Best');

		assert.equal(shouldShowBoardBadge('Best', 'all'), true);
		assert.equal(shouldShowBoardBadge('Best', 'highlights'), false);
		assert.equal(shouldShowBoardBadge('Excellent', 'highlights'), false);
		assert.equal(shouldShowBoardBadge('Good', 'highlights'), false);
		assert.equal(shouldShowBoardBadge('Book', 'highlights'), false);

		assert.equal(shouldShowBoardBadge('Brilliant', 'highlights'), true);
		assert.equal(shouldShowBoardBadge('Great Move', 'highlights'), true);
		assert.equal(shouldShowBoardBadge('Inaccuracy', 'highlights'), true);
		assert.equal(shouldShowBoardBadge('Mistake', 'highlights'), true);
		assert.equal(shouldShowBoardBadge('Miss', 'highlights'), true);
		assert.equal(shouldShowBoardBadge('Blunder', 'highlights'), true);
	});
});

describe('age_narrative and dynamic round age calculation', () => {
	it('computes player ages dynamically per round from birth_date and games.json dates', () => {
		const sindarov = MATCH_PLAYERS.find((p) => p.id === 'sindarov')!;
		const gukesh = MATCH_PLAYERS.find((p) => p.id === 'gukesh')!;
		const g1 = games.find((g) => g.game_id === 1)!;
		const g11 = games.find((g) => g.game_id === 11)!;
		const g12 = games.find((g) => g.game_id === 12)!;
		const g13 = games.find((g) => g.game_id === 13)!;

		assert.equal(computeAgeAtDate(sindarov.birthDate, g1.game_date), 20);
		assert.equal(computeAgeAtDate(gukesh.birthDate, g1.game_date), 20);
		assert.equal(computeAgeAtDate(sindarov.birthDate, g11.game_date), 20);
		assert.equal(computeAgeAtDate(sindarov.birthDate, g12.game_date), 21);
		assert.equal(computeAgeAtDate(sindarov.birthDate, g13.game_date), 21);
		assert.equal(computeAgeAtDate(gukesh.birthDate, g13.game_date), 20);

		assert.ok(editorial.age_narrative?.cards?.length === 4);
		for (const card of editorial.age_narrative.cards) {
			assert.ok(card.source_url && card.source_url.startsWith('https://'));
		}
	});
});
