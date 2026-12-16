import { loadPrerenderOverview } from '$lib/server/artifacts';
import type { PageServerLoad } from './$types';

export const prerender = true;

export const load: PageServerLoad = () => {
	return {
		overview: loadPrerenderOverview()
	};
};
