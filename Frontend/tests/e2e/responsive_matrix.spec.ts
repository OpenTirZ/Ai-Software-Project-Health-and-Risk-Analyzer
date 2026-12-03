import { test, expect, type Page, type Route } from '@playwright/test';
import * as fs from 'fs';
import * as path from 'path';

const BASE_DIR = path.resolve(process.cwd(), '../documents/screenshots');
const DIRS = {
  mobile: path.join(BASE_DIR, 'mobile'),
  tablet: path.join(BASE_DIR, 'tablet'),
  desktop: path.join(BASE_DIR, 'desktop'),
  errors: path.join(BASE_DIR, 'errors'),
};

test.beforeAll(() => {
  for (const d of Object.values(DIRS)) {
    fs.rmSync(d, { recursive: true, force: true });
    fs.mkdirSync(d, { recursive: true });
  }
});

const MOCK_USER_ADMIN = {
  id: 'user-1',
  name: 'Om Patel',
  username: 'ompatel75',
  email: 'om@example.com',
  role: 'admin',
  createdAt: '2026-01-15T10:00:00Z',
};

const MOCK_USER_DEV = {
  id: 'user-2',
  name: 'Dev User',
  username: 'devuser',
  email: 'dev@example.com',
  role: 'developer',
  createdAt: '2026-02-01T10:00:00Z',
};

const MOCK_PROJECT = {
  id: 'proj-1',
  name: 'Kavach Health Analyzer',
  description: 'AI Software Project Health & Risk Analyzer',
  projectType: 'Full-Stack Web',
  ownerId: 'user-1',
  repo_url: 'https://github.com/OpenTirZ/Ai-Software-Project-Health-and-Risk-Analyzer',
  default_branch: 'main',
  status: 'active',
  createdAt: '2026-01-20T09:00:00Z',
  updatedAt: '2026-12-03T07:00:00Z',
};

async function setupApiMocks(page: Page, options: { role?: 'admin' | 'developer'; expiredToken?: boolean } = {}) {
  const user = options.role === 'developer' ? MOCK_USER_DEV : MOCK_USER_ADMIN;

  await page.route('**/api/**', async (route: Route) => {
    const url = route.request().url();
    const method = route.request().method();

    if (url.includes('/auth/me/settings')) {
      return route.fulfill({ status: 200, contentType: 'application/json', body: JSON.stringify({ emailNotifications: true, weeklyDigest: false }) });
    }
    if (url.includes('/auth/me')) {
      if (options.expiredToken) {
        return route.fulfill({ status: 401, contentType: 'application/json', body: JSON.stringify({ detail: 'Token expired' }) });
      }
      return route.fulfill({ status: 200, contentType: 'application/json', body: JSON.stringify({ user, ...user }) });
    }
    if (url.endsWith('/projects') && method === 'GET') {
      return route.fulfill({ status: 200, contentType: 'application/json', body: JSON.stringify({ projects: [MOCK_PROJECT] }) });
    }
    if (url.includes('/health-summary')) {
      return route.fulfill({
        status: 200,
        contentType: 'application/json',
        body: JSON.stringify({
          overall_score: 82,
          health_score: 82,
          grade: 'A-',
          status: 'Good',
          risk_level: 'Low',
          bus_factor: 3,
          stale_prs: 1,
          open_issues: 8,
          commit_frequency: 28,
          active_flags: [
            { id: 'rf-1', severity: 'medium', title: 'PR review latency', description: '1 PR open > 48h', category: 'Bottlenecks' },
          ],
          flags_count: { total: 1, high: 0, medium: 1, low: 0 },
          indicators: [
            { name: 'Code Velocity', score: 86, status: 'healthy', weight: 0.25 },
            { name: 'PR Review Speed', score: 78, status: 'healthy', weight: 0.25 },
            { name: 'Bus Factor', score: 75, status: 'healthy', weight: 0.25 },
            { name: 'Issue Resolution', score: 89, status: 'healthy', weight: 0.25 },
          ],
        }),
      });
    }
    if (url.includes('/metrics/breakdown')) {
      return route.fulfill({
        status: 200,
        contentType: 'application/json',
        body: JSON.stringify({
          commits_by_day: [
            { date: '2026-11-29', count: 6 },
            { date: '2026-11-30', count: 9 },
            { date: '2026-12-01', count: 4 },
            { date: '2026-12-02', count: 11 },
          ],
          pr_stats: { open: 2, merged: 21, closed: 1 },
          issue_stats: { open: 8, closed: 45 },
        }),
      });
    }
    if (url.includes('/reports')) {
      return route.fulfill({
        status: 200,
        contentType: 'application/json',
        body: JSON.stringify({
          reports: [
            { id: 'rep-1', title: 'Sprint 4 Health Audit', generated_at: '2026-12-02T14:00:00Z', health_score: 82, risks_count: 1, bottlenecks_count: 1 },
          ],
        }),
      });
    }
    if (url.includes('/admin/users')) {
      if (options.role === 'developer') {
        return route.fulfill({ status: 403, contentType: 'application/json', body: JSON.stringify({ detail: 'Admin access required' }) });
      }
      return route.fulfill({ status: 200, contentType: 'application/json', body: JSON.stringify({ items: [], total: 0, skip: 0, limit: 50 }) });
    }
    return route.fulfill({ status: 200, contentType: 'application/json', body: JSON.stringify({}) });
  });
}

const VIEWPORTS = [
  { name: 'mobile' as const, width: 375, height: 812 },
  { name: 'tablet' as const, width: 768, height: 1024 },
  { name: 'desktop' as const, width: 1440, height: 900 },
];

const KEY_PAGES = [
  { slug: 'login', path: '/login', auth: false },
  { slug: 'projects', path: '/projects', auth: true },
  { slug: 'overview', path: '/projects/proj-1/overview', auth: true },
  { slug: 'dashboard', path: '/projects/proj-1/dashboard', auth: true },
  { slug: 'reports', path: '/projects/proj-1/reports', auth: true },
];

test.describe('Multi-Viewport Responsive Matrix & Error Validation', () => {
  for (const vp of VIEWPORTS) {
    test(`${vp.name} (${vp.width}x${vp.height}) responsive layout & screenshots`, async ({ page }) => {
      test.setTimeout(60_000);
      await page.setViewportSize({ width: vp.width, height: vp.height });

      for (const p of KEY_PAGES) {
        if (p.auth) {
          await setupApiMocks(page, { role: 'admin' });
          await page.addInitScript(() => {
            localStorage.setItem('aegis_token', 'mock-valid-jwt-token');
          });
        }
        const pageErrors: string[] = [];
        const onErr = (e: Error) => pageErrors.push(e.message);
        page.on('pageerror', onErr);

        await page.goto(p.path, { waitUntil: 'networkidle' });
        await page.waitForTimeout(350);

        const metrics = await page.evaluate(() => ({
          scrollWidth: document.documentElement.scrollWidth,
          innerWidth: window.innerWidth,
          bodyLen: (document.body.innerText || '').trim().length,
        }));

        await page.screenshot({ path: path.join(DIRS[vp.name], `${vp.name}_${p.slug}.png`), fullPage: true });
        console.log(`[MATRIX:${vp.name}:${p.slug}]`, JSON.stringify({ ...metrics, errors: pageErrors }));
        expect(metrics.scrollWidth).toBeLessThanOrEqual(vp.width);
        expect(metrics.bodyLen).toBeGreaterThan(20);
        expect(pageErrors).toEqual([]);
        page.off('pageerror', onErr);
      }
    });
  }

  test('Error states (invalid email, expired token, network timeout, 403 Forbidden)', async ({ page }) => {
    await page.setViewportSize({ width: 375, height: 812 });

    // 1. Invalid email
    await page.goto('/login', { waitUntil: 'networkidle' });
    await page.getByLabel(/email/i).fill('invalid-email');
    await page.getByLabel(/^password$/i).fill('Password123!');
    await page.getByRole('button', { name: /sign in/i }).click();
    await page.waitForTimeout(200);
    await expect(page.getByText(/must include an "@"|valid email/i)).toBeVisible();
    await page.screenshot({ path: path.join(DIRS.errors, 'error_invalid_email.png'), fullPage: true });

    // 2. Expired token -> redirects to /login
    await setupApiMocks(page, { expiredToken: true });
    await page.addInitScript(() => {
      localStorage.setItem('aegis_token', 'expired-token-123');
    });
    await page.goto('/projects', { waitUntil: 'networkidle' });
    await page.waitForTimeout(500);
    await page.screenshot({ path: path.join(DIRS.errors, 'error_expired_token.png'), fullPage: true });
    expect(page.url()).toContain('/login');

    // 3. Network timeout
    await page.unroute('**/api/**');
    await page.addInitScript(() => { localStorage.clear(); });
    await page.route('**/api/auth/login', async (route) => {
      await new Promise((r) => setTimeout(r, 500));
      await route.abort('timedout');
    });
    await page.goto('/login', { waitUntil: 'networkidle' });
    await page.getByLabel(/email/i).fill('om@example.com');
    await page.getByLabel(/^password$/i).fill('Password123!');
    await page.getByRole('button', { name: /sign in/i }).click();
    await page.waitForTimeout(800);
    await expect(page.locator('[role="alert"], .bg-red-50, .text-red-600, .text-red-700').first()).toBeVisible();
    await page.screenshot({ path: path.join(DIRS.errors, 'error_network_timeout.png'), fullPage: true });

    // 4. 403 Forbidden
    await page.unroute('**/api/auth/login');
    await setupApiMocks(page, { role: 'developer' });
    await page.addInitScript(() => {
      localStorage.setItem('aegis_token', 'mock-dev-token');
    });
    await page.goto('/admin', { waitUntil: 'networkidle' });
    await page.waitForTimeout(400);
    const bodyLen = await page.evaluate(() => (document.body.innerText || '').trim().length);
    expect(bodyLen).toBeGreaterThan(20);
    await page.screenshot({ path: path.join(DIRS.errors, 'error_403_forbidden.png'), fullPage: true });
  });
});
