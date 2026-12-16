import type { MediaAsset } from '$lib/components/PhotoSlot.svelte';
import assets from '$lib/data/assets.json';
import { filterAvailableAssets, loadPrerenderGames, loadPrerenderPlayers } from '$lib/server/artifacts';
import type { PageServerLoad } from './$types';

export const prerender = true;

export const load: PageServerLoad = () => {
	return {
		players: loadPrerenderPlayers(),
		games: loadPrerenderGames(),
		assets: filterAvailableAssets(assets as Record<string, MediaAsset>)
	};
};
