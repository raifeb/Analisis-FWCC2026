<script lang="ts">
	import '../app.css';
	import { page } from '$app/stores';
	import { Menu, X } from 'lucide-svelte';

	let {
		data,
		children
	}: {
		data?: { matchSummary?: { totalGames: number; finalScoreText: string; siteLabel: string } };
		children: any;
	} = $props();

	let matchSummary = $derived(
		data?.matchSummary ?? {
			totalGames: 0,
			finalScoreText: 'Sindarov vs Gukesh D',
			siteLabel: 'Jenewa'
		}
	);

	let mobileOpen = $state(false);
	let triggerBtn: HTMLButtonElement | undefined = $state();

	const navItems = [
		{ label: 'Ringkasan', href: '/' },
		{ label: 'Profil Pemain', href: '/pemain' },
		{ label: 'Pertandingan', href: '/pertandingan' },
		{ label: 'Analisis Pertandingan', href: '/review/1', matchPrefix: '/review' },
		{ label: 'Perbandingan', href: '/perbandingan' },
		{ label: 'Temuan', href: '/temuan' }
	];

	function isActive(href: string, matchPrefix?: string): boolean {
		const path = $page.url.pathname;
		if (href === '/') return path === '/';
		if (matchPrefix) return path.startsWith(matchPrefix);
		return path === href || path.startsWith(`${href}/`);
	}

	let currentPageTitle = $derived.by(() => {
		const path = $page.url.pathname;
		if (path === '/') return 'Ringkasan';
		if (path.startsWith('/pemain')) return 'Profil Pemain';
		if (path.startsWith('/pertandingan')) return 'Pertandingan';
		if (path.startsWith('/review')) {
			const gId = $page.params.gameId;
			return gId ? `Analisis Pertandingan · Babak ${gId}` : 'Analisis Pertandingan';
		}
		if (path.startsWith('/perbandingan')) return 'Perbandingan';
		if (path.startsWith('/temuan')) return 'Temuan';
		return 'FWCC2026';
	});

	let isReviewWorkspace = $derived($page.url.pathname.startsWith('/review'));

	function handleKeydown(e: KeyboardEvent) {
		if (e.key === 'Escape' && mobileOpen) {
			mobileOpen = false;
			triggerBtn?.focus();
		}
	}
</script>

<svelte:window onkeydown={handleKeydown} />

<div class="min-h-screen flex bg-[#FFFFFF] text-[#181818]">
	<!-- Swiss Minimalist White Left Sidebar -->
	<aside
		class="hidden lg:flex lg:flex-col lg:w-60 shrink-0 bg-[#FFFFFF] border-r border-[#EAEAEA] sticky top-0 h-screen"
	>
		<div class="h-16 px-6 flex items-center border-b border-[#EAEAEA]">
			<a href="/" class="flex items-center gap-2.5">
				<span class="w-2.5 h-2.5 rounded-full bg-[#B4232F] shrink-0" aria-hidden="true"></span>
				<span class="text-sm font-semibold tracking-tight text-[#181818]">FWCC2026</span>
			</a>
		</div>

		<nav aria-label="Navigasi utama" class="flex-1 px-3.5 py-6 space-y-1 overflow-y-auto">
			{#each navItems as item (item.href)}
				{@const active = isActive(item.href, item.matchPrefix)}
				<a
					href={item.href}
					aria-current={active ? 'page' : undefined}
					class={`flex items-center justify-between px-3.5 min-h-[40px] rounded-lg text-sm transition-colors ${
						active
							? 'bg-[#F5F5F3] text-[#181818] font-semibold'
							: 'text-[#6E6E6E] hover:text-[#181818] hover:bg-[#F8F8F7]'
					}`}
				>
					<span class="truncate">{item.label}</span>
					{#if active}
						<span class="w-1.5 h-1.5 rounded-full bg-[#B4232F] shrink-0" aria-hidden="true"></span>
					{/if}
				</a>
			{/each}
		</nav>
	</aside>

	<!-- Mobile Navigation Drawer -->
	{#if mobileOpen}
		<div class="lg:hidden fixed inset-0 z-50 flex">
			<button
				type="button"
				aria-label="Tutup latar menu"
				class="fixed inset-0 bg-[#181818]/25 border-0"
				onclick={() => {
					mobileOpen = false;
					triggerBtn?.focus();
				}}
			></button>
			<nav
				aria-label="Navigasi seluler"
				class="relative z-10 w-64 max-w-[85vw] bg-[#FFFFFF] border-r border-[#EAEAEA] p-5 flex flex-col"
			>
				<div>
					<div class="flex items-center justify-between pb-4 border-b border-[#EAEAEA]">
						<div class="flex items-center gap-2.5">
							<span class="w-2.5 h-2.5 rounded-full bg-[#B4232F]" aria-hidden="true"></span>
							<span class="font-semibold tracking-tight text-sm text-[#181818]">FWCC2026</span>
						</div>
						<button
							type="button"
							onclick={() => {
								mobileOpen = false;
								triggerBtn?.focus();
							}}
							aria-label="Tutup menu navigasi"
							class="inline-flex items-center justify-center min-h-[44px] min-w-[44px] text-[#181818] hover:bg-[#F8F8F7] rounded-lg"
						>
							<X class="w-4 h-4" aria-hidden={true} />
						</button>
					</div>

					<div class="mt-5 space-y-1">
						{#each navItems as item (item.href)}
							{@const active = isActive(item.href, item.matchPrefix)}
							<a
								href={item.href}
								onclick={() => (mobileOpen = false)}
								aria-current={active ? 'page' : undefined}
								class={`flex items-center justify-between px-3.5 min-h-[44px] rounded-lg text-sm transition-colors ${
									active
										? 'bg-[#F5F5F3] text-[#181818] font-semibold'
										: 'text-[#6E6E6E] hover:text-[#181818] hover:bg-[#F8F8F7]'
								}`}
							>
								<span>{item.label}</span>
								{#if active}
									<span class="w-1.5 h-1.5 rounded-full bg-[#B4232F]" aria-hidden="true"></span>
								{/if}
							</a>
						{/each}
					</div>
				</div>
			</nav>
		</div>
	{/if}

	<!-- Right Content Area -->
	<div class="flex-1 min-w-0 flex flex-col bg-[#FFFFFF]">
		<header
			class="sticky top-0 z-30 h-16 bg-[#FFFFFF]/95 border-b border-[#EAEAEA] px-5 sm:px-8 lg:px-12 flex items-center justify-between gap-4"
		>
			<div class="flex items-center gap-3 min-w-0">
				<button
					bind:this={triggerBtn}
					type="button"
					onclick={() => (mobileOpen = true)}
					aria-label="Buka menu navigasi"
					aria-expanded={mobileOpen}
					class="lg:hidden inline-flex items-center justify-center min-h-[44px] min-w-[44px] -ml-2 text-[#181818] hover:bg-[#F8F8F7] rounded-md"
				>
					<Menu class="w-4 h-4" aria-hidden={true} />
				</button>
				<h1 class="text-sm sm:text-base font-semibold tracking-tight text-[#181818] truncate">
					{currentPageTitle}
				</h1>
			</div>

			<span class="text-xs text-[#777777] tabular-nums shrink-0">
				FIDE World Championship 2026
			</span>
		</header>

		<main
			class={`flex-1 w-full mx-auto px-5 sm:px-8 lg:px-12 py-8 sm:py-12 ${
				isReviewWorkspace ? 'max-w-[1280px]' : 'max-w-[1060px]'
			}`}
		>
			{@render children()}
		</main>
	</div>
</div>
