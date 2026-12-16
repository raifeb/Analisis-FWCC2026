<script lang="ts">
	import { ChevronDown, HelpCircle, X } from 'lucide-svelte';
	import { formatDecimalId } from '$lib/format';

	let {
		totalGames,
		brilliantCount,
		sindarovWins,
		gukeshWins,
		sindarovScore
	}: {
		totalGames: number;
		brilliantCount: number;
		sindarovWins: number;
		gukeshWins: number;
		sindarovScore: number;
	} = $props();

	let open = $state(false);
	let activeTab = $state<'faq' | 'format'>('faq');
	let expandedFaq = $state<number | null>(0);

	let decisiveGames = $derived(sindarovWins + gukeshWins);
	let totalDecisiveMillions = $derived((decisiveGames * 200) / 1000);
	let sharedPoolMillions = $derived(2.5 - totalDecisiveMillions);
	let eachBaseMillions = $derived(sharedPoolMillions / 2);
	let sindarovPrizeMillions = $derived((sindarovWins * 200) / 1000 + eachBaseMillions);
	let gukeshPrizeMillions = $derived((gukeshWins * 200) / 1000 + eachBaseMillions);

	const faqs = $derived([
		{
			q: 'Siapa yang bertanding di laga ini?',
			a: [
				'Juara bertahan Dommaraju Gukesh berhadapan dengan penantang Javokhir Sindarov memperebutkan gelar dunia FIDE 2026 di Jenewa.'
			]
		},
		{
			q: 'Bagaimana cara menentukan juaranya?',
			a: [
				'Menang bernilai 1 poin, remis 0,5 poin, dan kalah 0 poin.',
				'Pemain pertama yang menyentuh 7,5 poin langsung keluar sebagai juara.'
			]
		},
		{
			q: 'Apa yang dimaksud dengan remis?',
			a: [
				'Remis berarti babak berakhir imbang dan kedua pecatur berbagi setengah poin.'
			]
		},
		{
			q: 'Berapa jatah waktu berpikir pemain?',
			a: [
				'Tiap pemain mendapat 120 menit untuk 40 langkah awal.',
				'Setelah langkah ke-40, jam bertambah 30 menit plus 30 detik setiap langkah.'
			]
		},
		{
			q: 'Apa arti angka bidak dan centipawn?',
			a: [
				'Centipawn adalah seperseratus nilai satu bidak standar menurut Stockfish.',
				'Keunggulan +1,00 berarti posisi unggul sekitar satu bidak penuh.'
			]
		},
		{
			q: 'Apa yang diukur angka ACPL?',
			a: [
				'ACPL mencatat rata-rata nilai yang hilang di setiap langkah dibanding saran komputer.',
				'Makin rendah angkanya, makin dekat permainan seseorang dengan pilihan Stockfish.'
			]
		},
		{
			q: 'Apa bedanya Best dan Great?',
			a: [
				'Best berarti langkah terbaik menurut komputer pada posisi itu.',
				'Great berarti hanya ada satu langkah kuat untuk menyelamatkan posisi atau berbalik unggul.'
			]
		},
		{
			q: `Kenapa langkah Brilliant cuma ada ${brilliantCount}?`,
			a: [
				`Sepanjang ${totalGames} babak, hanya ${brilliantCount} pengorbanan materi yang benar-benar sehat saat dihitung komputer.`
			]
		}
	]);

	function handleWindowKeydown(e: KeyboardEvent) {
		if (e.key === 'Escape' && open) {
			open = false;
		}
	}
</script>

<svelte:window onkeydown={handleWindowKeydown} />

<section id="faq" aria-labelledby="faq-module-heading" class="pt-4">
	<div class="rounded-xl border border-[#EAEAE7] bg-[#FAF9F7] p-5 sm:p-6 flex flex-col sm:flex-row sm:items-center justify-between gap-4">
		<div class="space-y-1">
			<div class="flex items-center gap-2 text-xs font-medium text-[#B4232F]">
				<HelpCircle class="w-3.5 h-3.5" aria-hidden={true} />
				<span>Tanya Jawab &amp; Aturan Main</span>
			</div>
			<h3 id="faq-module-heading" class="text-base sm:text-lg font-semibold text-[#181818]">
				Bingung istilah catur atau aturan skornya?
			</h3>
			<p class="text-xs sm:text-sm text-[#777777]">
				Ringkasan format 14 babak, sistem hadiah, dan {faqs.length} tanya jawab singkat.
			</p>
		</div>

		<button
			type="button"
			onclick={() => (open = true)}
			aria-haspopup="dialog"
			aria-expanded={open}
			class="shrink-0 inline-flex items-center justify-center gap-2 px-4 min-h-[42px] rounded-lg bg-[#181818] text-[#FFFFFF] text-xs sm:text-sm font-medium hover:bg-[#B4232F] transition-colors"
		>
			<span>Lihat FAQ</span>
			<ChevronDown class="w-4 h-4" aria-hidden={true} />
		</button>
	</div>
</section>

{#if open}
	<div
		class="fixed inset-0 z-50 flex items-center justify-center p-4 sm:p-6"
		role="dialog"
		aria-modal="true"
		aria-labelledby="faq-modal-title"
	>
		<button
			type="button"
			aria-label="Tutup jendela Tanya Jawab dan Aturan"
			onclick={() => (open = false)}
			class="fixed inset-0 bg-[#181818]/40 border-0"
		></button>

		<div class="relative z-10 w-full max-w-2xl max-h-[86vh] rounded-xl bg-[#FFFFFF] border border-[#E5E5E2] shadow-lg flex flex-col overflow-hidden">
			<!-- Modal Header -->
			<div class="px-5 sm:px-6 py-4 border-b border-[#EAEAEA] flex items-center justify-between gap-4">
				<div>
					<h3 id="faq-modal-title" class="text-base sm:text-lg font-semibold text-[#181818]">
						Tanya Jawab &amp; Aturan Kejuaraan
					</h3>
					<p class="text-xs text-[#777777]">
						FIDE World Championship 2026 · Javokhir Sindarov vs Dommaraju Gukesh
					</p>
				</div>

				<button
					type="button"
					onclick={() => (open = false)}
					aria-label="Tutup jendela FAQ"
					class="inline-flex items-center justify-center min-h-[40px] min-w-[40px] rounded-lg border border-[#E5E5E2] text-[#181818] hover:border-[#181818]"
				>
					<X class="w-4 h-4" aria-hidden={true} />
				</button>
			</div>

			<!-- Tab Bar -->
			<div class="px-5 sm:px-6 py-2.5 bg-[#FAF9F7] border-b border-[#EAEAEA] flex flex-wrap gap-2">
				<button
					type="button"
					onclick={() => (activeTab = 'faq')}
					aria-pressed={activeTab === 'faq'}
					class={`px-3 min-h-[34px] rounded-lg text-xs font-medium border transition-colors ${
						activeTab === 'faq'
							? 'bg-[#181818] text-[#FFFFFF] border-[#181818]'
							: 'bg-[#FFFFFF] text-[#777777] border-[#E5E5E2] hover:text-[#181818]'
					}`}
				>
					Tanya Jawab ({faqs.length})
				</button>
				<button
					type="button"
					onclick={() => (activeTab = 'format')}
					aria-pressed={activeTab === 'format'}
					class={`px-3 min-h-[34px] rounded-lg text-xs font-medium border transition-colors ${
						activeTab === 'format'
							? 'bg-[#181818] text-[#FFFFFF] border-[#181818]'
							: 'bg-[#FFFFFF] text-[#777777] border-[#E5E5E2] hover:text-[#181818]'
					}`}
				>
					Format &amp; Hadiah
				</button>
			</div>

			<!-- Scrollable Body -->
			<div class="flex-1 overflow-y-auto p-5 sm:p-6 space-y-5">
				{#if activeTab === 'faq'}
					<div class="divide-y divide-[#EAEAEA] border-y border-[#EAEAEA]">
						{#each faqs as item, idx (item.q)}
							{@const isOpenItem = expandedFaq === idx}
							<div>
								<button
									type="button"
									onclick={() => (expandedFaq = isOpenItem ? null : idx)}
									aria-expanded={isOpenItem}
									class="w-full py-3.5 text-left flex items-center justify-between gap-3 text-sm font-medium text-[#181818] hover:text-[#B4232F]"
								>
									<span>{item.q}</span>
									<ChevronDown
										class={`w-4 h-4 shrink-0 text-[#777777] transition-transform ${
											isOpenItem ? 'rotate-180 text-[#B4232F]' : ''
										}`}
										aria-hidden={true}
									/>
								</button>
								{#if isOpenItem}
									<div class="pb-3.5 pr-6 space-y-1.5">
										{#each item.a as sentence}
											<p class="text-xs sm:text-sm text-[#777777] leading-relaxed">{sentence}</p>
										{/each}
									</div>
								{/if}
							</div>
						{/each}
					</div>
				{:else}
					<div class="space-y-5">
						<div class="rounded-xl border border-[#EAEAE7] p-4 space-y-2.5">
							<h4 class="text-sm font-semibold text-[#181818]">Aturan Pertandingan</h4>
							<dl class="divide-y divide-[#EAEAEA] text-xs sm:text-sm">
								<div class="py-2 flex justify-between gap-4">
									<dt class="text-[#777777]">Jumlah babak</dt>
									<dd class="font-medium text-[#181818] text-right">14 babak klasik (target 7,5 poin)</dd>
								</div>
								<div class="py-2 flex justify-between gap-4">
									<dt class="text-[#777777]">Skor babak</dt>
									<dd class="font-medium text-[#181818] text-right">Menang 1 · Remis 0,5 · Kalah 0</dd>
								</div>
								<div class="py-2 flex justify-between gap-4">
									<dt class="text-[#777777]">Jika imbang 7–7</dt>
									<dd class="font-medium text-[#181818] text-right">Tie-break cepat, kilat, penentu</dd>
								</div>
								<div class="py-2 flex justify-between gap-4">
									<dt class="text-[#777777]">Lokasi</dt>
									<dd class="font-medium text-[#181818] text-right">Fondation Martin Bodmer, Cologny</dd>
								</div>
							</dl>
						</div>

						<div class="rounded-xl border border-[#EAEAE7] p-4 space-y-2.5">
							<h4 class="text-sm font-semibold text-[#181818]">Pembagian Hadiah $2,5 Juta</h4>
							<p class="text-xs sm:text-sm text-[#777777]">
								Tiap kemenangan bernilai $200 ribu, lalu sisa hadiah dibagi rata.
							</p>
							<div class="rounded-lg bg-[#FAF9F7] border border-[#EAEAE7] p-3 text-xs font-mono tabular-nums space-y-1 text-[#181818]">
								<div>Bonus menang: {decisiveGames} × $200 rb = ${formatDecimalId(totalDecisiveMillions, 1)} jt</div>
								<div>Sisa dibagi dua: ($2,5 jt − ${formatDecimalId(totalDecisiveMillions, 1)} jt) / 2 = ${formatDecimalId(eachBaseMillions, 2)} jt</div>
								<div class="pt-1 border-t border-[#EAEAEA] font-semibold">
									Sindarov: ${formatDecimalId(sindarovPrizeMillions, 2)} jt · Gukesh: ${formatDecimalId(gukeshPrizeMillions, 2)} jt
								</div>
							</div>
						</div>

						<div class="border-l-2 border-[#B4232F] pl-4 space-y-1">
							<h4 class="text-sm font-semibold text-[#181818]">Babak 13 Mengunci Gelar</h4>
							<p class="text-xs sm:text-sm text-[#777777]">
								Unggul 7–5 seusai Babak 12, remis di Babak 13 menggenapkan skor Sindarov ke {formatDecimalId(sindarovScore, 1)}.
							</p>
						</div>
					</div>
				{/if}
			</div>
		</div>
	</div>
{/if}
