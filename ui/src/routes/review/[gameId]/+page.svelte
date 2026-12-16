<script lang="ts">
	import { page } from '$app/stores';
	import { goto } from '$app/navigation';
	import {
		ChevronDown,
		ChevronLeft,
		ChevronRight,
		ChevronsLeft,
		ChevronsRight,
		ChevronUp,
		Clock,
		Pause,
		Play,
		RefreshCw,
		RotateCcw
	} from 'lucide-svelte';
	import { api } from '$lib/api';
	import {
		applyUciMove,
		formatApiLoadError,
		formatWorkspaceClock,
		getLatestPlayerClocks,
		getPlayerWorkspaceMeta
	} from '$lib/chessHelpers';
	import {
		formatDecimalId,
		formatEvalWhite,
		getCategoryMeta,
		translatePhase,
		translateTermination
	} from '$lib/format';
	import {
		type NotationFilterMode,
		formatReviewOutcome,
		formatShortOpening,
		groupImportantMoves,
		resolveMoveBadgeCategory,
		shortPlayerName,
		shouldShowBoardBadge
	} from '$lib/gameMetrics';
	import type { ChartConfiguration } from 'chart.js';
	import type { CandidateMove, GameDetailResponse, MoveWithEval } from '$lib/types';
	import CmChessboard from '$lib/components/CmChessboard.svelte';
	import ChartBox from '$lib/components/ChartBox.svelte';
	import CategoryIcon from '$lib/components/CategoryIcon.svelte';
	import CountryFlag from '$lib/components/CountryFlag.svelte';
	import InfoTip from '$lib/components/InfoTip.svelte';
	import MoveQualityMatrix, { type MatrixRowCount } from '$lib/components/MoveQualityMatrix.svelte';
	import type { MediaAsset } from '$lib/components/PhotoSlot.svelte';
	import StateNotice from '$lib/components/StateNotice.svelte';
	import rawAssets from '$lib/data/assets.json';

	const playerAssets = rawAssets as Record<string, MediaAsset>;

	const START_FEN = 'rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR w KQkq - 0 1';

	let gameId = $derived(Math.max(1, Number($page.params.gameId || 1)));
	let detail = $state<GameDetailResponse | null>(null);
	let moves = $state<MoveWithEval[]>([]);
	let totalGames = $state(13);
	let loading = $state(true);
	let errorMsg = $state<string | null>(null);

	let plyIndex = $state(0);
	let orientation = $state<'white' | 'black'>('white');
	let viewMode = $state<'ringkas' | 'lanjutan'>('ringkas');
	let isPlaying = $state(false);
	let previewCandidate = $state<CandidateMove | null>(null);
	let mobileMovesExpanded = $state(false);
	let selectedQualityCategory = $state<string | null>(null);
	let notationFilter = $state<NotationFilterMode>('all');
	let failedAvatars = $state<Record<string, boolean>>({});

	let movelistEl: HTMLDivElement | undefined = $state();

	function uciToPair(uci: string | null | undefined): [string, string] | undefined {
		if (!uci || uci.length < 4) return undefined;
		return [uci.slice(0, 2), uci.slice(2, 4)];
	}

	function selectPly(next: number, keepPlaying = false) {
		previewCandidate = null;
		if (!keepPlaying) isPlaying = false;
		plyIndex = Math.max(0, Math.min(moves.length, next));
	}

	async function loadGame(id: number, targetPlyParam: string | null) {
		loading = true;
		errorMsg = null;
		isPlaying = false;
		previewCandidate = null;
		selectedQualityCategory = null;
		try {
			const [d, m, allGames] = await Promise.all([
				api.gameDetail(id),
				api.gameMoves(id),
				api.games().catch(() => null)
			]);
			detail = d;
			moves = m;
			if (allGames && allGames.length > 0) {
				totalGames = allGames.length;
			}
			const parsedPly = targetPlyParam ? Number(targetPlyParam) : 0;
			if (!Number.isNaN(parsedPly) && parsedPly >= 0 && parsedPly <= m.length) {
				plyIndex = parsedPly;
			} else {
				plyIndex = 0;
			}
		} catch (err) {
			errorMsg = formatApiLoadError(err);
			detail = null;
			moves = [];
		} finally {
			loading = false;
		}
	}

	$effect(() => {
		const id = gameId;
		const plyParam = $page.url.searchParams.get('ply');
		void loadGame(id, plyParam);
	});

	// Auto-playback interval
	$effect(() => {
		if (!isPlaying || moves.length === 0) return;
		const timer = window.setInterval(() => {
			if (plyIndex >= moves.length) {
				isPlaying = false;
				return;
			}
			plyIndex += 1;
			if (plyIndex >= moves.length) {
				isPlaying = false;
			}
		}, 1050);
		return () => window.clearInterval(timer);
	});

	// Internal movelist auto-scroll without hijacking page scroll
	$effect(() => {
		const activePly = plyIndex;
		if (!movelistEl || activePly <= 0) return;
		const btn = movelistEl.querySelector(`[data-ply="${activePly}"]`) as HTMLElement | null;
		if (!btn) return;
		const cRect = movelistEl.getBoundingClientRect();
		const bRect = btn.getBoundingClientRect();
		if (bRect.top < cRect.top || bRect.bottom > cRect.bottom) {
			movelistEl.scrollTop +=
				bRect.top - cRect.top - movelistEl.clientHeight / 2 + btn.clientHeight / 2;
		}
	});

	function handleKeydown(e: KeyboardEvent) {
		if (
			e.target instanceof HTMLInputElement ||
			e.target instanceof HTMLSelectElement ||
			e.target instanceof HTMLTextAreaElement
		) {
			return;
		}
		if (e.key === 'ArrowLeft') {
			e.preventDefault();
			selectPly(plyIndex - 1);
		} else if (e.key === 'ArrowRight') {
			e.preventDefault();
			selectPly(plyIndex + 1);
		} else if (e.key === 'Home') {
			e.preventDefault();
			selectPly(0);
		} else if (e.key === 'End') {
			e.preventDefault();
			selectPly(moves.length);
		} else if (e.key === ' ') {
			e.preventDefault();
			togglePlay();
		}
	}

	function togglePlay() {
		previewCandidate = null;
		if (!isPlaying && plyIndex >= moves.length) {
			plyIndex = 0;
		}
		isPlaying = !isPlaying;
	}

	let currentMove = $derived(plyIndex > 0 ? moves[plyIndex - 1] : null);
	let primaryMeta = $derived(
		currentMove ? getCategoryMeta(currentMove.primary_classification) : null
	);

	let previewApplied = $derived.by(() => {
		if (!previewCandidate || !currentMove) return null;
		return applyUciMove(currentMove.fen_before, previewCandidate.move_uci);
	});

	let isPreviewActive = $derived(Boolean(previewCandidate && previewApplied));

	let displayedFen = $derived(
		isPreviewActive
			? previewApplied!.fenAfter
			: currentMove
				? currentMove.fen_after
				: START_FEN
	);

	let displayedLastMove = $derived(
		isPreviewActive ? uciToPair(previewCandidate?.move_uci) : uciToPair(currentMove?.uci)
	);

	let importantSquare = $derived(
		!isPreviewActive &&
			currentMove &&
			(['Mistake', 'Blunder'].includes(currentMove.primary_classification || '') ||
				currentMove.contextual_labels.includes('Miss'))
			? currentMove.uci.slice(2, 4)
			: null
	);

	let strongSquare = $derived(
		!isPreviewActive &&
			currentMove &&
			(currentMove.contextual_labels.includes('Brilliant') ||
				currentMove.contextual_labels.includes('Great Move'))
			? currentMove.uci.slice(2, 4)
			: null
	);

	let boardBadge = $derived.by(() => {
		if (isPreviewActive || plyIndex <= 0 || !currentMove) return null;
		const badgeCategory = resolveMoveBadgeCategory(
			currentMove.primary_classification,
			currentMove.contextual_labels
		);
		if (!badgeCategory || !shouldShowBoardBadge(badgeCategory, notationFilter)) return null;
		const destSquare = currentMove.uci.slice(2, 4);
		if (destSquare.length < 2) return null;
		const meta = getCategoryMeta(badgeCategory);
		return {
			square: destSquare,
			category: badgeCategory,
			ariaLabel: `Klasifikasi langkah ${currentMove.san}: ${meta.shortName} (${meta.labelId})`
		};
	});

	let recommendedArrow = $derived.by((): [string, string] | null => {
		if (isPreviewActive || !currentMove) return null;
		if (viewMode === 'lanjutan') {
			const topCand =
				currentMove.candidate_moves.find((c) => c.rank === 1) ?? currentMove.candidate_moves[0];
			return uciToPair(topCand?.move_uci || currentMove.best_move_uci) || null;
		}
		if (['Inaccuracy', 'Mistake', 'Blunder'].includes(currentMove.primary_classification || '')) {
			return uciToPair(currentMove.best_move_uci) || null;
		}
		return null;
	});

	let candidateArrow = $derived(
		isPreviewActive ? uciToPair(previewCandidate?.move_uci) || null : null
	);

	let evalWhiteCp = $derived(
		isPreviewActive
			? previewCandidate?.cp_white ?? 0
			: currentMove?.eval_after_cp_capped_white ?? 0
	);

	let evalDisplayLabel = $derived(
		isPreviewActive
			? formatEvalWhite(previewCandidate?.cp_white ?? 0, previewCandidate?.mate_white ?? null)
			: formatEvalWhite(
					currentMove?.eval_after_cp_white ?? 0,
					currentMove?.eval_after_mate_white ?? null
				)
	);

	let whiteBarPct = $derived(Math.max(5, Math.min(95, 50 + (evalWhiteCp / 800) * 45)));

	let clocks = $derived(getLatestPlayerClocks(moves, plyIndex));

	let pairedMoves = $derived.by(() => {
		const rows: Array<{ fullmove: number; white?: MoveWithEval; black?: MoveWithEval }> = [];
		for (const m of moves) {
			if (m.color === 'white') {
				rows.push({ fullmove: m.fullmove_number, white: m });
			} else {
				const last = rows[rows.length - 1];
				if (last && last.fullmove === m.fullmove_number && !last.black) {
					last.black = m;
				} else {
					rows.push({ fullmove: m.fullmove_number, black: m });
				}
			}
		}
		return rows;
	});

	let evalChartConfig = $derived.by<ChartConfiguration<'line', number[], string> | null>(() => {
		if (moves.length === 0) return null;
		const xLabels = moves.map(
			(m) => `${m.fullmove_number}${m.color === 'white' ? '.' : '...'} ${m.san}`
		);
		const yValues = moves.map((m) =>
			m.eval_after_cp_capped_white !== null
				? Number((m.eval_after_cp_capped_white / 100).toFixed(2))
				: 0
		);
		const pointRadii = moves.map((m, idx) => {
			if (idx + 1 === plyIndex) return 6;
			if (m.contextual_labels.includes('Brilliant')) return 4.5;
			if (
				['Mistake', 'Blunder'].includes(m.primary_classification || '') ||
				m.contextual_labels.includes('Miss')
			) {
				return 4;
			}
			return 0;
		});
		const pointColors = moves.map((m, idx) => {
			if (idx + 1 === plyIndex) return '#181818';
			if (m.contextual_labels.includes('Brilliant')) return '#0E7490';
			if (
				['Mistake', 'Blunder'].includes(m.primary_classification || '') ||
				m.contextual_labels.includes('Miss')
			) {
				return '#B4232F';
			}
			return '#181818';
		});

		return {
			type: 'line',
			data: {
				labels: xLabels,
				datasets: [
					{
						label: 'Evaluasi Putih',
						data: yValues,
						borderColor: '#181818',
						borderWidth: 1.75,
						pointRadius: pointRadii,
						pointHoverRadius: 5,
						pointBackgroundColor: pointColors,
						pointBorderColor: '#FFFFFF',
						pointBorderWidth: 1,
						tension: 0.15,
						fill: {
							target: 'origin',
							above: 'rgba(24, 24, 24, 0.08)',
							below: 'rgba(180, 35, 47, 0.10)'
						}
					}
				]
			},
			options: {
				interaction: { mode: 'index', intersect: false },
				plugins: {
					legend: { display: false },
					tooltip: {
						callbacks: {
							title: (items) => items[0]?.label || '',
							label: (item) => {
								const m = moves[item.dataIndex];
								if (!m) return '';
								const meta = getCategoryMeta(m.primary_classification);
								const ev = formatEvalWhite(m.eval_after_cp_white, m.eval_after_mate_white);
								const ctx = m.contextual_labels.length
									? ` · ${m.contextual_labels.map((l) => getCategoryMeta(l).labelId).join(', ')}`
									: '';
								return `Evaluasi Putih: ${ev} · ${meta.labelId}${ctx}`;
							}
						}
					}
				},
				scales: {
					x: {
						grid: { display: false },
						ticks: {
							color: '#777777',
							font: { size: 10 },
							maxTicksLimit: 6,
							maxRotation: 0
						},
						border: { color: '#EAEAEA' }
					},
					y: {
						min: -8,
						max: 8,
						ticks: {
							color: '#777777',
							font: { size: 10 },
							stepSize: 4,
							callback: (v) => formatDecimalId(Number(v))
						},
						grid: { color: '#EAEAEA' },
						border: { display: false }
					}
				}
			}
		};
	});

	let sideToMove = $derived<'white' | 'black'>(plyIndex % 2 === 0 ? 'white' : 'black');

	function buildPlayerView(
		name: string,
		elo: number | null,
		clockSec: number | null,
		clockAnomaly: boolean,
		clockJumpSec: number | null,
		color: 'white' | 'black'
	) {
		const meta = getPlayerWorkspaceMeta(name);
		return {
			name,
			elo,
			clockSec,
			clockAnomaly,
			clockJumpSec,
			color,
			initials: meta.initials,
			fullName: meta.fullName,
			country: meta.country,
			countryCode: meta.countryCode,
			title: meta.title
		};
	}

	let topPlayer = $derived.by(() => {
		if (!detail) return null;
		const g = detail.game;
		const white = buildPlayerView(
			g.white_player,
			g.white_elo,
			clocks.whiteClockSec,
			clocks.whiteAnomaly,
			clocks.whiteJumpSec,
			'white'
		);
		const black = buildPlayerView(
			g.black_player,
			g.black_elo,
			clocks.blackClockSec,
			clocks.blackAnomaly,
			clocks.blackJumpSec,
			'black'
		);
		return orientation === 'white' ? black : white;
	});

	let bottomPlayer = $derived.by(() => {
		if (!detail) return null;
		const g = detail.game;
		const white = buildPlayerView(
			g.white_player,
			g.white_elo,
			clocks.whiteClockSec,
			clocks.whiteAnomaly,
			clocks.whiteJumpSec,
			'white'
		);
		const black = buildPlayerView(
			g.black_player,
			g.black_elo,
			clocks.blackClockSec,
			clocks.blackAnomaly,
			clocks.blackJumpSec,
			'black'
		);
		return orientation === 'white' ? white : black;
	});

	let shouldShowExplanation = $derived(
		Boolean(
			currentMove &&
				(viewMode === 'lanjutan' ||
					['Inaccuracy', 'Mistake', 'Blunder'].includes(
						currentMove.primary_classification || ''
					) ||
					currentMove.contextual_labels.some((l) =>
						['Brilliant', 'Great Move', 'Miss'].includes(l)
					))
		)
	);

	let gameMatrix = $derived.by(() => {
		if (!detail) return null;
		const guk = detail.player_stats.find((p) => p.player === 'Gukesh D');
		const sin = detail.player_stats.find((p) => p.player === 'Javokhir Sindarov');
		if (!guk || !sin) return null;

		const rows: MatrixRowCount[] = [
			{
				key: 'Brilliant',
				gukeshCount: guk.contextual_counts['Brilliant'] ?? 0,
				sindarovCount: sin.contextual_counts['Brilliant'] ?? 0
			},
			{
				key: 'Great Move',
				gukeshCount: guk.contextual_counts['Great Move'] ?? 0,
				sindarovCount: sin.contextual_counts['Great Move'] ?? 0
			},
			{
				key: 'Book',
				gukeshCount: guk.contextual_counts['Book'] ?? 0,
				sindarovCount: sin.contextual_counts['Book'] ?? 0
			},
			{ key: 'Best', gukeshCount: guk.best_count, sindarovCount: sin.best_count },
			{ key: 'Excellent', gukeshCount: guk.excellent_count, sindarovCount: sin.excellent_count },
			{ key: 'Good', gukeshCount: guk.good_count, sindarovCount: sin.good_count },
			{ key: 'Inaccuracy', gukeshCount: guk.inaccuracy_count, sindarovCount: sin.inaccuracy_count },
			{ key: 'Mistake', gukeshCount: guk.mistake_count, sindarovCount: sin.mistake_count },
			{
				key: 'Miss',
				gukeshCount: guk.contextual_counts['Miss'] ?? 0,
				sindarovCount: sin.contextual_counts['Miss'] ?? 0
			},
			{ key: 'Blunder', gukeshCount: guk.blunder_count, sindarovCount: sin.blunder_count }
		];

		return {
			rows,
			gukeshAccuracy: guk.accuracy_est,
			sindarovAccuracy: sin.accuracy_est,
			gukeshColorLabel: guk.color === 'white' ? 'Putih' : 'Hitam',
			sindarovColorLabel: sin.color === 'white' ? 'Putih' : 'Hitam'
		};
	});

	let highlightedGameMoves = $derived.by(() => {
		if (selectedQualityCategory) {
			return moves.filter(
				(m) =>
					m.primary_classification === selectedQualityCategory ||
					m.contextual_labels.includes(selectedQualityCategory!)
			);
		}
		return moves.filter(
			(m) =>
				m.is_critical_moment ||
				['Mistake', 'Blunder'].includes(m.primary_classification || '') ||
				m.contextual_labels.some((l) => ['Brilliant', 'Great Move', 'Miss'].includes(l))
		);
	});

	let groupedImportantMoves = $derived(
		groupImportantMoves(highlightedGameMoves, selectedQualityCategory)
	);

	function buildMoveDataReason(hm: MoveWithEval, badgeLabel: string): string {
		if (hm.contextual_labels.includes('Brilliant') && hm.eval_gap_top2_cp !== null) {
			return `Pengorbanan + selisih #1 dan #2: ${formatDecimalId(hm.eval_gap_top2_cp / 100, 2)} bidak`;
		}
		if (hm.contextual_labels.includes('Great Move') && hm.eval_gap_top2_cp !== null) {
			return `Selisih kandidat #1 dan #2: ${formatDecimalId(hm.eval_gap_top2_cp / 100, 2)} bidak`;
		}
		if (
			hm.best_move_san &&
			hm.best_move_san !== hm.san &&
			hm.cp_loss !== null &&
			hm.cp_loss > 0
		) {
			return `Saran Stockfish 19: ${hm.best_move_san}`;
		}
		return `${badgeLabel} · ${translatePhase(hm.game_phase)}`;
	}

	function jumpToMove(ply: number) {
		selectPly(ply);
		if (typeof window !== 'undefined') {
			window.scrollTo({ top: 0, behavior: 'smooth' });
		}
	}
</script>

<svelte:window onkeydown={handleKeydown} />

<svelte:head>
	<title>Analisis Pertandingan · Babak {gameId} | FWCC2026</title>
</svelte:head>

{#snippet playerBar(p: NonNullable<typeof topPlayer>)}
	{@const isActiveTurn = plyIndex < moves.length && sideToMove === p.color}
	{@const pAsset = playerAssets[p.name.includes('Sindarov') ? 'player-sindarov' : 'player-gukesh']}
	{@const pAvatarSrc =
		pAsset && !failedAvatars[pAsset.id]
			? pAsset.src ||
				(import.meta.env.DEV && pAsset.permission_status === 'menunggu' ? pAsset.dev_src : null)
			: null}
	<div class="flex items-center justify-between gap-3 px-4 py-2.5 rounded-xl bg-[#FAF9F7] border border-[#E6E5E1]">
		<div class="flex items-center gap-3 min-w-0">
			<!-- Circular 44px Portrait -->
			<div
				class="w-11 h-11 rounded-full bg-[#FFFFFF] border border-[#E5E5E2] overflow-hidden flex items-center justify-center shrink-0 text-xs font-semibold text-[#181818]"
				aria-label={`Foto ${p.fullName}`}
			>
				{#if pAvatarSrc}
					<img
						src={pAvatarSrc}
						alt={p.fullName}
						onerror={() => {
							if (pAsset) failedAvatars[pAsset.id] = true;
						}}
						class="w-full h-full object-cover"
					/>
				{:else}
					<span>{p.initials}</span>
				{/if}
			</div>

			<div class="min-w-0">
				<div class="flex flex-wrap items-center gap-1.5">
					{#if p.title}
						<span class="text-[11px] font-semibold text-[#B4232F]">{p.title}</span>
					{/if}
					<span class="text-sm font-semibold text-[#181818] truncate">{p.fullName}</span>
					<span class="text-xs text-[#777777] tabular-nums">({p.elo ?? '-'})</span>
					<CountryFlag code={p.countryCode} label={p.country} />
				</div>
			</div>
		</div>

		<div class="text-right shrink-0">
			<span
				class={`inline-flex items-center gap-1.5 font-mono text-sm font-semibold tabular-nums px-3 py-1.5 rounded-lg border ${
					isActiveTurn
						? 'bg-[#181818] text-[#FFFFFF] border-[#181818]'
						: 'bg-[#FFFFFF] text-[#181818] border-[#E5E5E2]'
				}`}
				title={p.clockAnomaly && p.clockJumpSec !== null
					? `Catatan jam melonjak +${p.clockJumpSec} dtk di PGN sumber`
					: p.clockSec === null
						? 'Data jam tidak tercatat pada langkah ini'
						: 'Sisa waktu jam pertandingan'}
			>
				<Clock class="w-3.5 h-3.5 opacity-75" aria-hidden={true} />
				<span>{formatWorkspaceClock(p.clockSec)}</span>
			</span>
		</div>
	</div>
{/snippet}

{#if loading}
	<StateNotice kind="loading" message={`Memuat papan analisis Babak ${gameId}...`} />
{:else if errorMsg || !detail}
	<StateNotice
		kind="error"
		message={errorMsg || 'Pertandingan tidak ditemukan'}
		onRetry={() => void loadGame(gameId, null)}
	/>
{:else}
	{@const game = detail.game}
	<div class="space-y-8">
		<!-- Swiss Match Header -->
		<header class="pb-5 border-b border-[#EAEAEA] space-y-3">
			<div class="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
				<div class="space-y-1 min-w-0">
					<h2 class="text-lg sm:text-xl font-semibold tracking-tight text-[#181818]">
						{shortPlayerName(game.white_player)} vs {shortPlayerName(game.black_player)} · Babak {game.game_id} ·
						<span class={game.result === '1/2-1/2' ? 'text-[#181818]' : 'text-[#B4232F] tabular-nums'}>
							{formatReviewOutcome(game)}
						</span>
					</h2>
					<p class="text-xs text-[#777777]">
						{formatShortOpening(game.opening_name, game.eco_code)}
					</p>
				</div>

				<div class="flex flex-wrap items-center gap-2 shrink-0">
					<!-- Mode Ringkas / Lanjutan Toggle -->
					<div
						role="group"
						aria-label="Mode informasi analisis"
						class="inline-flex rounded-lg border border-[#E5E5E2] bg-[#FAF9F7] p-0.5"
					>
						<button
							type="button"
							onclick={() => (viewMode = 'ringkas')}
							aria-pressed={viewMode === 'ringkas'}
							class={`px-3 min-h-[34px] rounded-md text-xs font-medium transition-colors ${
								viewMode === 'ringkas'
									? 'bg-[#181818] text-[#FFFFFF]'
									: 'text-[#777777] hover:text-[#181818]'
							}`}
						>
							Ringkas
						</button>
						<button
							type="button"
							onclick={() => (viewMode = 'lanjutan')}
							aria-pressed={viewMode === 'lanjutan'}
							class={`px-3 min-h-[34px] rounded-md text-xs font-medium transition-colors ${
								viewMode === 'lanjutan'
									? 'bg-[#181818] text-[#FFFFFF]'
									: 'text-[#777777] hover:text-[#181818]'
							}`}
						>
							Lanjutan
						</button>
					</div>

					<select
						aria-label="Pilih babak pertandingan"
						value={game.game_id}
						onchange={(e) => {
							isPlaying = false;
							previewCandidate = null;
							void goto(`/review/${e.currentTarget.value}`);
						}}
						class="min-h-[40px] px-3 rounded-lg border border-[#E5E5E2] bg-[#FFFFFF] text-sm font-medium text-[#181818] hover:border-[#C8C8C4]"
					>
						{#each Array.from({ length: totalGames }, (_, idx) => idx + 1) as id (id)}
							<option value={id}>Babak {id}</option>
						{/each}
					</select>

					<button
						type="button"
						onclick={() => (orientation = orientation === 'white' ? 'black' : 'white')}
						aria-label="Putar orientasi papan"
						class="inline-flex items-center gap-1.5 px-3 min-h-[40px] rounded-lg border border-[#E5E5E2] bg-[#FFFFFF] text-xs font-medium text-[#181818] hover:border-[#181818] transition-colors"
					>
						<RefreshCw class="w-3.5 h-3.5" aria-hidden={true} />
						<span class="hidden sm:inline">Putar papan</span>
					</button>

					<div class="inline-flex items-center gap-1.5 rounded-lg border border-[#E5E5E2] bg-[#FFFFFF] px-3 min-h-[40px]">
						<button
							type="button"
							onclick={() => (notationFilter = notationFilter === 'all' ? 'highlights' : 'all')}
							aria-pressed={notationFilter === 'highlights'}
							class="text-xs font-medium text-[#181818] hover:text-[#B4232F]"
						>
							{notationFilter === 'all' ? 'Notasi: Semua' : 'Notasi: Sorotan saja'}
						</button>
						<InfoTip
							label="Legenda ikon notasi papan"
							text="!! Brilliant, ! Great, ★ Best, 👍 Excellent, ✓ Good, ?! Inaccuracy, ? Mistake, × Miss, ?? Blunder."
						/>
					</div>
				</div>
			</div>
		</header>

		<!-- Board-First Two-Column Workspace -->
		<section class="grid grid-cols-1 lg:grid-cols-[minmax(0,1.45fr)_minmax(340px,1fr)] gap-8 items-start">
			<!-- LEFT PANEL: Player Bar Top + Eval Bar & Chessboard + Player Bar Bottom + Controls -->
			<div class="space-y-3 max-w-[640px] mx-auto lg:mx-0 w-full">
				{#if topPlayer}
					{@render playerBar(topPlayer)}
				{/if}

				<!-- Eval Bar + Interactive Lichess Brown Chessboard -->
				<div class="flex items-stretch gap-2">
					<div
						class="w-7 rounded-lg border border-[#262626] bg-[#181818] flex flex-col justify-between shrink-0 overflow-hidden select-none"
						aria-label={`Evaluasi posisi Putih: ${evalDisplayLabel}`}
					>
						<div class="flex-1 flex items-start justify-center pt-1.5">
							{#if evalWhiteCp < 0}
								<span class="font-mono text-[9px] font-semibold text-[#FFFFFF] tabular-nums">
									{evalDisplayLabel}
								</span>
							{/if}
						</div>
						<div
							class="w-full bg-[#FFFFFF] transition-all duration-150 flex items-end justify-center pb-1.5"
							style={`height: ${whiteBarPct}%;`}
						>
							{#if evalWhiteCp >= 0}
								<span class="font-mono text-[9px] font-semibold text-[#181818] tabular-nums">
									{evalDisplayLabel}
								</span>
							{/if}
						</div>
					</div>

					<div class="flex-1 min-w-0">
						<CmChessboard
							fen={displayedFen}
							{orientation}
							lastMove={displayedLastMove}
							{importantSquare}
							{strongSquare}
							{recommendedArrow}
							{candidateArrow}
							moveBadge={boardBadge}
						/>
					</div>
				</div>

				{#if bottomPlayer}
					{@render playerBar(bottomPlayer)}
				{/if}

				<!-- Navigation Controls -->
				<div class="flex flex-wrap items-center justify-between gap-2 pt-1">
					<div class="flex items-center gap-1.5">
						<button
							type="button"
							onclick={() => selectPly(0)}
							disabled={plyIndex === 0}
							aria-label="Ke langkah pertama"
							class="inline-flex items-center justify-center min-h-[42px] min-w-[42px] rounded-lg border border-[#E5E5E2] bg-[#FFFFFF] text-[#181818] disabled:opacity-35 hover:border-[#181818] transition-colors"
						>
							<ChevronsLeft class="w-4 h-4" aria-hidden={true} />
						</button>
						<button
							type="button"
							onclick={() => selectPly(plyIndex - 1)}
							disabled={plyIndex === 0}
							aria-label="Langkah sebelumnya"
							class="inline-flex items-center justify-center min-h-[42px] min-w-[42px] rounded-lg border border-[#E5E5E2] bg-[#FFFFFF] text-[#181818] disabled:opacity-35 hover:border-[#181818] transition-colors"
						>
							<ChevronLeft class="w-4 h-4" aria-hidden={true} />
						</button>
						<button
							type="button"
							onclick={togglePlay}
							aria-label={isPlaying ? 'Jeda pemutaran' : 'Putar pertandingan'}
							class={`inline-flex items-center gap-1.5 px-4 min-h-[42px] rounded-lg border text-xs font-medium transition-colors ${
								isPlaying
									? 'border-[#B4232F] bg-[#B4232F] text-[#FFFFFF]'
									: 'border-[#181818] bg-[#181818] text-[#FFFFFF] hover:bg-[#B4232F] hover:border-[#B4232F]'
							}`}
						>
							{#if isPlaying}
								<Pause class="w-3.5 h-3.5" aria-hidden={true} />
								<span>Jeda</span>
							{:else}
								<Play class="w-3.5 h-3.5" aria-hidden={true} />
								<span>Putar</span>
							{/if}
						</button>
						<button
							type="button"
							onclick={() => selectPly(plyIndex + 1)}
							disabled={plyIndex === moves.length}
							aria-label="Langkah berikutnya"
							class="inline-flex items-center justify-center min-h-[42px] min-w-[42px] rounded-lg border border-[#E5E5E2] bg-[#FFFFFF] text-[#181818] disabled:opacity-35 hover:border-[#181818] transition-colors"
						>
							<ChevronRight class="w-4 h-4" aria-hidden={true} />
						</button>
						<button
							type="button"
							onclick={() => selectPly(moves.length)}
							disabled={plyIndex === moves.length}
							aria-label="Ke langkah terakhir"
							class="inline-flex items-center justify-center min-h-[42px] min-w-[42px] rounded-lg border border-[#E5E5E2] bg-[#FFFFFF] text-[#181818] disabled:opacity-35 hover:border-[#181818] transition-colors"
						>
							<ChevronsRight class="w-4 h-4" aria-hidden={true} />
						</button>
					</div>

					<span class="text-xs tabular-nums text-[#777777]">
						{#if currentMove}
							Langkah {currentMove.fullmove_number} ({currentMove.color === 'white' ? 'Putih' : 'Hitam'})
						{:else}
							Posisi awal
						{/if}
					</span>
				</div>
			</div>

			<!-- RIGHT PANEL (40%): Ruled Analysis + Move List + Eval Chart -->
			<aside class="rounded-xl border border-[#E5E5E2] shadow-2xs bg-[#FFFFFF] flex flex-col divide-y divide-[#EAEAEA] overflow-hidden">
				<!-- 1. Active Move Summary -->
				<div class="p-5 space-y-3">
					{#if !currentMove || !primaryMeta}
						<div class="space-y-1.5">
							<div class="flex items-center justify-between">
								<span class="text-xs font-medium uppercase tracking-wider text-[#777777]">
									Posisi Awal
								</span>
								<span class="font-mono text-xs font-semibold text-[#181818] tabular-nums">
									{formatEvalWhite(moves[0]?.eval_before_cp_white ?? 24, moves[0]?.eval_before_mate_white ?? null)}
								</span>
							</div>
							<p class="text-sm text-[#777777] leading-relaxed">
								Posisi awal sebelum langkah pertama.
							</p>
						</div>
					{:else}
						<div class="space-y-3">
							<div class="flex flex-wrap items-center justify-between gap-2">
								<div class="flex items-baseline gap-2">
									<span class="font-mono text-lg font-semibold text-[#181818] tabular-nums">
										{currentMove.fullmove_number}{currentMove.color === 'white'
											? '.'
											: '...'}
										{currentMove.san}
									</span>
									<span class="text-xs text-[#777777]">
										{translatePhase(currentMove.game_phase)}
									</span>
								</div>

								<div class="flex flex-wrap items-center gap-1.5">
									<span class="font-mono text-xs font-semibold text-[#181818] tabular-nums">
										{evalDisplayLabel}
									</span>
									<span
										class={`inline-flex items-center gap-1.5 px-2.5 py-0.5 rounded-full text-xs font-medium border ${primaryMeta.badgeClass}`}
									>
										<CategoryIcon category={currentMove.primary_classification || ''} size="sm" />
										<span>{primaryMeta.shortName}</span>
									</span>
									{#each currentMove.contextual_labels as ctxLbl (ctxLbl)}
										{@const cMeta = getCategoryMeta(ctxLbl)}
										<span
											class={`inline-flex items-center gap-1.5 px-2.5 py-0.5 rounded-full text-xs font-medium border ${cMeta.badgeClass}`}
										>
											<CategoryIcon category={ctxLbl} size="sm" />
											<span>{cMeta.shortName}</span>
										</span>
									{/each}
								</div>
							</div>

							{#if shouldShowExplanation && currentMove.move_explanation}
								<p
									class={`text-sm leading-relaxed px-3.5 py-2.5 border-l-2 bg-[#F8F8F7] text-[#181818] ${
										['Mistake', 'Blunder'].includes(currentMove.primary_classification || '') ||
										currentMove.contextual_labels.includes('Miss')
											? 'border-[#B4232F]'
											: 'border-[#181818]'
									}`}
								>
									{currentMove.move_explanation}
								</p>
							{/if}

							{#if currentMove.wdl_after_white}
								<div class="space-y-1">
									<div class="flex justify-between text-[11px] text-[#777777] tabular-nums">
										<span>Putih {(currentMove.wdl_after_white[0] / 10).toFixed(0)}%</span>
										<span>Remis {(currentMove.wdl_after_white[1] / 10).toFixed(0)}%</span>
										<span>Hitam {(currentMove.wdl_after_white[2] / 10).toFixed(0)}%</span>
									</div>
									<div class="h-1.5 rounded-full overflow-hidden flex border border-[#EAEAEA] bg-[#F8F8F7]">
										<div
											class="bg-[#FFFFFF] border-r border-[#EAEAEA]"
											style={`width: ${currentMove.wdl_after_white[0] / 10}%;`}
										></div>
										<div
											class="bg-[#B8B8B8]"
											style={`width: ${currentMove.wdl_after_white[1] / 10}%;`}
										></div>
										<div
											class="bg-[#181818]"
											style={`width: ${currentMove.wdl_after_white[2] / 10}%;`}
										></div>
									</div>
								</div>
							{/if}

							{#if isPreviewActive && previewCandidate}
								<div class="p-3 bg-[#F8F8F7] border border-[#EAEAEA] text-xs space-y-1.5">
									<div class="flex items-center justify-between gap-2">
										<span class="font-semibold text-[#181818]">
											Pratinjau #{previewCandidate.rank}: {previewCandidate.move_san}
											({formatEvalWhite(previewCandidate.cp_white, previewCandidate.mate_white)})
										</span>
										<button
											type="button"
											onclick={() => (previewCandidate = null)}
											class="inline-flex items-center gap-1 px-2 py-1 bg-[#181818] text-[#FFFFFF] text-[11px] font-medium"
										>
											<RotateCcw class="w-3 h-3" aria-hidden={true} />
											<span>Kembali</span>
										</button>
									</div>
									{#if previewCandidate.pv_san}
										<p class="font-mono text-[11px] text-[#777777]">
											Variasi: {previewCandidate.pv_san}
										</p>
									{/if}
								</div>
							{/if}

							{#if viewMode === 'ringkas' && currentMove.candidate_moves.length > 0 && currentMove.best_move_uci !== currentMove.uci}
								{@const topCand = currentMove.candidate_moves[0]}
								<div class="pt-2.5 border-t border-[#EAEAEA] flex items-center justify-between gap-2 text-xs">
									<span class="text-[#777777]">
										Alternatif terbaik: <strong class="font-mono text-[#181818]">{topCand.move_san}</strong>
									</span>
									<button
										type="button"
										onclick={() => {
											isPlaying = false;
											previewCandidate =
												previewCandidate?.move_uci === topCand.move_uci ? null : topCand;
										}}
										class="px-3 py-1.5 border border-[#181818] text-xs font-medium text-[#181818] hover:bg-[#181818] hover:text-[#FFFFFF] transition-colors"
									>
										{previewCandidate?.move_uci === topCand.move_uci
											? 'Tutup pratinjau'
											: 'Lihat di papan'}
									</button>
								</div>
							{/if}

							{#if viewMode === 'lanjutan'}
								<div class="pt-3 border-t border-[#EAEAEA] space-y-3 text-xs">
									<div class="grid grid-cols-2 gap-3 tabular-nums">
										<div class="p-2.5 bg-[#F8F8F7]">
											<span class="block text-[11px] text-[#777777]">Evaluasi Sebelum</span>
											<strong class="font-mono text-sm text-[#181818]">
												{formatEvalWhite(
													currentMove.eval_before_cp_white,
													currentMove.eval_before_mate_white
												)}
											</strong>
										</div>
										<div class="p-2.5 bg-[#F8F8F7]">
											<span class="block text-[11px] text-[#777777]">Kehilangan nilai (Stockfish 19)</span>
											<strong class="font-mono text-sm text-[#181818]">
												{currentMove.cp_loss !== null
													? `${formatDecimalId(currentMove.cp_loss / 100, 2)} bidak`
													: '-'}
											</strong>
										</div>
									</div>

									<div class="space-y-1.5">
										<p class="font-semibold text-[#181818]">
											Tiga Alternatif Langkah Terbaik
										</p>
										{#if currentMove.candidate_moves.length > 0}
											<div class="divide-y divide-[#EAEAEA] border border-[#EAEAEA]">
												{#each currentMove.candidate_moves as cand (cand.rank)}
													{@const activeCand = previewCandidate?.move_uci === cand.move_uci}
													<button
														type="button"
														onclick={() => {
															isPlaying = false;
															previewCandidate = activeCand ? null : cand;
														}}
														class={`w-full text-left px-3 py-2 transition-colors flex items-center justify-between gap-2 ${
															activeCand
																? 'bg-[#F8F8F7] text-[#B4232F] font-semibold'
																: 'bg-[#FFFFFF] hover:bg-[#F8F8F7] text-[#181818]'
														}`}
													>
														<div class="min-w-0 truncate">
															<span class="font-mono font-semibold">
																#{cand.rank} {cand.move_san}
															</span>
															<span class="font-mono text-[11px] text-[#777777] ml-2">
																{cand.pv_san}
															</span>
														</div>
														<span class="font-mono font-medium shrink-0 tabular-nums text-[#181818]">
															{formatEvalWhite(cand.cp_white, cand.mate_white)}
														</span>
													</button>
												{/each}
											</div>
										{:else}
											<p class="text-[#777777]">Posisi akhir permainan.</p>
										{/if}
									</div>
								</div>
							{/if}
						</div>
					{/if}
				</div>

				<!-- 2. Independently Scrollable Move List -->
				<div>
					<div class="px-4 py-2.5 bg-[#F8F8F7] border-b border-[#EAEAEA] flex items-center justify-between text-xs">
						<span class="font-medium text-[#181818]">
							Daftar Langkah ({game.total_moves})
						</span>
						<button
							type="button"
							onclick={() => (mobileMovesExpanded = !mobileMovesExpanded)}
							aria-expanded={mobileMovesExpanded}
							class="lg:hidden inline-flex items-center gap-1 font-medium text-[#B4232F] min-h-[36px] px-2"
						>
							<span>{mobileMovesExpanded ? 'Lipat' : 'Buka'}</span>
							{#if mobileMovesExpanded}
								<ChevronUp class="w-4 h-4" aria-hidden={true} />
							{:else}
								<ChevronDown class="w-4 h-4" aria-hidden={true} />
							{/if}
						</button>
						<span class="hidden lg:inline text-[#777777]">Notasi</span>
					</div>

					<div
						bind:this={movelistEl}
						class={`${mobileMovesExpanded ? 'block' : 'hidden'} lg:block h-[240px] lg:h-[260px] overflow-y-auto p-2 space-y-0.5`}
					>
						{#each pairedMoves as pair (pair.fullmove)}
							<div class="grid grid-cols-[38px_1fr_1fr] gap-1 items-center text-xs sm:text-sm font-mono tabular-nums">
								<span class="text-xs text-[#777777] text-right pr-2">{pair.fullmove}.</span>

								{#if pair.white}
									{@const w = pair.white}
									{@const active = plyIndex === w.ply}
									{@const badgeCat = resolveMoveBadgeCategory(w.primary_classification, w.contextual_labels)}
									{@const showIcon = shouldShowBoardBadge(badgeCat, notationFilter)}
									<button
										data-ply={w.ply}
										type="button"
										onclick={() => selectPly(w.ply)}
										class={`text-left px-2.5 min-h-[40px] sm:min-h-[32px] rounded-md flex items-center justify-between gap-1 ${
											active
												? 'bg-[#181818] text-[#FFFFFF] font-semibold'
												: 'hover:bg-[#F5F5F3] text-[#181818]'
										}`}
									>
										<span class="truncate">{w.san}</span>
										{#if showIcon && badgeCat}
											<CategoryIcon category={badgeCat} size="sm" />
										{/if}
									</button>
								{:else}
									<span></span>
								{/if}

								{#if pair.black}
									{@const b = pair.black}
									{@const active = plyIndex === b.ply}
									{@const badgeCat = resolveMoveBadgeCategory(b.primary_classification, b.contextual_labels)}
									{@const showIcon = shouldShowBoardBadge(badgeCat, notationFilter)}
									<button
										data-ply={b.ply}
										type="button"
										onclick={() => selectPly(b.ply)}
										class={`text-left px-2.5 min-h-[40px] sm:min-h-[32px] rounded-md flex items-center justify-between gap-1 ${
											active
												? 'bg-[#181818] text-[#FFFFFF] font-semibold'
												: 'hover:bg-[#F5F5F3] text-[#181818]'
										}`}
									>
										<span class="truncate">{b.san}</span>
										{#if showIcon && badgeCat}
											<CategoryIcon category={badgeCat} size="sm" />
										{/if}
									</button>
								{:else}
									<span></span>
								{/if}
							</div>
						{/each}
					</div>
				</div>

				<!-- 3. Evaluation Graph -->
				<div class="p-4 bg-[#FFFFFF] space-y-1.5">
					<div class="flex items-center justify-between text-xs">
						<span class="font-medium text-[#181818]">
							Evaluasi posisi (Putih vs Hitam)
						</span>
					</div>
					{#if evalChartConfig}
						<ChartBox
							config={evalChartConfig}
							height={145}
							onPointClick={(idx) => selectPly(idx + 1)}
							ariaLabel="Grafik evaluasi pertandingan interaktif"
						/>
					{/if}
				</div>
			</aside>
		</section>

		<!-- Game-Specific Accuracy, 10-Category Classification Matrix & Important Moves -->
		<section class="pt-8 border-t border-[#EAEAEA] grid grid-cols-1 lg:grid-cols-12 gap-10 items-start">
			{#if gameMatrix}
				<div class="lg:col-span-6 space-y-4">
					<div class="flex items-center gap-2">
						<h3 class="text-base font-semibold text-[#181818]">
							Kualitas Langkah Babak {game.game_id}
						</h3>
						<InfoTip
							label="Penjelasan estimasi akurasi babak"
							text="Estimasi akurasi FWCC2026 dihitung dari rata-rata penurunan peluang menang tiap langkah menurut Stockfish 19."
						/>
					</div>

					<MoveQualityMatrix
						rows={gameMatrix.rows}
						gukeshAccuracy={gameMatrix.gukeshAccuracy}
						sindarovAccuracy={gameMatrix.sindarovAccuracy}
						gukeshSublabel={gameMatrix.gukeshColorLabel}
						sindarovSublabel={gameMatrix.sindarovColorLabel}
						selectedCategory={selectedQualityCategory}
						onSelectCategory={(cat) => {
							selectedQualityCategory = selectedQualityCategory === cat ? null : cat;
						}}
					/>
				</div>
			{/if}

			<div class="lg:col-span-6 space-y-5">
				<div class="space-y-1.5">
					<h3 class="text-base font-semibold text-[#181818]">Ringkasan Babak {game.game_id}</h3>
					<p class="text-sm text-[#777777] leading-relaxed">
						{detail.interpretation.positional_advantage_summary || '-'}
					</p>
					<p class="text-xs text-[#777777]">
						Fase selisih terbesar: <strong class="text-[#181818]">{translatePhase(detail.interpretation.decisive_phase)}</strong> · Akhir: {translateTermination(game.termination_observed)}
					</p>
				</div>

				<!-- Important Moves or Filtered Category Moves (Jump Directly to Board) -->
				<div class="rounded-xl border border-[#EAEAE7] bg-[#F8F8F7] p-5 space-y-3">
					<div class="flex items-center justify-between gap-2">
						{#if selectedQualityCategory}
							<h4 class="text-sm font-semibold text-[#181818]">
								Langkah {getCategoryMeta(selectedQualityCategory).shortName} ({groupedImportantMoves.length})
							</h4>
						{:else}
							<h4 class="text-sm font-semibold text-[#181818]">
								Langkah Penting ({groupedImportantMoves.length})
							</h4>
						{/if}
						{#if selectedQualityCategory}
							<button
								type="button"
								onclick={() => (selectedQualityCategory = null)}
								class="text-xs font-medium text-[#B4232F] hover:underline"
							>
								Semua langkah penting
							</button>
						{/if}
					</div>

					{#if groupedImportantMoves.length === 0}
						<p class="text-xs text-[#777777]">
							Tidak ada langkah dalam kategori ini pada Babak {game.game_id}.
						</p>
					{:else}
						<div class="divide-y divide-[#EAEAEA] rounded-lg border border-[#EAEAE7] bg-[#FFFFFF] max-h-[340px] overflow-y-auto">
							{#each groupedImportantMoves as grp (grp.move.move_id)}
								{@const hm = grp.move}
								{@const badgeKey =
									selectedQualityCategory ||
									hm.contextual_labels.find((l) => ['Brilliant', 'Great Move', 'Miss'].includes(l)) ||
									hm.primary_classification ||
									'Good'}
								{@const bMeta = getCategoryMeta(badgeKey)}
								{@const isCurrent = grp.plies.includes(plyIndex)}
								<button
									type="button"
									onclick={() => jumpToMove(hm.ply)}
									class={`w-full px-3.5 py-2.5 text-left flex items-center justify-between gap-3 transition-colors ${
										isCurrent ? 'bg-[#F8F8F7]' : 'hover:bg-[#F8F8F7]/70'
									}`}
								>
									<div class="flex items-center gap-2.5 min-w-0">
										<CategoryIcon category={badgeKey} size="sm" />
										<div class="min-w-0">
											<p class="text-xs sm:text-sm font-medium text-[#181818] truncate">
												<span class="font-mono font-semibold tabular-nums">
													{grp.fullmoveLabels.join(', ')}{hm.color === 'white' ? '.' : '...'} {hm.san}
												</span>
												{#if grp.count > 1}
													<span class="text-xs text-[#777777] ml-1">({grp.count}x)</span>
												{/if}
												<span class="text-xs text-[#777777] ml-1.5">· {hm.player}</span>
											</p>
											<p class="text-[11px] text-[#777777] truncate">
												{buildMoveDataReason(hm, bMeta.shortName)}
											</p>
										</div>
									</div>

									{#if hm.cp_loss !== null && hm.cp_loss > 0}
										<span class="text-right shrink-0">
											<span class="block text-[10px] text-[#777777]">Kehilangan nilai</span>
											<span class="font-mono text-xs tabular-nums text-[#B4232F]">
												{formatDecimalId(hm.cp_loss / 100, 2)} bidak
											</span>
										</span>
									{/if}
								</button>
							{/each}
						</div>
					{/if}
				</div>
			</div>
		</section>
	</div>
{/if}
