<script lang="ts">
	import { Search } from 'lucide-svelte';
	import { translateTermination } from '$lib/format';
	import { computeResultCounts, matchesResultFilter } from '$lib/gameMetrics';
	import type { GameSummary } from '$lib/types';
	import StateNotice from '$lib/components/StateNotice.svelte';

	let { data }: { data: { games: GameSummary[] } } = $props();
	let games = $derived(data.games);
	let resultCounts = $derived(computeResultCounts(games));

	let resultFilter = $state<string>('all');
	let whiteFilter = $state<string>('all');
	let searchQuery = $state<string>('');
	let sortBy = $state<'game_asc' | 'moves_desc'>('game_asc');

	let filteredGames = $derived.by(() => {
		const q = searchQuery.trim().toLowerCase();
		const list = games.filter((g) => {
			if (!matchesResultFilter(g, resultFilter)) return false;
			if (whiteFilter !== 'all' && g.white_player !== whiteFilter) return false;
			if (q) {
				const haystack = [
					`babak ${g.game_id}`,
					g.white_player,
					g.black_player,
					g.eco_code || '',
					g.opening_name || '',
					g.game_date
				]
					.join(' ')
					.toLowerCase();
				if (!haystack.includes(q)) return false;
			}
			return true;
		});

		const sorted = [...list];
		if (sortBy === 'moves_desc') {
			sorted.sort((a, b) => b.total_moves - a.total_moves);
		} else {
			sorted.sort((a, b) => a.game_id - b.game_id);
		}
		return sorted;
	});

	let filterSummaryText = $derived.by(() => {
		const decisive = filteredGames.filter((g) => g.result !== '1/2-1/2').length;
		const draws = filteredGames.length - decisive;
		return `${filteredGames.length} dari ${games.length} babak (${decisive} menentukan, ${draws} remis)`;
	});

	function resetFilters() {
		resultFilter = 'all';
		whiteFilter = 'all';
		searchQuery = '';
		sortBy = 'game_asc';
	}
</script>

<svelte:head>
	<title>Pertandingan | FWCC2026</title>
</svelte:head>

<div class="space-y-8">
	<header class="space-y-2 max-w-2xl">
		<h2 class="text-2xl sm:text-3xl font-semibold tracking-tight text-[#181818]">
			Daftar {games.length} Pertandingan Klasik
		</h2>
		<p class="text-sm sm:text-base text-[#777777]">
			Catatan {games.length} babak klasik di Fondation Martin Bodmer, Cologny.
		</p>
	</header>

	<!-- Quiet Filter Strip -->
	<section
		aria-label="Filter daftar pertandingan"
		class="p-4 sm:p-5 rounded-xl border border-[#EAEAE7] bg-[#FAF9F7] grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-3"
	>
		<label class="block space-y-1">
			<span class="text-xs text-[#777777]">Cari pembukaan atau babak</span>
			<div class="relative">
				<Search
					class="w-4 h-4 text-[#777777] absolute left-3 top-1/2 -translate-y-1/2"
					aria-hidden={true}
				/>
				<input
					type="search"
					bind:value={searchQuery}
					placeholder="Sicilian, B90, Babak 6"
					class="w-full min-h-[40px] pl-9 pr-3 rounded-lg border border-[#E5E5E2] bg-[#FFFFFF] text-sm text-[#181818]"
				/>
			</div>
		</label>

		<label class="block space-y-1">
			<span class="text-xs text-[#777777]">Hasil</span>
			<select
				bind:value={resultFilter}
				class="w-full min-h-[40px] px-3 rounded-lg border border-[#E5E5E2] bg-[#FFFFFF] text-sm text-[#181818]"
			>
				<option value="all">Semua hasil ({resultCounts.total})</option>
				<option value="decisive">Menentukan ({resultCounts.decisive})</option>
				<option value="sindarov">Menang Sindarov ({resultCounts.sindarovWins})</option>
				<option value="gukesh">Menang Gukesh ({resultCounts.gukeshWins})</option>
				<option value="draw">Remis ({resultCounts.draws})</option>
			</select>
		</label>

		<label class="block space-y-1">
			<span class="text-xs text-[#777777]">Buah Putih</span>
			<select
				bind:value={whiteFilter}
				class="w-full min-h-[40px] px-3 rounded-lg border border-[#E5E5E2] bg-[#FFFFFF] text-sm text-[#181818]"
			>
				<option value="all">Kedua pemain</option>
				<option value="Gukesh D">Dommaraju Gukesh</option>
				<option value="Javokhir Sindarov">Javokhir Sindarov</option>
			</select>
		</label>

		<label class="block space-y-1">
			<span class="text-xs text-[#777777]">Urutkan</span>
			<select
				bind:value={sortBy}
				class="w-full min-h-[40px] px-3 rounded-lg border border-[#E5E5E2] bg-[#FFFFFF] text-sm text-[#181818]"
			>
				<option value="game_asc">Urutan babak (1–{games.length})</option>
				<option value="moves_desc">Langkah terbanyak</option>
			</select>
		</label>
	</section>

	{#if filteredGames.length === 0}
		<div class="space-y-4">
			<StateNotice
				kind="empty"
				title="Tidak ada babak yang cocok"
				message="Hapus kata kunci pencarian atau pilih filter lain."
			/>
			<button
				type="button"
				onclick={resetFilters}
				class="px-4 min-h-[40px] rounded-lg border border-[#181818] bg-[#FFFFFF] text-xs font-medium text-[#181818] hover:bg-[#181818] hover:text-[#FFFFFF]"
			>
				Reset filter
			</button>
		</div>
	{:else}
		<div class="space-y-3">
			<p class="text-xs text-[#777777] tabular-nums">{filterSummaryText}</p>

			<div class="rounded-xl border border-[#EAEAE7] overflow-x-auto bg-[#FFFFFF]">
				<table class="w-full text-left text-sm">
					<thead class="border-b border-[#EAEAEA] text-xs text-[#777777]">
						<tr>
							<th class="py-3 pr-4 font-medium">Babak</th>
							<th class="py-3 px-4 font-medium">Putih vs. Hitam</th>
							<th class="py-3 px-4 font-medium">Hasil</th>
							<th class="py-3 px-4 font-medium">Pembukaan</th>
							<th class="py-3 px-4 font-medium text-right">Langkah</th>
							<th class="py-3 pl-4 font-medium text-right">Analisis</th>
						</tr>
					</thead>
					<tbody class="divide-y divide-[#EAEAEA]">
						{#each filteredGames as g (g.game_id)}
							{@const isDecisive = g.result !== '1/2-1/2'}
							<tr class="hover:bg-[#F8F8F7] transition-colors">
								<td class="py-4 pr-4 whitespace-nowrap">
									<span class="font-semibold text-[#181818] tabular-nums">Babak {g.game_id}</span>
									<span class="block text-xs text-[#777777] tabular-nums mt-0.5">{g.game_date}</span>
								</td>
								<td class="py-4 px-4">
									<p class="font-medium text-[#181818]">
										{g.white_player}
										<span class="font-normal text-[#777777]">vs.</span>
										{g.black_player}
									</p>
									<p class="text-xs text-[#777777] mt-0.5">
										{translateTermination(g.termination_observed)}
									</p>
								</td>
								<td class="py-4 px-4 whitespace-nowrap">
									<span
										class={`font-mono text-xs font-semibold tabular-nums ${
											isDecisive ? 'text-[#B4232F]' : 'text-[#181818]'
										}`}
									>
										{g.result}
									</span>
									{#if isDecisive}
										<span class="block text-xs text-[#777777] mt-0.5">{g.winner}</span>
									{/if}
								</td>
								<td class="py-4 px-4">
									<span class="text-xs font-medium text-[#181818]">
										{g.opening_name || 'Tidak tercatat'}
									</span>
									{#if g.eco_code}
										<span class="block font-mono text-[11px] text-[#777777] mt-0.5">
											{g.eco_code}
										</span>
									{/if}
								</td>
								<td class="py-4 px-4 text-right font-mono tabular-nums text-[#181818] whitespace-nowrap">
									{g.total_moves}
								</td>
								<td class="py-4 pl-4 text-right whitespace-nowrap">
									<a
										href={`/review/${g.game_id}`}
										class="text-xs font-medium text-[#B4232F] hover:underline"
									>
										Buka papan &rarr;
									</a>
								</td>
							</tr>
						{/each}
					</tbody>
				</table>
			</div>
		</div>
	{/if}
</div>
