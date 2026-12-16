<script lang="ts">
	let {
		kind,
		title = '',
		message,
		onRetry
	}: {
		kind: 'loading' | 'error' | 'empty';
		title?: string;
		message: string;
		onRetry?: () => void;
	} = $props();
</script>

{#if kind === 'loading'}
	<div role="status" class="py-6 border-y border-[#EAEAEA] space-y-3">
		<p class="text-sm text-[#777777]">{message}</p>
		<div class="grid grid-cols-1 sm:grid-cols-3 gap-3" aria-hidden="true">
			<div class="h-8 bg-[#F8F8F7] animate-pulse"></div>
			<div class="h-8 bg-[#F8F8F7] animate-pulse"></div>
			<div class="h-8 bg-[#F8F8F7] animate-pulse"></div>
		</div>
	</div>
{:else if kind === 'error'}
	<div role="alert" class="p-5 bg-[#F8F8F7] border-l-2 border-[#B4232F] space-y-3">
		<div>
			<h2 class="text-sm font-semibold text-[#181818]">
				{title || 'Data tidak dapat dimuat'}
			</h2>
			<p class="text-xs text-[#777777] mt-1">{message}</p>
		</div>
		{#if onRetry}
			<button
				type="button"
				onclick={onRetry}
				class="px-4 min-h-[40px] border border-[#181818] bg-[#FFFFFF] text-xs font-medium text-[#181818] hover:bg-[#181818] hover:text-[#FFFFFF] transition-colors"
			>
				Coba muat ulang
			</button>
		{/if}
	</div>
{:else}
	<div class="py-6 border-y border-[#EAEAEA] space-y-1">
		{#if title}
			<h2 class="text-sm font-semibold text-[#181818]">{title}</h2>
		{/if}
		<p class="text-sm text-[#777777]">{message}</p>
	</div>
{/if}
