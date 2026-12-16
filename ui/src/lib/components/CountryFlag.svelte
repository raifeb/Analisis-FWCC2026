<script lang="ts">
	let { code, label }: { code: 'IND' | 'UZB' | 'UNK'; label: string } = $props();
</script>

{#if code === 'IND'}
	<svg
		viewBox="0 0 24 16"
		class="w-5 h-3.5 border border-[#EAEAEA] shrink-0"
		role="img"
		aria-label={`Bendera ${label}`}
	>
		<rect width="24" height="5.33" y="0" fill="#FF9933" />
		<rect width="24" height="5.34" y="5.33" fill="#FFFFFF" />
		<rect width="24" height="5.33" y="10.67" fill="#138808" />
		<circle cx="12" cy="8" r="1.8" fill="none" stroke="#000080" stroke-width="0.7" />
	</svg>
{:else if code === 'UZB'}
	<svg
		viewBox="0 0 24 16"
		class="w-5 h-3.5 border border-[#EAEAEA] shrink-0"
		role="img"
		aria-label={`Bendera ${label}`}
	>
		<rect width="24" height="5" y="0" fill="#1EB53A" />
		<rect width="24" height="5" y="0" fill="#0099B5" />
		<rect width="24" height="0.7" y="5" fill="#CE1126" />
		<rect width="24" height="4.6" y="5.7" fill="#FFFFFF" />
		<rect width="24" height="0.7" y="10.3" fill="#CE1126" />
		<rect width="24" height="5" y="11" fill="#1EB53A" />
		<circle cx="4.2" cy="2.5" r="1.3" fill="#FFFFFF" />
		<circle cx="4.8" cy="2.5" r="1.1" fill="#0099B5" />
	</svg>
{/if}
