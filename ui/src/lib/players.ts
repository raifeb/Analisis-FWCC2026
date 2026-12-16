export interface PlayerProfileFact {
	id: 'gukesh' | 'sindarov';
	displayName: string;
	fullName: string;
	initials: string;
	birthDate: string;
	federation: string;
	federationCode: string;
	birthplace: string;
	birthDateLabel: string;
	title: string;
	fideRating: string;
	roleInMatch: string;
	shortBio: string;
	careerHighlights: string[];
	sources: Array<{ label: string; url: string; accessedDate: string }>;
}

export const MATCH_PLAYERS: PlayerProfileFact[] = [
	{
		id: 'gukesh',
		displayName: 'Gukesh D',
		fullName: 'Dommaraju Gukesh',
		initials: 'GD',
		birthDate: '2006-05-29',
		federation: 'India',
		federationCode: 'IND',
		birthplace: 'Sumber belum ditautkan',
		birthDateLabel: '29 Mei 2006',
		title: 'Grandmaster (GM)',
		fideRating: '2710 pada catatan resmi kejuaraan & laporan Chess.com (Nov–Des 2026)',
		roleInMatch: 'Juara Bertahan (Juara Dunia ke-18)',
		shortBio:
			'Pecatur asal India yang datang ke Cologny sebagai Juara Dunia tunggal (undisputed) ke-18 setelah mengalahkan Ding Liren dengan skor 7,5–6,5 pada 2024.',
		careerHighlights: [
			'Juara FIDE Candidates Tournament 2024 di Toronto pada usia 17 tahun.',
			'Juara dunia tunggal (undisputed) termuda pada 2024 di usia 18 tahun setelah mengalahkan Ding Liren (7,5–6,5).',
			'Mewakili India pada Olimpiade Catur 2026 di Samarkand sebelum laga kejuaraan dunia.'
		],
		sources: [
			{
				label: 'Wikipedia — Gukesh Dommaraju',
				url: 'https://en.wikipedia.org/wiki/Gukesh_Dommaraju',
				accessedDate: '15 Desember 2026'
			},
			{
				label: 'World Chess — Profil & Rekap Kejuaraan Dunia 2026',
				url: 'https://worldchess.com/news/gukesh-vs-sindarov-everything-you-need-to-know-about-the-2026-world-chess-championship',
				accessedDate: '15 Desember 2026'
			},
			{
				label: 'Chess.com — Laporan Babak 13 Kejuaraan Dunia 2026',
				url: 'https://www.chess.com/news/view/2026-fide-world-chess-championship-game-13',
				accessedDate: '15 Desember 2026'
			}
		]
	},
	{
		id: 'sindarov',
		displayName: 'Javokhir Sindarov',
		fullName: 'Javokhir Sindarov',
		initials: 'JS',
		birthDate: '2005-12-08',
		federation: 'Uzbekistan',
		federationCode: 'UZB',
		birthplace: 'Sumber belum ditautkan',
		birthDateLabel: '8 Desember 2005',
		title: 'Grandmaster (GM)',
		fideRating: '2782 pada catatan resmi kejuaraan & laporan Chess.com (Nov–Des 2026)',
		roleInMatch: 'Penantang & Juara Dunia ke-19 (7,5–5,5)',
		shortBio:
			'Pecatur asal Uzbekistan yang menjadi juara dunia tunggal (undisputed) ke-19 di Cologny, dekat Jenewa, dengan skor akhir 7,5–5,5.',
		careerHighlights: [
			'Juara FIDE World Cup 2025.',
			'Juara FIDE Candidates Tournament di Siprus tanpa kekalahan (10/14: 6 menang, 8 remis).',
			'Menjadi juara dunia tunggal (undisputed) termuda kedua setelah menang 7,5–5,5 atas Dommaraju Gukesh.'
		],
		sources: [
			{
				label: 'Wikipedia — Javokhir Sindarov',
				url: 'https://en.wikipedia.org/wiki/Javokhir_Sindarov',
				accessedDate: '15 Desember 2026'
			},
			{
				label: 'World Chess — Profil & Rekap Kejuaraan Dunia 2026',
				url: 'https://worldchess.com/news/gukesh-vs-sindarov-everything-you-need-to-know-about-the-2026-world-chess-championship',
				accessedDate: '15 Desember 2026'
			},
			{
				label: 'Al Jazeera — Sindarov Juara Dunia 2026',
				url: 'https://www.aljazeera.com/news/2026/12/11/uzbekistans-javokhir-sindarov-wins-world-chess-championship-at-21',
				accessedDate: '15 Desember 2026'
			}
		]
	}
];
