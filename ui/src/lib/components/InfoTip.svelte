<script lang="ts">
	let {
		text,
		label = 'Penjelasan'
	}: {
		text: string;
		label?: string;
	} = $props();

	let open = $state(false);
</script>

<span class="relative inline-flex items-center align-middle">
	<button
		type="button"
		aria-label={label}
		aria-expanded={open}
		title={text}
		onclick={() => (open = !open)}
		onblur={() => (open = false)}
		class="inline-flex items-center justify-center w-4 h-4 rounded-full border border-[#EAEAEA] bg-[#FFFFFF] text-[10px] font-semibold text-[#777777] hover:border-[#181818] hover:text-[#181818] focus-visible:outline-2 focus-visible:outline-[#181818]"
	>
		?
	</button>
	{#if open}
		<span
			role="tooltip"
			class="absolute z-40 left-0 top-6 w-64 p-2.5 bg-[#FFFFFF] border border-[#181818] text-[11px] font-normal normal-case tracking-normal text-[#181818] leading-snug shadow-sm"
		>
			{text}
		</span>
	{/if}
</span>
