<script lang="ts">
	export interface MediaAsset {
		id: string;
		slot_type: 'hero' | 'portrait' | 'story';
		ratio: '16:9' | '4:5' | '3:2';
		caption: string;
		placeholder_label: string;
		src: string | null;
		dev_src?: string;
		author?: string;
		credit: string;
		source_url: string;
		license: string;
		permission_status?: string;
		accessed_at: string;
	}

	let {
		asset,
		compact = false
	}: {
		asset: MediaAsset;
		compact?: boolean;
	} = $props();

	let ratioClass = $derived(
		asset.ratio === '16:9'
			? 'aspect-[16/9]'
			: asset.ratio === '4:5'
				? 'aspect-[4/5]'
				: 'aspect-[3/2]'
	);

	// Assets with permission_status === "menunggu" are rendered ONLY during local dev, never in production build.
	let imgFailed = $state(false);
	let activeSrc = $derived(
		!imgFailed
			? asset.src ||
					(import.meta.env.DEV && asset.permission_status === 'menunggu' && asset.dev_src
						? asset.dev_src
						: null)
			: null
	);

	let portraitInitials = $derived(
		asset.id.includes('sindarov') ? 'JS' : asset.id.includes('gukesh') ? 'GD' : 'CP'
	);
</script>

<figure class="space-y-2">
	<div class={`w-full ${ratioClass} rounded-xl bg-[#F3F3F1] border border-[#E5E5E2] overflow-hidden relative flex items-center justify-center`}>
		{#if activeSrc}
			<img
				src={activeSrc}
				alt={asset.caption}
				onerror={() => (imgFailed = true)}
				class="absolute inset-0 w-full h-full object-cover"
			/>
		{:else if asset.slot_type === 'portrait'}
			<div class="flex flex-col items-center justify-center text-center px-3 py-3 space-y-2">
				<span
					class="w-12 h-12 sm:w-14 sm:h-14 rounded-full bg-[#FFFFFF] border border-[#EAEAEA] inline-flex items-center justify-center text-base sm:text-lg font-semibold tracking-tight text-[#181818]"
					aria-hidden="true"
				>
					{portraitInitials}
				</span>
				<span class="text-[10px] font-medium text-[#777777] leading-tight">
					Placeholder inisial
				</span>
			</div>
		{:else}
			<div class={`flex flex-col items-center justify-center text-center ${compact ? 'px-3 py-2' : 'px-6 py-4'} space-y-1.5`}>
				<span class="text-[11px] font-medium uppercase tracking-wider text-[#777777]">
					{asset.placeholder_label}
				</span>
				{#if !compact}
					<p class="text-xs text-[#777777] max-w-xs leading-relaxed">
						{asset.caption}
					</p>
				{/if}
			</div>
		{/if}
	</div>
	<figcaption class="text-[11px] text-[#777777] leading-snug">
		{#if activeSrc}
			{asset.caption} · {asset.credit} ({asset.license})
		{:else}
			{asset.caption} · {asset.credit}
		{/if}
	</figcaption>
</figure>
