import { existsSync, createReadStream } from 'node:fs';
import { resolve } from 'node:path';
import tailwindcss from '@tailwindcss/vite';
import { sveltekit } from '@sveltejs/kit/vite';
import { defineConfig, type Plugin } from 'vite';

function serveDevOnlyAssets(): Plugin {
	const devAssetsDir = resolve(process.cwd(), 'dev-assets');
	return {
		name: 'chesspulse-dev-only-assets',
		apply: 'serve',
		configureServer(server) {
			server.middlewares.use('/__dev-assets/', (req, res, next) => {
				const rel = (req.url || '').split('?')[0].replace(/^\/+/, '');
				if (!rel || rel.includes('..')) return next();
				const full = resolve(devAssetsDir, rel);
				if (!full.startsWith(devAssetsDir) || !existsSync(full)) return next();
				if (full.endsWith('.jpg') || full.endsWith('.jpeg')) {
					res.setHeader('Content-Type', 'image/jpeg');
				}
				createReadStream(full).pipe(res);
			});
		}
	};
}

export default defineConfig({
	plugins: [serveDevOnlyAssets(), tailwindcss(), sveltekit()]
});
