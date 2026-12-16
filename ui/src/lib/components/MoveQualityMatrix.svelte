<script lang="ts">
	import { formatDecimalId, getCategoryMeta } from '$lib/format';
	import CategoryIcon from './CategoryIcon.svelte';

	const PRIMARY_ORDER = ['Best', 'Excellent', 'Good', 'Inaccuracy', 'Mistake', 'Blunder'] as const;
	const EXTRA_ORDER = ['Brilliant', 'Great Move', 'Book', 'Miss'] as const;

	export interface MatrixRowCount {
		key: string;
		gukeshCount: number;
		sindarovCount: number;
	}

	let {
		rows,
		gukeshAccuracy,
		sindarovAccuracy,
		gukeshSublabel = '',
		sindarovSublabel = '',
		selectedCategory = null,
		onSelectCategory
	}: {
		rows: MatrixRowCount[];
		gukeshAccuracy: number | null;
		sindarovAccuracy: number | null;
		gukeshSublabel?: string;
		sindarovSublabel?: string;
		selectedCategory?: string | null;
		onSelectCategory?: (categoryKey: string) => void;
	} = $props();

	let rowMap = $derived(new Map(rows.map((r) => [r.key, r])));

	let primaryRows = $derived(
		PRIMARY_ORDER.map((k) => {
			const row = rowMap.get(k);
			return {
				key: k,
				gukeshCount: row?.gukeshCount ?? 0,
				sindarovCount: row?.sindarovCount ?? 0,
				meta: getCategoryMeta(k)
			};
		})
	);

	let extraRows = $derived(
		EXTRA_ORDER.map((k) => {
			const row = rowMap.get(k);
			return {
				key: k,
				gukeshCount: row?.gukeshCount ?? 0,
				sindarovCount: row?.sindarovCount ?? 0,
				meta: getCategoryMeta(k)
			};
		})
	);
</script>

<div class="space-y-5">
	<!-- Accuracy Header -->
	<div class="grid grid-cols-[minmax(120px,1.5fr)_64px_40px_64px] sm:grid-cols-[minmax(150px,1.6fr)_84px_44px_84px] items-end gap-2 pb-3 border-b border-[#EAEAEA]">
		<div>
			<span class="text-xs font-medium text-[#777777]">Klasifikasi</span>
		</div>
		<div class="text-center">
			<span class="block text-xs font-semibold text-[#181818]">Gukesh D</span>
			{#if gukeshSublabel}
				<span class="block text-[10px] text-[#777777]">{gukeshSublabel}</span>
			{/if}
			{#if gukeshAccuracy !== null}
				<span class="mt-1 inline-block font-mono text-sm font-semibold text-[#181818] tabular-nums">
					{formatDecimalId(gukeshAccuracy, 1)}%
				</span>
			{/if}
		</div>
		<div class="text-center">
			<span class="sr-only">Ikon</span>
		</div>
		<div class="text-center">
			<span class="block text-xs font-semibold text-[#181818]">Sindarov</span>
			{#if sindarovSublabel}
				<span class="block text-[10px] text-[#777777]">{sindarovSublabel}</span>
			{/if}
			{#if sindarovAccuracy !== null}
				<span class="mt-1 inline-block font-mono text-sm font-semibold text-[#181818] tabular-nums">
					{formatDecimalId(sindarovAccuracy, 1)}%
				</span>
			{/if}
		</div>
	</div>

	<!-- Block 1: Kualitas langkah (6 kategori utama) -->
	<div class="space-y-1">
		<p class="text-[11px] font-semibold uppercase tracking-wider text-[#777777]">
			Kualitas langkah
		</p>
		<div class="divide-y divide-[#EAEAEA]">
			{#each primaryRows as row (row.key)}
				{@const active = selectedCategory === row.key}
				<button
					type="button"
					onclick={() => onSelectCategory?.(row.key)}
					aria-pressed={active}
					class={`w-full py-2.5 px-2.5 -mx-2 rounded-lg grid grid-cols-[minmax(120px,1.5fr)_64px_40px_64px] sm:grid-cols-[minmax(150px,1.6fr)_84px_44px_84px] items-center gap-2 text-left transition-colors ${
						active ? 'bg-[#F3F3F1]' : 'hover:bg-[#F8F8F7]'
					}`}
				>
					<span class={`text-sm ${active ? 'font-semibold text-[#B4232F]' : 'font-medium text-[#181818]'}`}>
						{row.meta.shortName}
					</span>

					<span
						class="text-center font-mono text-sm font-semibold tabular-nums"
						style={`color: ${row.gukeshCount === 0 ? '#A3A3A3' : row.meta.hex};`}
					>
						{row.gukeshCount}
					</span>

					<span class="flex justify-center">
						<CategoryIcon category={row.key} />
					</span>

					<span
						class="text-center font-mono text-sm font-semibold tabular-nums"
						style={`color: ${row.sindarovCount === 0 ? '#A3A3A3' : row.meta.hex};`}
					>
						{row.sindarovCount}
					</span>
				</button>
			{/each}
		</div>
	</div>

	<!-- Block 2: Momen khusus (4 label) -->
	<div class="space-y-1 pt-2 border-t border-[#EAEAEA]">
		<p class="text-[11px] font-semibold uppercase tracking-wider text-[#777777]">
			Momen khusus
		</p>
		<div class="divide-y divide-[#EAEAEA]">
			{#each extraRows as row (row.key)}
				{@const active = selectedCategory === row.key}
				<button
					type="button"
					onclick={() => onSelectCategory?.(row.key)}
					aria-pressed={active}
					class={`w-full py-2.5 px-2.5 -mx-2 rounded-lg grid grid-cols-[minmax(120px,1.5fr)_64px_40px_64px] sm:grid-cols-[minmax(150px,1.6fr)_84px_44px_84px] items-center gap-2 text-left transition-colors ${
						active ? 'bg-[#F3F3F1]' : 'hover:bg-[#F8F8F7]'
					}`}
				>
					<span class={`text-sm ${active ? 'font-semibold text-[#B4232F]' : 'font-medium text-[#181818]'}`}>
						{row.meta.shortName}
					</span>

					<span
						class="text-center font-mono text-sm font-semibold tabular-nums"
						style={`color: ${row.gukeshCount === 0 ? '#A3A3A3' : row.meta.hex};`}
					>
						{row.gukeshCount}
					</span>

					<span class="flex justify-center">
						<CategoryIcon category={row.key} />
					</span>

					<span
						class="text-center font-mono text-sm font-semibold tabular-nums"
						style={`color: ${row.sindarovCount === 0 ? '#A3A3A3' : row.meta.hex};`}
					>
						{row.sindarovCount}
					</span>
				</button>
			{/each}
		</div>
	</div>
</div>
