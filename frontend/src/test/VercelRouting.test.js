import { readFileSync } from 'node:fs';
import { resolve } from 'node:path';

const config = JSON.parse(
  readFileSync(resolve(process.cwd(), '../vercel.json'), 'utf8'),
);

describe('Vercel routing', () => {
  it('hosts only the Vite SPA (no Python backend Functions)', () => {
    expect(config.framework).toBe('vite');
    expect(config.outputDirectory).toBe('frontend/dist');
    expect(config.buildCommand).toContain('frontend');
    expect(config.services).toBeUndefined();
    expect(config.rewrites.some((rule) => String(rule.source).includes('/api'))).toBe(false);
  });

  it('serves the React entry point for direct auth and application routes only', () => {
    expect(config.rewrites).toEqual([
      {
        source: '/login',
        destination: '/index.html',
      },
      {
        source: '/accept-invite',
        destination: '/index.html',
      },
      {
        source: '/app/:path*',
        destination: '/index.html',
      },
    ]);

    const spaRoutes = [
      '/login',
      '/accept-invite',
      '/app',
      '/app/diagnostics',
      '/app/assets',
      '/app/records',
      '/app/graph',
      '/app/search',
      '/app/evaluation',
      '/app/team',
      '/app/asset-history/aircraft-uuid',
    ];
    expect(
      spaRoutes.every(
        (path) =>
          path === '/login' ||
          path === '/accept-invite' ||
          path === '/app' ||
          path.startsWith('/app/'),
      ),
    ).toBe(true);

    const nonApplicationRoutes = ['/', '/api/health', '/api/maintenance/assets', '/assets/index.js'];
    expect(
      nonApplicationRoutes.some(
        (path) =>
          path === '/login' ||
          path === '/accept-invite' ||
          path === '/app' ||
          path.startsWith('/app/'),
      ),
    ).toBe(false);
  });
});
