export interface HealthResponse {
	status: string;
	artifacts_status: string;
	schema_version: string;
	engine_name: string;
	games_loaded: number;
	moves_loaded: number;
	evaluations_loaded: number;
}

export interface GameSummary {
	game_id: number;
	round_label: string;
	game_date: string;
	site?: string;
	white_player: string;
	black_player: string;
	white_elo: number | null;
	black_elo: number | null;
	result: string;
	winner: string;
	white_score?: number;
	black_score?: number;
	total_plies: number;
	total_moves: number;
	eco_code: string | null;
	opening_name: string | null;
	termination_observed: string;
	white_acpl: number | null;
	black_acpl: number | null;
}

export interface PlayerGameStat {
	game_id: number;
	player: string;
	color: string;
	plies_played: number;
	acpl: number;
	accuracy_est: number;
	best_count: number;
	excellent_count: number;
	good_count: number;
	inaccuracy_count: number;
	mistake_count: number;
	blunder_count: number;
	best_or_excellent_pct: number;
	contextual_counts: Record<string, number>;
	opening_acpl: number | null;
	middlegame_acpl: number | null;
	endgame_acpl: number | null;
	critical_moments_count: number;
	avg_emt_sec: number | null;
	time_trouble_plies: number;
}

export interface GameDetailResponse {
	game: GameSummary;
	time_control: string;
	event: string;
	site: string;
	white_clock_final_sec: number | null;
	black_clock_final_sec: number | null;
	reference_time_iso: string | null;
	player_stats: PlayerGameStat[];
	interpretation: {
		game_id?: number;
		positional_advantage_summary?: string;
		largest_eval_swing?: {
			ply: number;
			fullmove: number;
			san: string;
			player: string;
			swing_cp: number;
		};
		most_significant_error?: {
			ply: number;
			fullmove: number;
			san: string;
			player: string;
			cp_loss: number;
			classification: string;
		};
		decisive_phase?: string;
		quality_summary?: string;
		critical_moments_total?: number;
	};
}

export interface CandidateMove {
	rank: number;
	move_uci: string;
	move_san: string;
	cp_white: number;
	mate_white: number | null;
	wdl_white: [number, number, number];
	pv_uci: string;
	pv_san: string;
	depth: number;
}

export interface MoveWithEval {
	move_id: string;
	game_id: number;
	ply: number;
	fullmove_number: number;
	color: 'white' | 'black';
	player: string;
	san: string;
	uci: string;
	fen_before: string;
	fen_after: string;
	clock_remaining_sec: number | null;
	emt_sec: number | null;
	clock_anomaly: boolean;
	game_phase: string;
	engine_depth_reached: number | null;
	eval_before_cp_white: number | null;
	eval_before_mate_white: number | null;
	eval_after_cp_white: number | null;
	eval_after_mate_white: number | null;
	eval_after_cp_capped_white: number | null;
	best_move_uci: string | null;
	best_move_san: string | null;
	pv_top1_uci: string | null;
	candidate_moves: CandidateMove[];
	eval_gap_top2_cp: number | null;
	wdl_after_white: [number, number, number] | null;
	cp_loss: number | null;
	win_prob_loss: number | null;
	primary_classification: string | null;
	move_classification: string | null;
	contextual_labels: string[];
	is_critical_moment: boolean;
	move_explanation: string | null;
}

export interface DistributionBucket {
	count: number;
	denominator: number;
	pct: number;
	overlapping_with_primary?: boolean;
}

export interface PlayerComparisonEntry {
	games_played: number;
	total_plies: number;
	overall_acpl: number;
	overall_accuracy_est: number;
	mean_game_accuracy_est: number;
	acpl_weighted_per_ply: number;
	acpl_mean_per_game: number;
	median_game_acpl: number;
	acpl_std_dev: number;
	best_count: number;
	excellent_count: number;
	good_count: number;
	inaccuracy_count: number;
	mistake_count: number;
	blunder_count: number;
	best_or_excellent_count: number;
	best_or_excellent_pct: number;
	primary_distribution: Record<string, DistributionBucket>;
	contextual_distribution: Record<string, DistributionBucket>;
	phase_acpl_ply_mean: Record<string, number>;
	phase_plies: Record<string, number>;
	phase_acpl_mean: {
		opening: number | null;
		middlegame: number | null;
		endgame: number | null;
	};
	per_game: Array<{
		game_id: number;
		color: string;
		plies_played: number;
		result: string;
		eco_code: string | null;
		opening_name: string | null;
		acpl: number;
		accuracy_est?: number;
		inaccuracy_count: number;
		mistake_count: number;
		blunder_count: number;
		contextual_counts: Record<string, number>;
	}>;
}

export interface QualityCategorySummary {
	key: string;
	label_id: string;
	layer: 'primary' | 'contextual';
	overlapping_with_primary: boolean;
	availability_status: string;
	count: number;
	denominator: number;
	pct: number;
	by_player: Record<string, { count: number; denominator: number; pct: number }>;
	standout_games: Array<{ game_id: number; count: number }>;
}

export interface QualitySummaryResponse {
	section_title: string;
	total_plies: number;
	plies_per_player: Record<string, number>;
	double_counting_note: string;
	primary_categories: QualityCategorySummary[];
	contextual_categories: QualityCategorySummary[];
}

export interface QualitySupportingMove {
	move_id: string;
	game_id: number;
	ply: number;
	fullmove_number: number;
	color: 'white' | 'black';
	player: string;
	san: string;
	best_move_san: string;
	cp_loss: number;
	eval_after_cp_white: number;
	primary_classification: string;
	contextual_labels: string[];
	game_phase: string;
	review_link: string;
}

export interface QualityMovesResponse {
	category: string;
	label_id: string;
	layer: string;
	overlapping_with_primary: boolean;
	availability_status: string;
	total_matching: number;
	denominator: number;
	pct: number;
	standout_games: Array<{ game_id: number; count: number }>;
	offset: number;
	limit: number;
	moves: QualitySupportingMove[];
}

export interface KeyFinding {
	id: string;
	scope_label?: string;
	title: string;
	evidence_metric: string;
	detail: string;
	game_id: number | null;
	ply: number | null;
	fullmove_number: number | null;
	review_link: string;
	link_label?: string;
}

export interface CriticalMomentItem {
	game_id: number;
	ply: number;
	fullmove_number: number;
	color: string;
	player: string;
	san: string;
	best_move_san: string;
	cp_loss: number;
	eval_swing_white: number;
	primary_classification: string;
	contextual_labels: string[];
	game_phase: string;
	move_explanation: string;
}

export interface AnalysisMetadata {
	schema_version: string;
	engine_name: string;
	engine_binary_name: string;
	nodes_per_position: number;
	depth_limit: number | null;
	threads: number;
	hash_mb: number;
	multipv: number;
	uci_show_wdl: boolean;
	cp_cap: number;
	primary_classification_thresholds_cp_loss: Record<string, number>;
	contextual_label_rules: Record<string, Record<string, number | boolean>>;
	contextual_label_counts: Record<string, number>;
	critical_moment_rules: Record<string, number>;
	perspective_convention: Record<string, string>;
	dataset_version: string;
	unique_positions_evaluated: number;
	compute_duration_sec: number;
	analysis_timestamp_utc: string;
}

export interface OverviewResponse {
	kpis: {
		total_games: number;
		total_plies: number;
		overall_acpl: number | null;
		total_best_or_excellent: number;
		total_inaccuracies: number;
		total_mistakes: number;
		total_blunders: number;
		final_score: string;
	};
	result_distribution: Record<string, number>;
	games: GameSummary[];
	players: Record<string, PlayerComparisonEntry>;
	insights: {
		tournament: string;
		players: string[];
		final_score: string;
		result_distribution: Record<string, number>;
		classification_distribution: Record<string, number>;
		contextual_distribution: Record<string, number>;
		decisive_games: number[];
		top_critical_moments: CriticalMomentItem[];
		move_quality_overview: QualitySummaryResponse;
		key_findings: KeyFinding[];
	};
	metadata: AnalysisMetadata;
}
