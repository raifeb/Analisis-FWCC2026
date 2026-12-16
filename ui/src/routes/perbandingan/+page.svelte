<script lang="ts">
	import { ChevronDown } from 'lucide-svelte';
	import { formatDecimalId, getCategoryMeta } from '$lib/format';
	import { computeCumulativeScores } from '$lib/gameMetrics';
	import type { ChartConfiguration } from 'chart.js';
	import type { GameSummary, PlayerComparisonEntry } from '$lib/types';
	import CategoryIcon from '$lib/components/CategoryIcon.svelte';
	import ChartBox from '$lib/components/ChartBox.svelte';
	import InfoTip from '$lib/components/InfoTip.svelte';

	const PRIMARY_KEYS = ['Best', 'Excellent', 'Good', 'Inaccuracy', 'Mistake', 'Blunder'] as const;
	const CONTEXTUAL_KEYS = ['Brilliant', 'Great Move', 'Book', 'Miss'] as const;

	let {
		data
	}: { data: { players: Record<string, PlayerComparisonEntry>; games: GameSummary[] } } = $props();
	let players = $derived(data.players);
	let scores = $derived(computeCumulativeScores(data.games));
	let totalGames = $derived(data.games.length);

	let sindarov = $derived(players?.['Javokhir Sindarov'] ?? null);
	let gukesh = $derived(players?.['Gukesh D'] ?? null);

	let acplTrendConfig = $derived.by<ChartConfiguration<'line', number[], string>>(() => {
		const labels = sindarov ? sindarov.per_game.map((g) => `B${g.game_id}`) : [];
		return {
			type: 'line',
			data: {
				labels,
				datasets: [
					{
						label: 'Javokhir Sindarov',
						data: sindarov ? sindarov.per_game.map((g) => Number(g.acpl.toFixed(2))) : [],
						borderColor: '#181818',
						backgroundColor: '#181818',
						borderWidth: 2,
						pointRadius: 3,
						pointHoverRadius: 5,
						tension: 0
					},
					{
						label: 'Gukesh D',
						data: gukesh ? gukesh.per_game.map((g) => Number(g.acpl.toFixed(2))) : [],
						borderColor: '#3B6978',
						backgroundColor: '#3B6978',
						borderWidth: 2,
						pointRadius: 3,
						pointHoverRadius: 5,
						tension: 0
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
					},
					tooltip: {
						callbacks: {
							label: (item) => `${item.dataset.label}: ${formatDecimalId(Number(item.parsed.y), 2)} cp`
						}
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

	let phaseChartConfig = $derived.by<ChartConfiguration<'bar', number[], string>>(() => ({
		type: 'bar',
		data: {
			labels: ['Pembukaan', 'Tengah', 'Akhir'],
			datasets: [
				{
					label: 'Javokhir Sindarov',
					data: sindarov
						? [
								sindarov.phase_acpl_ply_mean.opening ?? 0,
								sindarov.phase_acpl_ply_mean.middlegame ?? 0,
								sindarov.phase_acpl_ply_mean.endgame ?? 0
							]
						: [0, 0, 0],
					backgroundColor: '#181818'
				},
				{
					label: 'Gukesh D',
					data: gukesh
						? [
								gukesh.phase_acpl_ply_mean.opening ?? 0,
								gukesh.phase_acpl_ply_mean.middlegame ?? 0,
								gukesh.phase_acpl_ply_mean.endgame ?? 0
							]
						: [0, 0, 0],
					backgroundColor: '#3B6978'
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
					ticks: { color: '#777777', font: { size: 11 } },
					grid: { color: '#EAEAEA' },
					border: { display: false }
				}
			}
		}
	}));

	let mergedPerGame = $derived.by(() => {
		if (!sindarov || !gukesh) return [];
		const gMap = new Map(gukesh.per_game.map((g) => [g.game_id, g]));
		return sindarov.per_game.map((s) => ({
			game_id: s.game_id,
			result: s.result,
			opening_name: s.opening_name,
			sindarov: s,
			gukesh: gMap.get(s.game_id) ?? null
		}));
	});
</script>

<svelte:head>
	<title>Perbandingan | FWCC2026</title>
</svelte:head>

<div class="space-y-12">
	<!-- 1. Editorial Narrative Lead -->
	<header class="space-y-2 max-w-2xl">
		<h2 class="text-2xl sm:text-3xl font-semibold tracking-tight text-[#181818] leading-tight">
			Sindarov unggul tipis di konsistensi antarbabak
		</h2>
		<p class="text-sm sm:text-base text-[#777777] leading-relaxed">
			Ringkasan {sindarov?.total_plies ?? 0} langkah Sindarov dan {gukesh?.total_plies ?? 0} langkah Gukesh dari {totalGames} babak menurut Stockfish 19.
		</p>
	</header>

	{#if sindarov && gukesh}
		<!-- 2. Big-Number Contrast Strip (Zero Cards) -->
		<dl class="grid grid-cols-2 lg:grid-cols-4 gap-8 py-8 border-y border-[#EAEAEA]">
			<div>
				<dt class="text-xs text-[#777777]">Skor akhir</dt>
				<dd class="text-3xl font-semibold text-[#181818] tabular-nums mt-2">
					{formatDecimalId(scores.sindarovFinal)} – <span class="text-[#3B6978]">{formatDecimalId(scores.gukeshFinal)}</span>
				</dd>
				<dd class="text-xs text-[#777777] mt-1">Sindarov vs Gukesh D</dd>
			</div>

			<div class="lg:border-l lg:border-[#EAEAEA] lg:pl-8">
				<dt class="text-xs text-[#777777] inline-flex items-center gap-1">
					<span>Estimasi akurasi</span>
					<InfoTip
						label="Penjelasan estimasi akurasi FWCC2026"
						text="Dihitung dari rata-rata penurunan peluang menang tiap langkah menurut Stockfish 19. Tidak setara langsung dengan angka Chess.com atau Lichess."
					/>
				</dt>
				<dd class="text-3xl font-semibold text-[#181818] tabular-nums mt-2">
					{formatDecimalId(sindarov.overall_accuracy_est, 1)}%
					<span class="text-lg font-normal text-[#777777]">vs {formatDecimalId(gukesh.overall_accuracy_est, 1)}%</span>
				</dd>
				<dd class="text-xs text-[#777777] mt-1 tabular-nums">
					Best+Excellent: {formatDecimalId(sindarov.best_or_excellent_pct, 1)}% vs {formatDecimalId(gukesh.best_or_excellent_pct, 1)}%
				</dd>
			</div>

			<div class="lg:border-l lg:border-[#EAEAEA] lg:pl-8">
				<dt class="text-xs text-[#777777] inline-flex items-center gap-1">
					<span>Rata-rata kehilangan (ACPL)</span>
					<InfoTip
						label="Penjelasan ACPL"
						text="Satuan perseratus bidak (100 cp = 1 bidak). Makin kecil nilainya, makin dekat langkah dengan pilihan Stockfish 19."
					/>
				</dt>
				<dd class="text-3xl font-semibold text-[#181818] tabular-nums mt-2">
					{formatDecimalId(sindarov.acpl_weighted_per_ply, 1)}
					<span class="text-lg font-normal text-[#777777]">vs {formatDecimalId(gukesh.acpl_weighted_per_ply, 1)}</span>
				</dd>
				<dd class="text-xs text-[#777777] mt-1">Satuan perseratus bidak</dd>
			</div>

			<div class="lg:border-l lg:border-[#EAEAEA] lg:pl-8">
				<dt class="text-xs text-[#777777]">Kesalahan fatal (Blunder)</dt>
				<dd class="text-3xl font-semibold text-[#181818] tabular-nums mt-2">
					{sindarov.blunder_count} – <span class="text-[#B4232F]">{gukesh.blunder_count}</span>
				</dd>
				<dd class="text-xs text-[#777777] mt-1 tabular-nums">
					Simpangan ±{formatDecimalId(sindarov.acpl_std_dev, 1)} vs ±{formatDecimalId(gukesh.acpl_std_dev, 1)}
				</dd>
			</div>
		</dl>

		<!-- 3. Two Purposeful Charts on Clean Secondary Surface -->
		<section class="grid grid-cols-1 lg:grid-cols-12 gap-8">
			<div class="lg:col-span-7 rounded-xl border border-[#EAEAE7] bg-[#FAF9F7] p-6 sm:p-7 space-y-4">
				<div class="space-y-1">
					<h3 class="text-base font-semibold text-[#181818] leading-snug">
						Kehilangan nilai tiap babak (ACPL)
					</h3>
					<p class="text-xs text-[#777777]">
						Rata-rata kehilangan nilai per langkah di tiap babak menurut Stockfish 19.
					</p>
				</div>
				<ChartBox
					config={acplTrendConfig}
					height={240}
					ariaLabel="Grafik garis perbandingan kehilangan nilai posisi Sindarov dan Gukesh D dari Babak 1 sampai 13"
				/>
			</div>

			<div class="lg:col-span-5 rounded-xl border border-[#EAEAE7] bg-[#FAF9F7] p-6 sm:p-7 space-y-4">
				<div class="space-y-1">
					<h3 class="text-base font-semibold text-[#181818] leading-snug">
						Perbandingan di pembukaan, tengah, dan akhir
					</h3>
					<p class="text-xs text-[#777777] tabular-nums inline-flex items-center gap-1">
						<span>Rata-rata berbobot per langkah ({sindarov.phase_plies.opening}/{sindarov.phase_plies.middlegame}/{sindarov.phase_plies.endgame} langkah).</span>
						<InfoTip
							label="Penjelasan rata-rata berbobot per langkah"
							text="Setiap langkah di tiap fase dihitung rata-rata langsungnya, bukan rata-rata per babak."
						/>
					</p>
				</div>
				<ChartBox
					config={phaseChartConfig}
					height={240}
					ariaLabel="Grafik batang rata-rata kehilangan keunggulan berdasarkan fase permainan"
				/>
			</div>
		</section>

		<!-- 4. Two-Layer Move Quality Tables -->
		<section class="pt-4 space-y-6">
			<div class="space-y-1">
				<h3 class="text-lg font-semibold text-[#181818]">
					Distribusi Kualitas Langkah ({sindarov.total_plies} Langkah)
				</h3>
				<p class="text-xs text-[#777777]">
					Enam kategori utama mencakup seluruh langkah, sedangkan empat label khusus menandai momen menonjol.
				</p>
			</div>

			<div class="grid grid-cols-1 lg:grid-cols-2 gap-10">
				<div class="rounded-xl border border-[#EAEAE7] bg-[#FFFFFF] p-5">
					<p class="text-xs font-semibold text-[#181818] pb-2.5 border-b border-[#EAEAEA]">
						Kualitas langkah
					</p>
					<table class="w-full text-left text-xs sm:text-sm">
						<thead class="text-xs text-[#777777] border-b border-[#EAEAEA]">
							<tr>
								<th class="py-2 pr-3 font-medium">Kategori</th>
								<th class="py-2 px-3 text-right font-medium">Sindarov</th>
								<th class="py-2 pl-3 text-right font-medium">Gukesh D</th>
							</tr>
						</thead>
						<tbody class="divide-y divide-[#EAEAEA]">
							{#each PRIMARY_KEYS as key (key)}
								{@const meta = getCategoryMeta(key)}
								{@const sBucket = sindarov.primary_distribution[key]}
								{@const gBucket = gukesh.primary_distribution[key]}
								<tr>
									<td class="py-2.5 pr-3 text-[#181818]">
										<div class="flex items-center gap-2.5">
											<CategoryIcon category={key} size="sm" />
											<span>{meta.labelId}</span>
										</div>
									</td>
									<td class="py-2.5 px-3 text-right tabular-nums text-[#181818]">
										{sBucket?.count ?? 0}
										<span class="text-[#777777]">({formatDecimalId(sBucket?.pct ?? 0, 1)}%)</span>
									</td>
									<td class="py-2.5 pl-3 text-right tabular-nums text-[#181818]">
										{gBucket?.count ?? 0}
										<span class="text-[#777777]">({formatDecimalId(gBucket?.pct ?? 0, 1)}%)</span>
									</td>
								</tr>
							{/each}
						</tbody>
					</table>
				</div>

				<div class="rounded-xl border border-[#EAEAE7] bg-[#FFFFFF] p-5">
					<p class="text-xs font-semibold text-[#181818] pb-2.5 border-b border-[#EAEAEA]">
						Momen khusus
					</p>
					<table class="w-full text-left text-xs sm:text-sm">
						<thead class="text-xs text-[#777777] border-b border-[#EAEAEA]">
							<tr>
								<th class="py-2 pr-3 font-medium">Label</th>
								<th class="py-2 px-3 text-right font-medium">Sindarov</th>
								<th class="py-2 pl-3 text-right font-medium">Gukesh D</th>
							</tr>
						</thead>
						<tbody class="divide-y divide-[#EAEAEA]">
							{#each CONTEXTUAL_KEYS as key (key)}
								{@const meta = getCategoryMeta(key)}
								{@const sBucket = sindarov.contextual_distribution[key]}
								{@const gBucket = gukesh.contextual_distribution[key]}
								<tr>
									<td class="py-2.5 pr-3 text-[#181818]">
										<div class="flex items-center gap-2.5">
											<CategoryIcon category={key} size="sm" />
											<span>{meta.labelId}</span>
										</div>
									</td>
									<td class="py-2.5 px-3 text-right tabular-nums text-[#181818]">
										{sBucket?.count ?? 0}
										<span class="text-[#777777]">({formatDecimalId(sBucket?.pct ?? 0, 1)}%)</span>
									</td>
									<td class="py-2.5 pl-3 text-right tabular-nums text-[#181818]">
										{gBucket?.count ?? 0}
										<span class="text-[#777777]">({formatDecimalId(gBucket?.pct ?? 0, 1)}%)</span>
									</td>
								</tr>
							{/each}
						</tbody>
					</table>
				</div>
			</div>
		</section>

		<!-- 5. Optional Collapsible Per-Game Detail -->
		<details class="border-y border-[#EAEAEA] group">
			<summary
				class="py-4 flex items-center justify-between gap-3 text-sm font-medium text-[#181818] list-none select-none hover:text-[#B4232F]"
			>
				<span>Lihat rincian perbandingan per babak ({totalGames} pertandingan)</span>
				<ChevronDown
					class="w-4 h-4 text-[#777777] transition-transform group-open:rotate-180"
					aria-hidden={true}
				/>
			</summary>

			<div class="border-t border-[#EAEAEA] overflow-x-auto pb-4">
				<table class="w-full text-left text-xs sm:text-sm">
					<thead class="border-b border-[#EAEAEA] text-xs text-[#777777]">
						<tr>
							<th class="py-3 pr-4 font-medium">Babak</th>
							<th class="py-3 px-4 font-medium">Hasil</th>
							<th class="py-3 px-4 font-medium">Pembukaan</th>
							<th class="py-3 px-4 font-medium text-right">Sindarov (K/B)</th>
							<th class="py-3 px-4 font-medium text-right">Gukesh D (K/B)</th>
							<th class="py-3 pl-4 font-medium text-right">Tinjau</th>
						</tr>
					</thead>
					<tbody class="divide-y divide-[#EAEAEA]">
						{#each mergedPerGame as row (row.game_id)}
							<tr class="hover:bg-[#F8F8F7]">
								<td class="py-3 pr-4 font-medium text-[#181818] whitespace-nowrap">
									Babak {row.game_id}
								</td>
								<td class="py-3 px-4 font-mono text-xs text-[#181818] whitespace-nowrap">
									{row.result}
								</td>
								<td class="py-3 px-4 text-xs text-[#777777]">{row.opening_name || '-'}</td>
								<td class="py-3 px-4 text-right font-mono tabular-nums text-[#181818] whitespace-nowrap">
									{formatDecimalId(row.sindarov.acpl, 1)}
									<span class="text-[#777777]">
										({row.sindarov.mistake_count}/{row.sindarov.blunder_count})
									</span>
								</td>
								<td class="py-3 px-4 text-right font-mono tabular-nums text-[#181818] whitespace-nowrap">
									{row.gukesh ? formatDecimalId(row.gukesh.acpl, 1) : '-'}
									{#if row.gukesh}
										<span class="text-[#777777]">
											({row.gukesh.mistake_count}/{row.gukesh.blunder_count})
										</span>
									{/if}
								</td>
								<td class="py-3 pl-4 text-right whitespace-nowrap">
									<a href={`/review/${row.game_id}`} class="text-xs font-medium text-[#B4232F] hover:underline">
										Buka &rarr;
									</a>
								</td>
							</tr>
						{/each}
					</tbody>
				</table>
			</div>
		</details>

		<p class="text-xs text-[#777777] pt-4 border-t border-[#EAEAEA]">
			Catatan sampel: {totalGames} pertandingan terlalu sedikit untuk menyimpulkan kekuatan jangka panjang pemain secara umum.
		</p>
	{/if}
</div>
