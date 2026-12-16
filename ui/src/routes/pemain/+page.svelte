<script lang="ts">
	import { formatDecimalId } from '$lib/format';
	import { computeAgeAtDate, computeCumulativeScores } from '$lib/gameMetrics';
	import { MATCH_PLAYERS } from '$lib/players';
	import CountryFlag from '$lib/components/CountryFlag.svelte';
	import PhotoSlot, { type MediaAsset } from '$lib/components/PhotoSlot.svelte';
	import type { GameSummary, PlayerComparisonEntry } from '$lib/types';

	let {
		data
	}: {
		data: {
			players: Record<string, PlayerComparisonEntry>;
			games: GameSummary[];
			assets: Record<string, MediaAsset>;
		};
	} = $props();
	let playersData = $derived(data.players);
	let scores = $derived(computeCumulativeScores(data.games));

	let orderedGames = $derived([...data.games].sort((a, b) => Number(a.game_id) - Number(b.game_id)));
	let firstGameDate = $derived(orderedGames[0]?.game_date ?? '');
	let lastGameDate = $derived(orderedGames[orderedGames.length - 1]?.game_date ?? '');

	let matchScoreByPlayer = $derived<Record<string, string>>({
		'Javokhir Sindarov': formatDecimalId(scores.sindarovFinal),
		'Gukesh D': formatDecimalId(scores.gukeshFinal)
	});
</script>

<svelte:head>
	<title>Profil Pemain | FWCC2026</title>
</svelte:head>

<div class="space-y-12">
	<header class="space-y-2 max-w-2xl pb-8 border-b border-[#EAEAEA]">
		<h2 class="text-2xl sm:text-3xl font-semibold tracking-tight text-[#181818] leading-tight">
			Dua pecatur utama Kejuaraan Dunia 2026
		</h2>
		<p class="text-sm sm:text-base text-[#777777] leading-relaxed">
			Profil singkat dan hasil {data.games.length} babak di Fondation Martin Bodmer, Cologny.
		</p>
	</header>

	<div class="grid grid-cols-1 lg:grid-cols-2 gap-12 lg:gap-0 lg:divide-x lg:divide-[#EAEAEA]">
		{#each MATCH_PLAYERS as player, idx (player.id)}
			{@const stat = playersData?.[player.displayName]}
			<article class={`flex flex-col justify-between gap-8 ${idx === 0 ? 'lg:pr-10' : 'lg:pl-10'}`}>
				<div class="space-y-7">
					<!-- Portrait Block (4:5) + Identity -->
					<div class="flex items-start gap-5">
						<div class="w-24 sm:w-28 shrink-0">
							{#if data.assets[player.id === 'sindarov' ? 'player-sindarov' : 'player-gukesh']}
								<PhotoSlot
									asset={data.assets[player.id === 'sindarov' ? 'player-sindarov' : 'player-gukesh']}
									compact={true}
								/>
							{/if}
						</div>

						<div class="min-w-0 space-y-1.5">
							<p class="text-xs font-medium text-[#181818]">{player.roleInMatch}</p>
							<h3 class="text-xl font-semibold text-[#181818] leading-tight">{player.fullName}</h3>
							<div class="flex items-center gap-2 text-xs text-[#777777]">
								<CountryFlag
									code={player.federationCode === 'IND' ? 'IND' : 'UZB'}
									label={player.federation}
								/>
								<span class="tabular-nums">GM · Elo {player.id === 'sindarov' ? 2782 : 2710}</span>
							</div>
						</div>
					</div>

					<!-- Ruled Biographical Facts -->
					<dl class="divide-y divide-[#EAEAEA] border-y border-[#EAEAEA] text-sm">
						<div class="py-2.5 flex flex-col sm:flex-row sm:justify-between gap-1">
							<dt class="text-xs text-[#777777]">Kota Kelahiran</dt>
							<dd class="font-medium text-[#181818] sm:text-right">{player.birthplace}</dd>
						</div>
						<div class="py-2.5 flex flex-col sm:flex-row sm:justify-between gap-1">
							<dt class="text-xs text-[#777777]">Lahir &amp; Usia</dt>
							<dd class="font-medium text-[#181818] sm:text-right tabular-nums">
								{#if firstGameDate && lastGameDate}
									{@const ageStart = computeAgeAtDate(player.birthDate, firstGameDate)}
									{@const ageEnd = computeAgeAtDate(player.birthDate, lastGameDate)}
									{player.birthDateLabel} ({ageStart === ageEnd ? `${ageStart} tahun` : `${ageStart}–${ageEnd} tahun`})
								{:else}
									{player.birthDateLabel}
								{/if}
							</dd>
						</div>
						<div class="py-2.5 flex flex-col sm:flex-row sm:justify-between gap-1">
							<dt class="text-xs text-[#777777]">Gelar</dt>
							<dd class="font-medium text-[#181818] sm:text-right">{player.title}</dd>
						</div>
						<div class="py-2.5 flex flex-col sm:flex-row sm:justify-between gap-1">
							<dt class="text-xs text-[#777777] shrink-0">Rating FIDE</dt>
							<dd class="font-medium text-[#181818] sm:text-right">{player.fideRating}</dd>
						</div>
					</dl>

					<!-- Short Bio & Career Highlights -->
					<div class="space-y-2">
						<h4 class="text-xs font-semibold uppercase tracking-wider text-[#777777]">
							Profil Singkat
						</h4>
						<p class="text-sm text-[#181818]/85 leading-relaxed">{player.shortBio}</p>
					</div>

					<div class="space-y-2">
						<h4 class="text-xs font-semibold uppercase tracking-wider text-[#777777]">
							Pencapaian Utama
						</h4>
						<ul class="space-y-1.5 text-sm text-[#181818]/85 list-disc pl-4">
							{#each player.careerHighlights as item}
								<li>{item}</li>
							{/each}
						</ul>
					</div>
				</div>

				<!-- Big-Number 13-Game Summary -->
				<div class="pt-6 border-t border-[#EAEAEA] space-y-4">
					<div class="flex items-center justify-between gap-2">
						<h4 class="text-xs font-semibold uppercase tracking-wider text-[#777777]">
							Hasil {data.games.length} Pertandingan
						</h4>
						<a href="/perbandingan" class="text-xs font-medium text-[#B4232F] hover:underline">
							Perbandingan &rarr;
						</a>
					</div>

					{#if stat}
						<dl class="grid grid-cols-3 gap-4 tabular-nums">
							<div>
								<dt class="text-[11px] text-[#777777]">Skor Akhir</dt>
								<dd class="text-2xl font-semibold text-[#181818] mt-1">
									{matchScoreByPlayer[player.displayName] ?? '-'}
								</dd>
							</div>
							<div class="border-l border-[#EAEAEA] pl-4">
								<dt class="text-[11px] text-[#777777]">Pilihan terbaik / nyaris</dt>
								<dd class="text-2xl font-semibold text-[#181818] mt-1">
									{formatDecimalId(stat.best_or_excellent_pct, 1)}%
								</dd>
							</div>
							<div class="border-l border-[#EAEAEA] pl-4">
								<dt class="text-[11px] text-[#777777]">Blunder</dt>
								<dd class="text-2xl font-semibold text-[#B4232F] mt-1">
									{stat.blunder_count}
								</dd>
							</div>
						</dl>
					{/if}

					<div class="pt-2 space-y-1 text-xs text-[#777777]">
						<p class="font-medium text-[#181818]">Sumber</p>
						<ul class="space-y-1">
							{#each player.sources as src (src.url)}
								<li>
									<a
										href={src.url}
										target="_blank"
										rel="noopener noreferrer"
										class="text-[#B4232F] hover:underline"
									>
										{src.label}
									</a>
									<span> ({src.accessedDate})</span>
								</li>
							{/each}
						</ul>
					</div>
				</div>
			</article>
		{/each}
	</div>
</div>
