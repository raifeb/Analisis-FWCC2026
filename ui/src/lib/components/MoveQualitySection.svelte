<script lang="ts">
	import { X } from 'lucide-svelte';
	import type { ChartConfiguration } from 'chart.js';
	import { api } from '$lib/api';
	import {
		CLASSIFICATION_DISPLAY_ORDER,
		PRIMARY_CATEGORY_KEYS,
		formatDecimalId,
		formatEvalWhite,
		getCategoryMeta,
		translatePhase
	} from '$lib/format';
	import type {
		PlayerComparisonEntry,
		QualityMovesResponse,
		QualitySummaryResponse
	} from '$lib/types';
	import CategoryIcon from './CategoryIcon.svelte';
	import ChartBox from './ChartBox.svelte';
	import InfoTip from './InfoTip.svelte';
	import MoveQualityMatrix, { type MatrixRowCount } from './MoveQualityMatrix.svelte';
	import StateNotice from './StateNotice.svelte';

	let {
		summary,
		players
	}: {
		summary: QualitySummaryResponse;
		players: Record<string, PlayerComparisonEntry>;
	} = $props();

	let selectedCategory = $state<string | null>(null);
	let playerFilter = $state<string>('');
	let drilldownData = $state<QualityMovesResponse | null>(null);
	let drillLoading = $state(false);
	let drillError = $state<string | null>(null);

	let gukesh = $derived(players['Gukesh D'] ?? null);
	let sindarov = $derived(players['Javokhir Sindarov'] ?? null);

	let matrixRows = $derived.by<MatrixRowCount[]>(() => {
		const allCats = [...summary.primary_categories, ...summary.contextual_categories];
		const map = new Map(allCats.map((c) => [c.key, c]));
		return CLASSIFICATION_DISPLAY_ORDER.map((key) => {
			const c = map.get(key);
			return {
				key,
				gukeshCount: c?.by_player['Gukesh D']?.count ?? 0,
				sindarovCount: c?.by_player['Javokhir Sindarov']?.count ?? 0
			};
		});
	});

	let primaryComparisonChart = $derived.by<ChartConfiguration<'bar', number[], string>>(() => {
		const labels = PRIMARY_CATEGORY_KEYS.map((k) => getCategoryMeta(k).shortName);
		const map = new Map(summary.primary_categories.map((c) => [c.key, c]));
		return {
			type: 'bar',
			data: {
				labels,
				datasets: [
					{
						label: `Gukesh D (${formatDecimalId(gukesh?.overall_accuracy_est, 1)}%)`,
						data: PRIMARY_CATEGORY_KEYS.map((k) => map.get(k)?.by_player['Gukesh D']?.count ?? 0),
						backgroundColor: '#3B6978'
					},
					{
						label: `Sindarov (${formatDecimalId(sindarov?.overall_accuracy_est, 1)}%)`,
						data: PRIMARY_CATEGORY_KEYS.map(
							(k) => map.get(k)?.by_player['Javokhir Sindarov']?.count ?? 0
						),
						backgroundColor: '#181818'
					}
				]
			},
			options: {
				interaction: { mode: 'index', intersect: false },
				plugins: {
					legend: {
						position: 'bottom',
						align: 'start',
						labels: { color: '#181818', boxWidth: 10, boxHeight: 10, font: { size: 12 } }
					}
				},
				scales: {
					x: {
						grid: { display: false },
						ticks: { color: '#777777', font: { size: 11 } },
						border: { color: '#EAEAEA' }
					},
					y: {
						beginAtZero: true,
						ticks: {
							color: '#777777',
							font: { size: 11 },
							callback: (v) => formatDecimalId(Number(v))
						},
						grid: { color: '#EAEAEA' },
						border: { display: false }
					}
				}
			}
		};
	});

	async function openCategory(catKey: string, player = '') {
		if (selectedCategory === catKey && player === playerFilter && drilldownData) {
			selectedCategory = null;
			return;
		}
		selectedCategory = catKey;
		playerFilter = player;
		drillLoading = true;
		drillError = null;
		try {
			drilldownData = await api.qualityMoves(catKey, {
				player: player || undefined,
				limit: 30,
				offset: 0
			});
		} catch (err) {
			drillError = err instanceof Error ? err.message : 'Gagal memuat daftar langkah';
			drilldownData = null;
		} finally {
			drillLoading = false;
		}
	}
</script>

<section aria-labelledby="kualitas-langkah-heading" class="pt-10 border-t border-[#EAEAEA] space-y-8">
	<div class="flex flex-col sm:flex-row sm:items-end justify-between gap-4">
		<div class="space-y-1 max-w-2xl">
			<h3 id="kualitas-langkah-heading" class="text-xl font-semibold tracking-tight text-[#181818]">
				Kualitas Langkah
			</h3>
			<p class="text-sm text-[#777777]">
				Rekap {gukesh?.games_played ?? sindarov?.games_played ?? 0} pertandingan ({summary.total_plies.toLocaleString('id-ID')} langkah; {gukesh?.total_plies ?? summary.plies_per_player['Gukesh D'] ?? 0} per pemain).
			</p>
		</div>

		{#if gukesh && sindarov}
			<div class="flex items-center gap-6 text-xs tabular-nums shrink-0">
				<div>
					<span class="text-[#777777] inline-flex items-center gap-1">
						<span>Estimasi Akurasi Gukesh</span>
						<InfoTip
							label="Penjelasan estimasi akurasi FWCC2026"
							text="Dihitung dari rata-rata penurunan peluang menang tiap langkah menurut Stockfish 19. Tidak setara langsung dengan angka Chess.com atau Lichess."
						/>
					</span>
					<strong class="block text-lg font-semibold text-[#181818]">
						{formatDecimalId(gukesh.overall_accuracy_est, 1)}%
					</strong>
				</div>
				<div class="border-l border-[#EAEAEA] pl-6">
					<span class="text-[#777777] block">Estimasi Akurasi Sindarov</span>
					<strong class="text-lg font-semibold text-[#181818]">
						{formatDecimalId(sindarov.overall_accuracy_est, 1)}%
					</strong>
				</div>
			</div>
		{/if}
	</div>

	<!-- Split Layout: 4-Column Chess.com Comparison Matrix (Left) + Visual Comparison Chart (Right) -->
	<div class="grid grid-cols-1 lg:grid-cols-12 gap-10 items-start">
		<div class="lg:col-span-6">
			<MoveQualityMatrix
				rows={matrixRows}
				gukeshAccuracy={gukesh?.overall_accuracy_est ?? null}
				sindarovAccuracy={sindarov?.overall_accuracy_est ?? null}
				gukeshSublabel={`${summary.plies_per_player['Gukesh D'] ?? 0} giliran`}
				sindarovSublabel={`${summary.plies_per_player['Javokhir Sindarov'] ?? 0} giliran`}
				{selectedCategory}
				onSelectCategory={(cat) => void openCategory(cat)}
			/>
		</div>

		<div class="lg:col-span-6 rounded-xl border border-[#EAEAE7] bg-[#F8F8F7] p-6 space-y-4">
			<div class="space-y-1">
				<h4 class="text-sm font-semibold text-[#181818]">
					Sebaran Kualitas Langkah
				</h4>
				<p class="text-xs text-[#777777]">
					Enam kategori utama mencakup seluruh langkah, sementara empat label khusus menandai momen menonjol.
				</p>
			</div>

			<ChartBox
				config={primaryComparisonChart}
				height={270}
				ariaLabel="Grafik perbandingan enam kategori kualitas langkah utama Gukesh D vs Javokhir Sindarov"
			/>

			<div class="pt-3 border-t border-[#EAEAEA] flex flex-wrap gap-x-5 gap-y-2 text-xs text-[#777777] tabular-nums">
				{#each summary.contextual_categories as ctx (ctx.key)}
					{@const meta = getCategoryMeta(ctx.key)}
					<button
						type="button"
						onclick={() => void openCategory(ctx.key)}
						class="inline-flex items-center gap-1.5 hover:text-[#181818]"
					>
						<CategoryIcon category={ctx.key} size="sm" />
						<span class="font-medium text-[#181818]">{meta.shortName}:</span>
						<span>
							GD {ctx.by_player['Gukesh D']?.count ?? 0} · JS {ctx.by_player['Javokhir Sindarov']?.count ?? 0}
						</span>
					</button>
				{/each}
			</div>
		</div>
	</div>

	<!-- Interactive Category Drill-Down -->
	{#if selectedCategory}
		<div class="p-6 rounded-xl bg-[#F8F8F7] border border-[#EAEAE7] space-y-4">
			<div class="flex flex-wrap items-center justify-between gap-3">
				<div class="flex items-center gap-2.5">
					<CategoryIcon category={selectedCategory} />
					<div>
						<h4 class="text-sm font-semibold text-[#181818]">
							{getCategoryMeta(selectedCategory).shortName} ({getCategoryMeta(selectedCategory).labelId})
						</h4>
						{#if drilldownData}
							<p class="text-xs text-[#777777] tabular-nums mt-0.5">
								{drilldownData.moves.length} dari {drilldownData.total_matching} langkah ({drilldownData.pct}% dari {drilldownData.denominator.toLocaleString('id-ID')} giliran)
							</p>
						{/if}
					</div>
				</div>

				<div class="flex items-center gap-2">
					<select
						aria-label="Filter pemain"
						value={playerFilter}
						onchange={(e) => void openCategory(selectedCategory!, e.currentTarget.value)}
						class="min-h-[38px] px-3 rounded-lg border border-[#E5E5E2] bg-[#FFFFFF] text-xs text-[#181818]"
					>
						<option value="">Kedua pemain</option>
						<option value="Gukesh D">Dommaraju Gukesh</option>
						<option value="Javokhir Sindarov">Javokhir Sindarov</option>
					</select>

					<button
						type="button"
						onclick={() => (selectedCategory = null)}
						aria-label="Tutup daftar langkah"
						class="inline-flex items-center justify-center min-h-[38px] min-w-[38px] rounded-lg border border-[#E5E5E2] bg-[#FFFFFF] text-[#181818] hover:border-[#181818]"
					>
						<X class="w-4 h-4" aria-hidden={true} />
					</button>
				</div>
			</div>

			{#if drillLoading}
				<StateNotice kind="loading" message="Memuat daftar langkah..." />
			{:else if drillError}
				<StateNotice
					kind="error"
					message={drillError}
					onRetry={() => void openCategory(selectedCategory!, playerFilter)}
				/>
			{:else if !drilldownData || drilldownData.moves.length === 0}
				<StateNotice kind="empty" message="Tidak ada langkah untuk filter ini." />
			{:else}
				<div class="overflow-x-auto max-h-[280px] overflow-y-auto rounded-lg bg-[#FFFFFF] border border-[#EAEAE7]">
					<table class="w-full text-left text-xs sm:text-sm">
						<thead class="border-b border-[#EAEAEA] text-xs text-[#777777] bg-[#FFFFFF] sticky top-0">
							<tr>
								<th class="py-2.5 px-4 font-medium">Babak &amp; Langkah</th>
								<th class="py-2.5 px-3 font-medium">Pemain</th>
								<th class="py-2.5 px-3 font-medium">Langkah</th>
								<th class="py-2.5 px-3 font-medium">Fase</th>
								<th class="py-2.5 px-3 font-medium text-right">Evaluasi</th>
								<th class="py-2.5 px-4 font-medium text-right">Tinjau</th>
							</tr>
						</thead>
						<tbody class="divide-y divide-[#EAEAEA]">
							{#each drilldownData.moves as m (m.move_id)}
								<tr class="hover:bg-[#F8F8F7]">
									<td class="py-2.5 px-4 font-medium text-[#181818] tabular-nums whitespace-nowrap">
										Babak {m.game_id} · {m.fullmove_number}{m.color === 'white' ? '.' : '...'}
									</td>
									<td class="py-2.5 px-3 text-[#181818] whitespace-nowrap">{m.player}</td>
									<td class="py-2.5 px-3 font-mono whitespace-nowrap text-[#181818]">
										{m.san}
									</td>
									<td class="py-2.5 px-3 text-xs text-[#777777] whitespace-nowrap">
										{translatePhase(m.game_phase)}
									</td>
									<td class="py-2.5 px-3 text-right font-mono text-xs tabular-nums text-[#777777] whitespace-nowrap">
										{formatEvalWhite(m.eval_after_cp_white, null)}
									</td>
									<td class="py-2.5 px-4 text-right whitespace-nowrap">
										<a href={m.review_link} class="text-xs font-medium text-[#B4232F] hover:underline">
											Buka &rarr;
										</a>
									</td>
								</tr>
							{/each}
						</tbody>
					</table>
				</div>
			{/if}
		</div>
	{/if}
</section>
