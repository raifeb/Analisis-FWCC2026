<script lang="ts">
	import { onMount } from 'svelte';
	import {
		BarController,
		BarElement,
		CategoryScale,
		Chart,
		Filler,
		Legend,
		LinearScale,
		LineController,
		LineElement,
		PointElement,
		Tooltip,
		type ChartConfiguration,
		type ChartType
	} from 'chart.js';

	Chart.register(
		LineController,
		BarController,
		LineElement,
		PointElement,
		BarElement,
		CategoryScale,
		LinearScale,
		Filler,
		Tooltip,
		Legend
	);
	Chart.defaults.font.family = '"Inter", ui-sans-serif, system-ui, sans-serif';
	Chart.defaults.color = '#777777';

	let {
		config,
		height = 260,
		ariaLabel = 'Grafik analitik',
		onPointClick
	}: {
		config: ChartConfiguration<ChartType, number[], string>;
		height?: number;
		ariaLabel?: string;
		onPointClick?: (dataIndex: number) => void;
	} = $props();

	let canvas: HTMLCanvasElement | undefined = $state();
	let chart: Chart<ChartType, number[], string> | null = null;
	let currentType: ChartType | null = null;

	function buildMergedConfig(
		cfg: ChartConfiguration<ChartType, number[], string>
	): ChartConfiguration<ChartType, number[], string> {
		return {
			...cfg,
			options: {
				responsive: true,
				maintainAspectRatio: false,
				animation: false,
				...(cfg.options ?? {}),
				onClick: (event, elements, chartInstance) => {
					if (onPointClick) {
						const hit =
							elements.length > 0
								? elements
								: chartInstance.getElementsAtEventForMode(
										event as unknown as Event,
										'index',
										{ intersect: false },
										true
									);
						if (hit.length > 0) {
							onPointClick(hit[0].index);
						}
					}
					cfg.options?.onClick?.(event, elements, chartInstance);
				}
			}
		};
	}

	onMount(() => {
		if (!canvas) return;
		const merged = buildMergedConfig(config);
		currentType = merged.type;
		chart = new Chart(canvas, merged);

		return () => {
			chart?.destroy();
			chart = null;
			currentType = null;
		};
	});

	$effect(() => {
		const cfg = config;
		if (!canvas || !cfg) return;
		const merged = buildMergedConfig(cfg);
		if (!chart || currentType !== merged.type) {
			chart?.destroy();
			currentType = merged.type;
			chart = new Chart(canvas, merged);
			return;
		}
		chart.data = merged.data;
		if (merged.options) {
			chart.options = merged.options;
		}
		chart.update('none');
	});
</script>

<div class="relative w-full" style={`height: ${height}px;`} role="img" aria-label={ariaLabel}>
	<canvas bind:this={canvas} aria-hidden="true"></canvas>
</div>
