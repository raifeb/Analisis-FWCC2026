<script lang="ts">
	import type { ChartConfiguration } from 'chart.js';
	import { formatDecimalId } from '$lib/format';
	import {
		computeAgeAtDate,
		computeCumulativeScores,
		computeResultCounts,
		getDecisiveReviewHref,
		normalizeWinner
	} from '$lib/gameMetrics';
	import { MATCH_PLAYERS } from '$lib/players';
	import type { OverviewResponse } from '$lib/types';
	import ChartBox from '$lib/components/ChartBox.svelte';
	import CountryFlag from '$lib/components/CountryFlag.svelte';
	import FaqModalSection from '$lib/components/FaqModalSection.svelte';
	import InfoTip from '$lib/components/InfoTip.svelte';
	import MoveQualitySection from '$lib/components/MoveQualitySection.svelte';
	import PhotoSlot, { type MediaAsset } from '$lib/components/PhotoSlot.svelte';
	import StaticFenBoard from '$lib/components/StaticFenBoard.svelte';

	interface EditorialStory {
		game_id: number;
		ply: number;
		score_after_round: string;
		winner_label: string;
		title: string;
		sentences: string[];
		diagram: {
			fen: string;
			orientation: 'white' | 'black';
			highlight_from: string;
			highlight_to: string;
			move_label: string;
			caption: string;
		};
		photo_slot_id: string;
		review_link: string;
		news_links: Array<{ label: string; url: string }>;
	}

	interface AgeNarrativeCard {
		id: string;
		player_id: string;
		headline: string;
		text: string;
		source_label: string;
		source_url: string;
		secondary_source_label?: string;
		secondary_source_url?: string;
	}

	interface EditorialData {
		hero: {
			kicker: string;
			headline: string;
			summary: string;
		};
		age_narrative?: {
			title: string;
			cards: AgeNarrativeCard[];
		};
		decisive_stories: EditorialStory[];
	}

	let {
		data: pageData
	}: {
		data: {
			overview: OverviewResponse;
			editorial: EditorialData;
			assets: Record<string, MediaAsset>;
		};
	} = $props();

	let data = $derived(pageData.overview);
	let editorial = $derived(pageData.editorial);
	let assets = $derived(pageData.assets);

	let sindarov = $derived(data.players['Javokhir Sindarov'] ?? null);
	let gukesh = $derived(data.players['Gukesh D'] ?? null);

	let counts = $derived(computeResultCounts(data.games));
	let cumulativeSeries = $derived(computeCumulativeScores(data.games));
	let decisiveHref = $derived(
		getDecisiveReviewHref(data.insights.decisive_games, data.insights.top_critical_moments)
	);

	let bestOrExcellentOfTen = $derived.by(() => {
		if (data.kpis.total_plies === 0) return '0';
		return String(Math.round((data.kpis.total_best_or_excellent / data.kpis.total_plies) * 10));
	});

	let playerElos = $derived.by(() => {
		const g1 = data.games[0];
		if (!g1) return { sindarov: 2782, gukesh: 2710 };
		const sIsWhite = g1.white_player.includes('Sindarov');
		return {
			sindarov: (sIsWhite ? g1.white_elo : g1.black_elo) ?? 2782,
			gukesh: (sIsWhite ? g1.black_elo : g1.white_elo) ?? 2710
		};
	});

	let orderedGames = $derived([...data.games].sort((a, b) => Number(a.game_id) - Number(b.game_id)));
	let sindarovProfile = $derived(MATCH_PLAYERS.find((p) => p.id === 'sindarov')!);
	let gukeshProfile = $derived(MATCH_PLAYERS.find((p) => p.id === 'gukesh')!);
	let sindarovAges = $derived.by(() => {
		const start = orderedGames[0]?.game_date;
		const end = orderedGames[orderedGames.length - 1]?.game_date;
		if (!start || !end) return { start: null, end: null };
		return {
			start: computeAgeAtDate(sindarovProfile.birthDate, start),
			end: computeAgeAtDate(sindarovProfile.birthDate, end)
		};
	});
	let gukeshAges = $derived.by(() => {
		const start = orderedGames[0]?.game_date;
		const end = orderedGames[orderedGames.length - 1]?.game_date;
		if (!start || !end) return { start: null, end: null };
		return {
			start: computeAgeAtDate(gukeshProfile.birthDate, start),
			end: computeAgeAtDate(gukeshProfile.birthDate, end)
		};
	});

	let scoreChartConfig = $derived<ChartConfiguration<'line', number[], string>>({
		type: 'line',
		data: {
			labels: cumulativeSeries.labels,
			datasets: [
				{
					label: 'Javokhir Sindarov',
					data: cumulativeSeries.sindarov,
					borderColor: '#181818',
					backgroundColor: '#181818',
					borderWidth: 2,
					pointRadius: 3,
					pointHoverRadius: 5,
					tension: 0
				},
				{
					label: 'Gukesh D',
					data: cumulativeSeries.gukesh,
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
						title: (items) => `Babak ${items[0]?.label.replace('B', '') || ''}`,
						label: (item) => `${item.dataset.label}: ${formatDecimalId(Number(item.parsed.y))}`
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
					min: 0,
					max: 8,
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
	});

	let topFindings = $derived(data.insights.key_findings.slice(0, 3));
	let brilliantCount = $derived(
		data.insights.move_quality_overview.contextual_categories.find((c) => c.key === 'Brilliant')
			?.count ?? 0
	);
</script>

<svelte:head>
	<title>Ringkasan | FWCC2026</title>
</svelte:head>

<div class="space-y-14">
	<!-- 1. Sports Magazine Hero: 16:9 Photo Slot + Big Score + Narrative Lead -->
	<section class="space-y-10">
		<div class="grid grid-cols-1 lg:grid-cols-12 gap-8 lg:gap-10 items-start">
			<div class="lg:col-span-6 space-y-5">
				<p class="text-xs font-medium uppercase tracking-wider text-[#777777]">
					{editorial.hero.kicker}
				</p>

				<div class="flex items-baseline gap-4 pb-4 border-b border-[#EAEAEA] tabular-nums">
					<div class="flex items-baseline gap-2.5">
						<span class="text-sm font-medium text-[#181818]">Sindarov</span>
						<span class="text-4xl sm:text-5xl font-semibold tracking-tight text-[#181818]">
							{formatDecimalId(cumulativeSeries.sindarovFinal)}
						</span>
					</div>
					<span class="text-2xl text-[#777777]">–</span>
					<div class="flex items-baseline gap-2.5">
						<span class="text-4xl sm:text-5xl font-semibold tracking-tight text-[#3B6978]">
							{formatDecimalId(cumulativeSeries.gukeshFinal)}
						</span>
						<span class="text-sm font-medium text-[#3B6978]">Gukesh D</span>
					</div>
				</div>

				<h2 class="text-2xl sm:text-3xl font-semibold tracking-tight text-[#181818] leading-[1.2]">
					{editorial.hero.headline}
				</h2>

				<p class="text-sm sm:text-base text-[#777777] leading-relaxed">
					{editorial.hero.summary}
				</p>

				<div class="flex flex-wrap items-center gap-3 pt-1">
					<a
						href={decisiveHref}
						class="inline-flex items-center px-4 min-h-[42px] rounded-lg bg-[#181818] text-[#FFFFFF] text-sm font-medium hover:bg-[#B4232F] transition-colors"
					>
						Tinjau Babak 12 &rarr;
					</a>
					<a
						href="/pertandingan"
						class="inline-flex items-center px-4 min-h-[42px] rounded-lg border border-[#E5E5E2] bg-[#FFFFFF] text-sm font-medium text-[#181818] hover:border-[#181818] transition-colors"
					>
						Daftar {counts.total} Pertandingan
					</a>
				</div>
			</div>

			<div class="lg:col-span-6">
				{#if assets['hero-match']}
					<PhotoSlot asset={assets['hero-match']} />
				{/if}
			</div>
		</div>

		<!-- 2. Two Player Portraits (4:5) + KPI Strip -->
		<div class="grid grid-cols-1 md:grid-cols-2 gap-8 pt-8 border-t border-[#EAEAEA]">
			<article class="flex items-start gap-5">
				<div class="w-24 sm:w-28 shrink-0">
					{#if assets['player-sindarov']}
						<PhotoSlot asset={assets['player-sindarov']} compact={true} />
					{/if}
				</div>
				<div class="min-w-0 space-y-1.5">
					<div class="flex items-center gap-2">
						<CountryFlag code="UZB" label="Uzbekistan" />
						<span class="text-xs text-[#777777] tabular-nums">GM · Elo {playerElos.sindarov}</span>
					</div>
					<h3 class="text-lg font-semibold text-[#181818]">Javokhir Sindarov</h3>
					<p class="text-sm text-[#777777]">
						Juara Dunia ke-19 · {counts.sindarovWins} menang, {counts.draws} remis, {counts.gukeshWins} kalah{sindarovAges.start !== null ? ` · Usia ${sindarovAges.start}–${sindarovAges.end} thn` : ''}.
					</p>
					<a href="/pemain" class="inline-block text-xs font-medium text-[#181818] hover:text-[#B4232F] pt-0.5">
						Profil pemain &rarr;
					</a>
				</div>
			</article>

			<article class="flex items-start gap-5">
				<div class="w-24 sm:w-28 shrink-0">
					{#if assets['player-gukesh']}
						<PhotoSlot asset={assets['player-gukesh']} compact={true} />
					{/if}
				</div>
				<div class="min-w-0 space-y-1.5">
					<div class="flex items-center gap-2">
						<CountryFlag code="IND" label="India" />
						<span class="text-xs text-[#777777] tabular-nums">GM · Elo {playerElos.gukesh}</span>
					</div>
					<h3 class="text-lg font-semibold text-[#181818]">Dommaraju Gukesh</h3>
					<p class="text-sm text-[#777777]">
						Juara Bertahan · {counts.gukeshWins} menang, {counts.draws} remis, {counts.sindarovWins} kalah{gukeshAges.start !== null ? ` · Usia ${gukeshAges.start} thn` : ''}.
					</p>
					<a href="/pemain" class="inline-block text-xs font-medium text-[#181818] hover:text-[#B4232F] pt-0.5">
						Profil pemain &rarr;
					</a>
				</div>
			</article>
		</div>

		{#if editorial.age_narrative}
			<div class="pt-6 border-t border-[#EAEAEA] space-y-4">
				<h3 class="text-sm font-semibold text-[#181818]">
					{editorial.age_narrative.title}
				</h3>
				<div class="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
					{#each editorial.age_narrative.cards as card (card.id)}
						<article class="rounded-xl border border-[#EAEAE7] bg-[#FAF9F7] p-4 flex flex-col justify-between gap-2.5">
							<div class="space-y-1">
								<h4 class="text-xs font-semibold text-[#181818] leading-snug">
									{card.headline}
								</h4>
								<p class="text-xs text-[#777777] leading-relaxed">
									{card.text}
								</p>
							</div>
							<div class="flex flex-wrap gap-2 text-[11px]">
								<a
									href={card.source_url}
									target="_blank"
									rel="noopener noreferrer"
									class="text-[#B4232F] hover:underline"
								>
									{card.source_label} &nearr;
								</a>
								{#if card.secondary_source_url && card.secondary_source_label}
									<a
										href={card.secondary_source_url}
										target="_blank"
										rel="noopener noreferrer"
										class="text-[#B4232F] hover:underline"
									>
										{card.secondary_source_label} &nearr;
									</a>
								{/if}
							</div>
						</article>
					{/each}
				</div>
			</div>
		{/if}

		{#if sindarov && gukesh}
			<dl class="grid grid-cols-2 lg:grid-cols-4 gap-8 py-8 border-y border-[#EAEAEA]">
				<div>
					<dt class="text-xs text-[#777777]">Skor akhir</dt>
					<dd class="text-3xl sm:text-4xl font-semibold tracking-tight text-[#181818] tabular-nums mt-2">
						{formatDecimalId(cumulativeSeries.sindarovFinal)} – {formatDecimalId(cumulativeSeries.gukeshFinal)}
					</dd>
					<dd class="text-xs text-[#777777] mt-1.5">
						{counts.sindarovWins} menang Sindarov, {counts.gukeshWins} menang Gukesh
					</dd>
				</div>

				<div class="lg:border-l lg:border-[#EAEAEA] lg:pl-8">
					<dt class="text-xs text-[#777777]">Remis</dt>
					<dd class="text-3xl sm:text-4xl font-semibold tracking-tight text-[#181818] tabular-nums mt-2">
						{counts.draws} dari {data.kpis.total_games}
					</dd>
					<dd class="text-xs text-[#777777] mt-1.5">
						Pemenang lahir di Babak {data.insights.decisive_games.join(', ')}
					</dd>
				</div>

				<div class="lg:border-l lg:border-[#EAEAEA] lg:pl-8">
					<dt class="text-xs text-[#777777] inline-flex items-center gap-1">
						<span>Pilihan terbaik atau nyaris</span>
						<InfoTip
							label="Penjelasan pilihan terbaik atau nyaris"
							text="Gabungan kategori Best dan Excellent menurut Stockfish 19 dari seluruh 1.128 langkah."
						/>
					</dt>
					<dd class="text-3xl sm:text-4xl font-semibold tracking-tight text-[#181818] tabular-nums mt-2">
						{bestOrExcellentOfTen} dari 10 langkah
					</dd>
					<dd class="text-xs text-[#777777] mt-1.5 tabular-nums">
						{data.kpis.total_best_or_excellent.toLocaleString('id-ID')} dari {data.kpis.total_plies.toLocaleString('id-ID')} langkah
					</dd>
				</div>

				<div class="lg:border-l lg:border-[#EAEAEA] lg:pl-8">
					<dt class="text-xs text-[#777777]">Kesalahan fatal (Blunder)</dt>
					<dd class="text-3xl sm:text-4xl font-semibold tracking-tight text-[#B4232F] tabular-nums mt-2">
						{sindarov.blunder_count} vs {gukesh.blunder_count}
					</dd>
					<dd class="text-xs text-[#777777] mt-1.5">
						Sindarov vs Gukesh
					</dd>
				</div>
			</dl>
		{/if}
	</section>

	<!-- 3. 13-Round Timeline Strip + Cumulative Score Chart -->
	<section class="bg-[#F8F8F7] p-6 sm:p-8 space-y-6">
		<div class="flex flex-col sm:flex-row sm:items-end justify-between gap-3">
			<div class="space-y-1 max-w-2xl">
				<h3 class="text-lg font-semibold tracking-tight text-[#181818]">
					Imbang empat babak, lalu Sindarov menjauh
				</h3>
				<p class="text-xs text-[#777777]">
					Alur hasil {counts.total} babak di Fondation Martin Bodmer, Cologny, dekat Jenewa (menang = 1 poin, remis = 0,5 poin).
				</p>
			</div>
			<a href="/perbandingan" class="text-xs font-medium text-[#B4232F] hover:underline shrink-0">
				Bandingkan pemain &rarr;
			</a>
		</div>

		<!-- Strip 13 Babak (Klik untuk langsung ke papan review babak tersebut) -->
		<div class="space-y-2.5">
			<nav class="grid grid-cols-7 sm:grid-cols-[repeat(13,minmax(0,1fr))] gap-1.5" aria-label="Strip hasil 13 babak">
				{#each orderedGames as g (g.game_id)}
					{@const winner = normalizeWinner(g)}
					{@const isDecisive = winner !== 'draw'}
					{@const sAge = computeAgeAtDate(sindarovProfile.birthDate, g.game_date)}
					{@const gAge = computeAgeAtDate(gukeshProfile.birthDate, g.game_date)}
					<a
						href={`/review/${g.game_id}`}
						title={`Babak ${g.game_id} (${g.game_date}): ${g.result} · Sindarov ${sAge} thn vs Gukesh ${gAge} thn`}
						class={`relative px-1.5 py-2 rounded-lg border text-center transition-colors ${
							winner === 'sindarov'
								? 'bg-[#181818] text-[#FFFFFF] border-[#181818] hover:opacity-90'
								: winner === 'gukesh'
									? 'bg-[#3B6978] text-[#FFFFFF] border-[#3B6978] hover:opacity-90'
									: 'bg-[#FFFFFF] text-[#181818] border-[#E5E5E2] hover:border-[#181818]'
						}`}
					>
						{#if isDecisive}
							<span
								class="absolute top-1 right-1 w-1.5 h-1.5 rounded-full bg-[#B4232F]"
								aria-hidden="true"
							></span>
						{/if}
						<span class="block text-[10px] opacity-80 tabular-nums">B{g.game_id}</span>
						<span class="block font-mono text-xs font-semibold mt-0.5">
							{winner === 'sindarov' ? 'JS' : winner === 'gukesh' ? 'GD' : '½'}
						</span>
					</a>
				{/each}
			</nav>

			<div class="flex flex-wrap items-center gap-x-5 gap-y-1 text-[11px] text-[#777777]">
				<span class="inline-flex items-center gap-1.5">
					<span class="w-2.5 h-2.5 bg-[#181818] inline-block" aria-hidden="true"></span>
					<span>JS: Sindarov menang</span>
				</span>
				<span class="inline-flex items-center gap-1.5">
					<span class="w-2.5 h-2.5 bg-[#3B6978] inline-block" aria-hidden="true"></span>
					<span>GD: Gukesh menang</span>
				</span>
				<span class="inline-flex items-center gap-1.5">
					<span class="w-2.5 h-2.5 bg-[#FFFFFF] border border-[#EAEAEA] inline-block" aria-hidden="true"></span>
					<span>½: Remis</span>
				</span>
				<span class="inline-flex items-center gap-1.5">
					<span class="w-2 h-2 rounded-full bg-[#B4232F] inline-block" aria-hidden="true"></span>
					<span>Titik merah: babak penentu hasil menang-kalah</span>
				</span>
			</div>
		</div>

		<div class="rounded-xl border border-[#EAEAE7] bg-[#FAF9F7] p-5 sm:p-6">
			<ChartBox
				config={scoreChartConfig}
				height={250}
				ariaLabel="Grafik perkembangan skor kumulatif Javokhir Sindarov dan Dommaraju Gukesh pada Babak 1 hingga Babak 13"
			/>
		</div>
	</section>

	<!-- 4. Magazine Feature Stories: Babak 5, 6, 11, 12 -->
	<section aria-labelledby="cerita-babak-heading" class="space-y-8 pt-2">
		<div class="space-y-1 max-w-2xl">
			<h3 id="cerita-babak-heading" class="text-xl font-semibold tracking-tight text-[#181818]">
				Empat Babak yang Mengubah Papan Skor
			</h3>
			<p class="text-sm text-[#777777]">
				Ringkasan Babak 5, 6, 11, dan 12 beserta diagram posisi kunci.
			</p>
		</div>

		<div class="grid grid-cols-1 lg:grid-cols-2 gap-10 border-t border-[#EAEAEA] pt-8">
			{#each editorial.decisive_stories as story (story.game_id)}
				{@const storyAsset = assets[story.photo_slot_id]}
				<article class="space-y-5 pb-8 border-b border-[#EAEAEA]">
					{#if storyAsset?.src}
						<PhotoSlot asset={storyAsset} />
					{/if}

					<div class="space-y-2">
						<div class="flex flex-wrap items-center gap-2 text-xs">
							<span class="font-semibold text-[#B4232F] tabular-nums">{story.score_after_round}</span>
							<span class="text-[#777777]">· {story.winner_label}</span>
						</div>
						<h4 class="text-lg font-semibold text-[#181818] leading-snug">
							{story.title}
						</h4>
					</div>

					<div class="space-y-2 text-sm text-[#777777] leading-relaxed">
						{#each story.sentences as sentence}
							<p>{sentence}</p>
						{/each}
					</div>

					<div class="pt-2 flex flex-col sm:flex-row sm:items-end justify-between gap-5">
						<StaticFenBoard
							fen={story.diagram.fen}
							orientation={story.diagram.orientation}
							highlightFrom={story.diagram.highlight_from}
							highlightTo={story.diagram.highlight_to}
							caption={`${story.diagram.move_label} — ${story.diagram.caption}`}
						/>

						<div class="space-y-2.5 text-xs shrink-0">
							<a
								href={story.review_link}
								class="inline-flex items-center px-4 min-h-[38px] rounded-lg bg-[#181818] text-[#FFFFFF] font-medium hover:bg-[#B4232F] transition-colors"
							>
								Buka papan Babak {story.game_id} &rarr;
							</a>

							<div class="space-y-1 pt-1">
								<span class="block text-[11px] text-[#777777]">Liputan resmi:</span>
								<div class="flex flex-wrap gap-3">
									{#each story.news_links as nl (nl.url)}
										<a
											href={nl.url}
											target="_blank"
											rel="noopener noreferrer"
											class="text-[#B4232F] hover:underline"
										>
											{nl.label} &nearr;
										</a>
									{/each}
								</div>
							</div>
						</div>
					</div>
				</article>
			{/each}
		</div>
	</section>

	<!-- 5. Three Editorial Findings -->
	<section aria-labelledby="temuan-inti-heading" class="space-y-6">
		<div class="flex items-baseline justify-between gap-2">
			<h3 id="temuan-inti-heading" class="text-xl font-semibold tracking-tight text-[#181818]">
				Temuan Utama
			</h3>
			<a href="/temuan" class="text-xs font-medium text-[#B4232F] hover:underline">
				Seluruh temuan &rarr;
			</a>
		</div>

		<div class="grid grid-cols-1 md:grid-cols-3 gap-8 md:gap-0 md:divide-x md:divide-[#EAEAEA]">
			{#each topFindings as finding, idx (finding.id)}
				<article
					class={`flex flex-col justify-between gap-4 ${
						idx === 0 ? 'md:pr-8' : idx === 1 ? 'md:px-8' : 'md:pl-8'
					}`}
				>
					<div class="space-y-2">
						<p class="text-xs font-medium text-[#B4232F] tabular-nums">
							{finding.scope_label || (finding.game_id ? `Babak ${finding.game_id}` : `${data.kpis.total_games} babak`)} · {finding.evidence_metric}
						</p>
						<h4 class="text-base font-semibold text-[#181818] leading-snug">
							{finding.title}
						</h4>
						<p class="text-sm text-[#777777] leading-relaxed">
							{finding.detail}
						</p>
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

	<!-- 6. Move Quality Distribution -->
	<MoveQualitySection summary={data.insights.move_quality_overview} players={data.players} />

	<!-- 7. Interactive Format & FAQ Module -->
	<FaqModalSection
		totalGames={counts.total}
		{brilliantCount}
		sindarovWins={counts.sindarovWins}
		gukeshWins={counts.gukeshWins}
		sindarovScore={cumulativeSeries.sindarovFinal}
	/>

	<p class="text-xs text-[#777777] pt-4 border-t border-[#EAEAEA]">
		Catatan sampel: {counts.total} pertandingan terlalu sedikit untuk menyimpulkan kekuatan pemain secara umum.
	</p>
</div>
