export const CLASSIFICATION_DISPLAY_ORDER = [
	'Brilliant',
	'Great Move',
	'Book',
	'Best',
	'Excellent',
	'Good',
	'Inaccuracy',
	'Mistake',
	'Miss',
	'Blunder'
] as const;

export const PRIMARY_CATEGORY_KEYS = [
	'Best',
	'Excellent',
	'Good',
	'Inaccuracy',
	'Mistake',
	'Blunder'
] as const;

export const CONTEXTUAL_CATEGORY_KEYS = ['Brilliant', 'Great Move', 'Book', 'Miss'] as const;

export const CATEGORY_META: Record<
	string,
	{
		shortName: string;
		labelId: string;
		symbol: string;
		hex: string;
		badgeClass: string;
		layer: 'primary' | 'contextual';
	}
> = {
	Brilliant: {
		shortName: 'Brilliant',
		labelId: 'Brilian',
		symbol: '!!',
		hex: '#0D9488',
		badgeClass: 'bg-[#0D9488] text-[#FFFFFF] border-[#0D9488]',
		layer: 'contextual'
	},
	'Great Move': {
		shortName: 'Great',
		labelId: 'Langkah Hebat',
		symbol: '!',
		hex: '#4F7CAC',
		badgeClass: 'bg-[#4F7CAC]/12 text-[#325A88] border-[#4F7CAC]/35',
		layer: 'contextual'
	},
	Book: {
		shortName: 'Book',
		labelId: 'Teori Pembukaan',
		symbol: '',
		hex: '#A17449',
		badgeClass: 'bg-[#A17449]/12 text-[#78512B] border-[#A17449]/35',
		layer: 'contextual'
	},
	Best: {
		shortName: 'Best',
		labelId: 'Terbaik',
		symbol: '',
		hex: '#65A30D',
		badgeClass: 'bg-[#65A30D]/12 text-[#3F6212] border-[#65A30D]/35',
		layer: 'primary'
	},
	Excellent: {
		shortName: 'Excellent',
		labelId: 'Sangat Baik',
		symbol: '',
		hex: '#4D7C0F',
		badgeClass: 'bg-[#4D7C0F]/12 text-[#365314] border-[#4D7C0F]/35',
		layer: 'primary'
	},
	Good: {
		shortName: 'Good',
		labelId: 'Baik',
		symbol: '',
		hex: '#6B8F71',
		badgeClass: 'bg-[#F8F8F7] text-[#3F5A44] border-[#EAEAEA]',
		layer: 'primary'
	},
	Inaccuracy: {
		shortName: 'Inaccuracy',
		labelId: 'Kurang Tepat',
		symbol: '?!',
		hex: '#D99B26',
		badgeClass: 'bg-[#D99B26]/12 text-[#8F6008] border-[#D99B26]/35',
		layer: 'primary'
	},
	Mistake: {
		shortName: 'Mistake',
		labelId: 'Kesalahan',
		symbol: '?',
		hex: '#E07A38',
		badgeClass: 'bg-[#E07A38]/12 text-[#9A4812] border-[#E07A38]/35',
		layer: 'primary'
	},
	Miss: {
		shortName: 'Miss',
		labelId: 'Membuang Peluang',
		symbol: '?!',
		hex: '#D9534F',
		badgeClass: 'bg-[#D9534F]/12 text-[#9E2B27] border-[#D9534F]/35',
		layer: 'contextual'
	},
	Blunder: {
		shortName: 'Blunder',
		labelId: 'Blunder',
		symbol: '??',
		hex: '#B4232F',
		badgeClass: 'bg-[#B4232F] text-[#FFFFFF] border-[#B4232F]',
		layer: 'primary'
	}
};

export function formatDecimalId(value: number | null | undefined, decimals?: number): string {
	if (value === null || value === undefined || Number.isNaN(value)) return '-';
	const raw = decimals !== undefined ? value.toFixed(decimals) : String(value);
	return raw.replace('.', ',');
}

export function formatEvalWhite(cpWhite: number | null, mateWhite: number | null): string {
	if (mateWhite !== null && mateWhite !== undefined) {
		if (mateWhite === 0) return '#';
		return mateWhite > 0 ? `+M${mateWhite}` : `-M${Math.abs(mateWhite)}`;
	}
	if (cpWhite === null || cpWhite === undefined) return '-';
	const pawns = cpWhite / 100;
	return `${pawns >= 0 ? '+' : ''}${formatDecimalId(pawns, 2)}`;
}

export function translatePhase(phase: string | null | undefined): string {
	switch ((phase || '').toLowerCase()) {
		case 'opening':
			return 'Pembukaan';
		case 'middlegame':
			return 'Tengah permainan';
		case 'endgame':
			return 'Akhir permainan';
		default:
			return phase || '-';
	}
}

export function translateTermination(term: string | null | undefined): string {
	switch (term) {
		case 'threefold_repetition':
			return 'Pengulangan posisi tiga kali';
		case 'resignation_or_forfeit':
			return 'Menyerah';
		case 'resignation_or_agreement':
			return 'Menyerah atau sepakat remis';
		case 'insufficient_material':
			return 'Materi tidak mencukupi';
		case 'checkmate':
			return 'Skakmat';
		case 'stalemate':
			return 'Pat (remis karena tidak ada langkah sah)';
		case 'agreement_or_other':
			return 'Sepakat remis';
		default:
			return term ? term.replaceAll('_', ' ') : '-';
	}
}

export function getCategoryMeta(key: string | null | undefined) {
	if (!key || !(key in CATEGORY_META)) {
		return {
			shortName: key || '-',
			labelId: key || '-',
			symbol: '',
			hex: '#555555',
			badgeClass: 'bg-[#F8F8F7] text-[#555555] border-[#EAEAEA]',
			layer: 'primary' as const
		};
	}
	return CATEGORY_META[key];
}
