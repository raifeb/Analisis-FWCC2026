import { formatDecimalId } from '$lib/format';
import { computeCumulativeScores } from '$lib/gameMetrics';
import { loadPrerenderGames } from '$lib/server/artifacts';
import type { LayoutServerLoad } from './$types';

export const load: LayoutServerLoad = () => {
	const games = loadPrerenderGames();
	const scores = computeCumulativeScores(games);
	return {
		matchSummary: {
			totalGames: games.length,
			finalScoreText: `Sindarov ${formatDecimalId(scores.sindarovFinal)} – ${formatDecimalId(scores.gukeshFinal)} Gukesh D`,
			siteLabel: 'Cologny, dekat Jenewa'
		}
	};
};
