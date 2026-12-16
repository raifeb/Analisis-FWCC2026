<script lang="ts">
	import { BookOpen, Check, Star, ThumbsUp, X } from 'lucide-svelte';
	import { getCategoryMeta } from '$lib/format';

	let { category, size = 'md' }: { category: string; size?: 'sm' | 'md' | 'fill' } = $props();

	let meta = $derived(getCategoryMeta(category));
	let dimClass = $derived(
		size === 'fill'
			? 'w-full h-full text-[9px] sm:text-[10px]'
			: size === 'sm'
				? 'w-5 h-5 text-[10px]'
				: 'w-6 h-6 text-[11px]'
	);
	let iconClass = $derived(
		size === 'fill' ? 'w-[58%] h-[58%]' : size === 'sm' ? 'w-2.5 h-2.5' : 'w-3 h-3'
	);
</script>

<span
	class={`inline-flex items-center justify-center rounded-full text-[#FFFFFF] font-bold leading-none select-none shrink-0 ${dimClass}`}
	style={`background-color: ${meta.hex};`}
	title={`${meta.shortName} (${meta.labelId})`}
	aria-hidden="true"
>
	{#if category === 'Brilliant'}
		!!
	{:else if category === 'Great Move'}
		!
	{:else if category === 'Book'}
		<BookOpen class={iconClass} strokeWidth={2.4} />
	{:else if category === 'Best'}
		<Star class={iconClass} fill="currentColor" strokeWidth={2} />
	{:else if category === 'Excellent'}
		<ThumbsUp class={iconClass} strokeWidth={2.4} />
	{:else if category === 'Good'}
		<Check class={iconClass} strokeWidth={2.75} />
	{:else if category === 'Inaccuracy'}
		?!
	{:else if category === 'Mistake'}
		?
	{:else if category === 'Miss'}
		<X class={iconClass} strokeWidth={2.75} />
	{:else if category === 'Blunder'}
		??
	{:else}
		{meta.symbol || '•'}
	{/if}
</span>
