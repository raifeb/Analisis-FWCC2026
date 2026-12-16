declare module 'cm-chessboard/src/Chessboard.js' {
	export const COLOR: { white: 'w'; black: 'b' };
	export const BORDER_TYPE: { none: 'none'; thin: 'thin'; frame: 'frame' };
	export const FEN: { start: string; empty: string };
	export class Chessboard {
		constructor(context: HTMLElement, props?: Record<string, unknown>);
		setPosition(fen: string, animated?: boolean): Promise<void>;
		setOrientation(color: 'w' | 'b', animated?: boolean): Promise<void>;
		getOrientation(): 'w' | 'b';
		addArrow?(type: { class: string }, from: string, to: string): void;
		removeArrows?(type?: { class: string }, from?: string, to?: string): void;
		addMarker?(type: { class: string; slice: string; position?: string }, square: string): void;
		removeMarkers?(type?: { class: string; slice: string }, square?: string): void;
		destroy(): void;
	}
}

declare module 'cm-chessboard/src/extensions/arrows/Arrows.js' {
	export const ARROW_TYPE: {
		default: { class: string };
		success: { class: string };
		secondary: { class: string };
		warning: { class: string };
		info: { class: string };
		danger: { class: string };
	};
	export class Arrows {}
}

declare module 'cm-chessboard/src/extensions/markers/Markers.js' {
	export const MARKER_TYPE: {
		frame: { class: string; slice: string };
		framePrimary: { class: string; slice: string };
		frameDanger: { class: string; slice: string };
		circle: { class: string; slice: string };
		circlePrimary: { class: string; slice: string };
		circleDanger: { class: string; slice: string };
		circleDangerFilled: { class: string; slice: string };
		square: { class: string; slice: string };
		dot: { class: string; slice: string; position?: string };
		bevel: { class: string; slice: string };
	};
	export class Markers {}
}
