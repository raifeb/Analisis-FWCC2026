import type { MediaAsset } from '$lib/components/PhotoSlot.svelte';
import assets from '$lib/data/assets.json';
import editorial from '$lib/data/editorial.json';
import { filterAvailableAssets, loadPrerenderOverview } from '$lib/server/artifacts';
import type { PageServerLoad } from './$types';

export const prerender = true;

export const load: PageServerLoad = () => {
	return {
		overview: loadPrerenderOverview(),
		editorial,
		assets: filterAvailableAssets(assets as Record<string, MediaAsset>)
	};
};
