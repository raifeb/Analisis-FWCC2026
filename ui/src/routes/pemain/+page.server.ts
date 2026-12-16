import assets from '$lib/data/assets.json';
import { loadPrerenderGames, loadPrerenderPlayers } from '$lib/server/artifacts';
import type { PageServerLoad } from './$types';

export const prerender = true;

export const load: PageServerLoad = () => {
	return {
		players: loadPrerenderPlayers(),
		games: loadPrerenderGames(),
		assets
	};
};
