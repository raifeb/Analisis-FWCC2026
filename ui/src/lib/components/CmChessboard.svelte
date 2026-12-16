<script lang="ts">
	import { onMount } from 'svelte';
	import {
		BORDER_TYPE,
		Chessboard,
		COLOR,
		FEN
	} from 'cm-chessboard/src/Chessboard.js';
	import { ARROW_TYPE, Arrows } from 'cm-chessboard/src/extensions/arrows/Arrows.js';
	import { MARKER_TYPE, Markers } from 'cm-chessboard/src/extensions/markers/Markers.js';
	import { getSquareOverlayCoords } from '$lib/gameMetrics';
	import CategoryIcon from './CategoryIcon.svelte';

	let {
		fen,
		orientation = 'white',
		lastMove,
		importantSquare = null,
		strongSquare = null,
		recommendedArrow = null,
		candidateArrow = null,
		moveBadge = null
	}: {
		fen: string;
		orientation?: 'white' | 'black';
		lastMove?: [string, string];
		importantSquare?: string | null;
		strongSquare?: string | null;
		recommendedArrow?: [string, string] | null;
		candidateArrow?: [string, string] | null;
		moveBadge?: { square: string; category: string; ariaLabel: string } | null;
	} = $props();

	let badgeCoords = $derived(
		moveBadge ? getSquareOverlayCoords(moveBadge.square, orientation) : null
	);

	let host: HTMLDivElement | undefined = $state();
	let board: Chessboard | null = null;

	function syncBoard() {
		if (!board) return;
		const targetOrientation = orientation === 'white' ? COLOR.white : COLOR.black;
		if (board.getOrientation() !== targetOrientation) {
			void board.setOrientation(targetOrientation, false);
		}
		void board.setPosition(fen || FEN.start, true);

		board.removeMarkers?.();
		if (lastMove) {
			board.addMarker?.(MARKER_TYPE.square, lastMove[0]);
			board.addMarker?.(MARKER_TYPE.square, lastMove[1]);
		}
		if (importantSquare) {
			board.addMarker?.(MARKER_TYPE.circleDanger, importantSquare);
		} else if (strongSquare) {
			board.addMarker?.(MARKER_TYPE.circlePrimary, strongSquare);
		}

		board.removeArrows?.();
		if (candidateArrow) {
			board.addArrow?.(ARROW_TYPE.info, candidateArrow[0], candidateArrow[1]);
		} else if (recommendedArrow) {
			board.addArrow?.(ARROW_TYPE.danger, recommendedArrow[0], recommendedArrow[1]);
		}
	}

	onMount(() => {
		if (!host) return;
		board = new Chessboard(host, {
			position: fen || FEN.start,
			orientation: orientation === 'white' ? COLOR.white : COLOR.black,
			assetsUrl: '/cm-chessboard/',
			assetsCache: true,
			responsive: true,
			style: {
				cssClass: 'chesspulse-board',
				showCoordinates: true,
				borderType: BORDER_TYPE.none,
				pieces: {
					file: 'pieces/standard.svg',
					tileSize: 40
				},
				animationDuration: 180
			},
			extensions: [{ class: Markers, props: { autoMarkers: null } }, { class: Arrows }]
		});
		syncBoard();

		return () => {
			board?.destroy();
			board = null;
		};
	});

	$effect(() => {
		void fen;
		void orientation;
		void lastMove;
		void importantSquare;
		void strongSquare;
		void recommendedArrow;
		void candidateArrow;
		syncBoard();
	});
</script>

<div
	class="relative w-full max-w-[600px] aspect-square rounded-xl border border-[#DFDDD8] shadow-sm bg-[#F0D9B5] overflow-hidden"
>
	<div bind:this={host} class="w-full h-full" aria-label="Papan catur analisis interaktif"></div>
	{#if moveBadge && badgeCoords}
		<div
			role="img"
			aria-label={moveBadge.ariaLabel}
			title={moveBadge.ariaLabel}
			class="pointer-events-none absolute z-20 rounded-full ring-2 ring-[#FFFFFF] shadow-sm"
			style={`width: 4.75%; height: 4.75%; min-width: 16px; min-height: 16px; left: ${(badgeCoords.col + 1) * 12.5}%; top: ${badgeCoords.row * 12.5}%; transform: translate(calc(-100% - 2px), 2px);`}
		>
			<CategoryIcon category={moveBadge.category} size="fill" />
		</div>
	{/if}
</div>
