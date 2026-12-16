<script lang="ts">
	import { formatDecimalId, getCategoryMeta, translatePhase } from '$lib/format';
	import type { ChartConfiguration } from 'chart.js';
	import type { OverviewResponse } from '$lib/types';
	import ChartBox from '$lib/components/ChartBox.svelte';

	let { data: pageData }: { data: { overview: OverviewResponse } } = $props();
	let data = $derived(pageData.overview);

	let turbulenceChartConfig = $derived.by<ChartConfiguration<'bar', number[], string>>(() => {
		const sindarov = data.players['Javokhir Sindarov'];
		const gukesh = data.players['Gukesh D'];
		if (!sindarov || !gukesh) {
			return { type: 'bar', data: { labels: [], datasets: [] } };
		}
		const gMap = new Map(gukesh.per_game.map((g) => [g.game_id, g]));
		const labels = sindarov.per_game.map((g) => `B${g.game_id}`);
		const mistakes = sindarov.per_game.map(
			(s) => s.mistake_count + (gMap.get(s.game_id)?.mistake_count ?? 0)
		);
		const blunders = sindarov.per_game.map(
			(s) => s.blunder_count + (gMap.get(s.game_id)?.blunder_count ?? 0)
		);

		return {
			type: 'bar',
			data: {
				labels,
				datasets: [
					{
						label: 'Kesalahan',
						data: mistakes,
						backgroundColor: '#181818',
						stack: 'errors'
					},
					{
						label: 'Blunder',
						data: blunders,
						backgroundColor: '#B4232F',
						stack: 'errors'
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
						stacked: true,
						grid: { display: false },
						ticks: { color: '#777777', font: { size: 11 } },
						border: { color: '#EAEAEA' }
					},
					y: {
						stacked: true,
						beginAtZero: true,
						ticks: {
							color: '#777777',
							stepSize: 2,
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
</script>

<svelte:head>
	<title>Temuan | FWCC2026</title>
</svelte:head>

<div class="space-y-12">
	<header class="space-y-2 max-w-2xl pb-8 border-b border-[#EAEAEA]">
		<h2 class="text-2xl sm:text-3xl font-semibold tracking-tight text-[#181818] leading-tight">
			Empat babak menang-kalah memuat blunder terbesar
		</h2>
		<p class="text-sm sm:text-base text-[#777777]">
			Temuan utama dari 13 babak berdasarkan Stockfish 19.
		</p>
	</header>

	<!-- 1. Editorial 2-Column Findings Grid (Zero Boxed Cards) -->
	<section aria-labelledby="temuan-utama-heading" class="space-y-6">
		<h3 id="temuan-utama-heading" class="text-lg font-semibold text-[#181818]">
			Temuan Utama
		</h3>

		<div class="grid grid-cols-1 md:grid-cols-2 gap-x-10 gap-y-8 border-y border-[#EAEAEA] py-8">
			{#each data.insights.key_findings as finding (finding.id)}
				<article class="flex flex-col justify-between gap-3">
					<div class="space-y-1.5">
						<p class="text-xs font-medium text-[#B4232F] tabular-nums">
							{finding.scope_label || (finding.game_id ? `Babak ${finding.game_id}` : `${data.kpis.total_games} babak`)} · {finding.evidence_metric}
						</p>
						<h4 class="text-base font-semibold text-[#181818] leading-snug">
							{finding.title}
						</h4>
						<p class="text-sm text-[#777777] leading-relaxed">{finding.detail}</p>
					</div>

					<a
						href={finding.review_link}
						class="text-xs font-medium text-[#181818] hover:text-[#B4232F]"
					>
						{finding.link_label || (finding.fullmove_number ? `Periksa langkah ${finding.fullmove_number}` : 'Lihat rincian')} &rarr;
					</a>
				</article>
			{/each}
		</div>
	</section>

	<!-- 2. Focused Chart on Secondary Surface -->
	<section class="rounded-xl border border-[#EAEAE7] bg-[#FAF9F7] p-6 sm:p-8 space-y-4">
		<div class="space-y-1 max-w-2xl">
			<h3 class="text-base sm:text-lg font-semibold text-[#181818]">
				Kesalahan dan blunder per babak
			</h3>
			<p class="text-xs text-[#777777]">
				Total kesalahan dan blunder kedua pemain menurut Stockfish 19.
			</p>
		</div>
		<ChartBox
			config={turbulenceChartConfig}
			height={250}
			ariaLabel="Grafik tumpukan jumlah kesalahan dan blunder pada Babak 1 sampai Babak 13"
		/>
	</section>

	<!-- 3. Curated Top 8 Critical Moments (Ruled Swiss List) -->
	<section aria-labelledby="momen-kritis-heading" class="space-y-4">
		<div class="space-y-1">
			<h3 id="momen-kritis-heading" class="text-lg font-semibold text-[#181818]">
				Delapan Perubahan Nilai Terbesar
			</h3>
			<p class="text-xs text-[#777777]">
				Langkah dengan perubahan evaluasi Stockfish 19 paling tajam.
			</p>
		</div>

		<div class="border-y border-[#EAEAEA] divide-y divide-[#EAEAEA]">
			{#each data.insights.top_critical_moments.slice(0, 8) as cm (`${cm.game_id}-${cm.ply}`)}
				{@const meta = getCategoryMeta(cm.primary_classification)}
				<div
					class="py-4 flex flex-col sm:flex-row sm:items-center justify-between gap-4 hover:bg-[#FAF9F7] px-3 -mx-3 rounded-lg transition-colors"
				>
					<div class="space-y-1 min-w-0">
						<div class="flex flex-wrap items-center gap-2 text-xs">
							<span class="font-semibold text-[#181818] tabular-nums">
								Babak {cm.game_id} · Langkah {cm.fullmove_number} ({cm.color === 'white' ? 'Putih' : 'Hitam'})
							</span>
							<span class="text-[#777777]">· {cm.player}</span>
							<span class="text-[#777777]">· {translatePhase(cm.game_phase)}</span>
							<span
								class={`text-[11px] font-medium ${
									cm.primary_classification === 'Blunder' ? 'text-[#B4232F]' : 'text-[#777777]'
								}`}
							>
								· {meta.labelId}
							</span>
						</div>

						<p class="text-sm text-[#777777] leading-relaxed">
							{cm.move_explanation}
						</p>
					</div>

					<a
						href={`/review/${cm.game_id}?ply=${cm.ply}`}
						class="text-xs font-medium text-[#B4232F] hover:underline shrink-0"
					>
						Buka di papan &rarr;
					</a>
				</div>
			{/each}
		</div>
	</section>

	<p class="text-xs text-[#777777] pt-4 border-t border-[#EAEAEA]">
		Catatan sampel: {data.kpis.total_games} pertandingan terlalu sedikit untuk menarik kesimpulan sebab-akibat atau mengukur kekuatan pemain secara umum.
	</p>
</div>
