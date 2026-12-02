import fs from 'node:fs';
import path from 'node:path';
import { beforeEach, describe, expect, it } from 'vitest';
import {
  DEFAULT_SITE_URL,
  applyRouteSeo,
  getRouteSeoMeta,
  resolveSiteUrl,
} from '../seo/routeSeo';
import {
  initGa4,
  resetGa4ForTests,
  resolveGaMeasurementId,
  trackPageView,
} from '../analytics/ga4';

const FRONTEND_ROOT = path.resolve(__dirname, '../..');

describe('Technical SEO static artifacts', () => {
  it('provides a valid sitemap.xml with only unique, non-localhost public URLs', () => {
    const sitemapPath = path.join(FRONTEND_ROOT, 'public', 'sitemap.xml');
    expect(fs.existsSync(sitemapPath)).toBe(true);

    const xml = fs.readFileSync(sitemapPath, 'utf8');
    const doc = new DOMParser().parseFromString(xml, 'application/xml');
    expect(doc.querySelector('parsererror')).toBeNull();

    const urlset = doc.querySelector('urlset');
    expect(urlset?.getAttribute('xmlns')).toBe('http://www.sitemaps.org/schemas/sitemap/0.9');

    const locs = Array.from(doc.querySelectorAll('url > loc')).map((el) => el.textContent?.trim() || '');
    expect(locs).toEqual([
      `${DEFAULT_SITE_URL}/`,
      `${DEFAULT_SITE_URL}/login`,
      `${DEFAULT_SITE_URL}/signup`,
    ]);
    expect(new Set(locs).size).toBe(locs.length);

    for (const loc of locs) {
      expect(loc).toMatch(/^https:\/\//);
      expect(loc).not.toContain('localhost');
      expect(loc).not.toContain('127.0.0.1');
      expect(loc).not.toContain('/projects');
      expect(loc).not.toContain('/admin');
      expect(loc).not.toContain('/profile');
      expect(loc).not.toContain('/verify-email');
    }
  });

  it('provides a valid robots.txt disallowing private/admin/token/API paths and declaring Sitemap', () => {
    const robotsPath = path.join(FRONTEND_ROOT, 'public', 'robots.txt');
    expect(fs.existsSync(robotsPath)).toBe(true);

    const robotsTxt = fs.readFileSync(robotsPath, 'utf8');
    expect(robotsTxt).toContain('User-agent: *');
    expect(robotsTxt).toContain('Allow: /');
    expect(robotsTxt).toContain('Disallow: /projects');
    expect(robotsTxt).toContain('Disallow: /profile');
    expect(robotsTxt).toContain('Disallow: /admin');
    expect(robotsTxt).toContain('Disallow: /verify-email');
    expect(robotsTxt).toContain('Disallow: /api/');
    expect(robotsTxt).toContain('Disallow: /auth/');
    expect(robotsTxt).toContain(`Sitemap: ${DEFAULT_SITE_URL}/sitemap.xml`);
    expect(robotsTxt).not.toContain('localhost');
  });

  it('contains canonical, Open Graph, Twitter, robots, valid JSON-LD, and real og:image in index.html without fake tokens', () => {
    const indexPath = path.join(FRONTEND_ROOT, 'index.html');
    const html = fs.readFileSync(indexPath, 'utf8');
    const doc = new DOMParser().parseFromString(html, 'text/html');

    expect(doc.title).toContain('कVaच');
    expect(doc.querySelector('meta[name="description"]')?.getAttribute('content')).toBeTruthy();
    expect(doc.querySelector('meta[name="robots"]')?.getAttribute('content')).toBe('index, follow');

    const canonical = doc.querySelector('link[rel="canonical"]')?.getAttribute('href');
    expect(canonical).toBe(`${DEFAULT_SITE_URL}/`);

    expect(doc.querySelector('meta[property="og:type"]')?.getAttribute('content')).toBe('website');
    expect(doc.querySelector('meta[property="og:title"]')?.getAttribute('content')).toBeTruthy();
    expect(doc.querySelector('meta[property="og:description"]')?.getAttribute('content')).toBeTruthy();
    expect(doc.querySelector('meta[property="og:url"]')?.getAttribute('content')).toBe(`${DEFAULT_SITE_URL}/`);

    const ogImage = doc.querySelector('meta[property="og:image"]')?.getAttribute('content');
    expect(ogImage).toBe(`${DEFAULT_SITE_URL}/assets/kavach_logo.png`);
    const localLogoPath = path.join(FRONTEND_ROOT, 'public', 'assets', 'kavach_logo.png');
    expect(fs.existsSync(localLogoPath)).toBe(true);

    expect(doc.querySelector('meta[name="twitter:card"]')?.getAttribute('content')).toBe('summary');
    expect(doc.querySelector('meta[name="twitter:title"]')?.getAttribute('content')).toBeTruthy();
    expect(doc.querySelector('meta[name="twitter:description"]')?.getAttribute('content')).toBeTruthy();
    expect(doc.querySelector('meta[name="twitter:image"]')?.getAttribute('content')).toBe(
      `${DEFAULT_SITE_URL}/assets/kavach_logo.png`,
    );

    const ldJsonScripts = doc.querySelectorAll('script[type="application/ld+json"]');
    expect(ldJsonScripts).toHaveLength(1);
    const parsedLd = JSON.parse(ldJsonScripts[0].textContent || '{}');
    expect(parsedLd['@context']).toBe('https://schema.org');
    expect(Array.isArray(parsedLd['@graph'])).toBe(true);
    expect(parsedLd['@graph'].map((node: { '@type': string }) => node['@type'])).toEqual([
      'WebSite',
      'WebApplication',
    ]);

    // Never ship hardcoded fake Search Console tokens or hardcoded GA4 IDs in index.html
    expect(doc.querySelector('meta[name="google-site-verification"]')).toBeNull();
    expect(html).not.toMatch(/googletagmanager\.com\/gtag\/js\?id=G-/);
    expect(html).not.toContain('localhost');
  });
});

describe('Route-level SEO synchronization', () => {
  beforeEach(() => {
    document.head.innerHTML = '';
    document.title = '';
  });

  it('rejects localhost and invalid URLs, falling back to DEFAULT_SITE_URL', () => {
    expect(resolveSiteUrl('')).toBe(DEFAULT_SITE_URL);
    expect(resolveSiteUrl('http://localhost:5173')).toBe(DEFAULT_SITE_URL);
    expect(resolveSiteUrl('http://127.0.0.1:4173')).toBe(DEFAULT_SITE_URL);
    expect(resolveSiteUrl('not-a-url')).toBe(DEFAULT_SITE_URL);
    expect(resolveSiteUrl('https://kavach.example.org/')).toBe('https://kavach.example.org');
  });

  it('sets indexable metadata for public routes and noindex for private/admin/token routes without duplicate tags', () => {
    const loginMeta = getRouteSeoMeta('/login');
    expect(loginMeta.robots).toBe('index, follow');
    expect(loginMeta.canonicalUrl).toBe(`${DEFAULT_SITE_URL}/login`);

    const signupMeta = getRouteSeoMeta('/signup');
    expect(signupMeta.robots).toBe('index, follow');
    expect(signupMeta.canonicalUrl).toBe(`${DEFAULT_SITE_URL}/signup`);

    applyRouteSeo('/login');
    applyRouteSeo('/verify-email?token=secret-token-value');
    applyRouteSeo('/projects/proj-42/health');
    applyRouteSeo('/admin');

    expect(document.head.querySelectorAll('link[rel="canonical"]')).toHaveLength(1);
    expect(document.head.querySelectorAll('meta[name="robots"]')).toHaveLength(1);
    expect(document.head.querySelectorAll('meta[name="description"]')).toHaveLength(1);
    expect(document.head.querySelectorAll('meta[property="og:url"]')).toHaveLength(1);

    expect(document.head.querySelector('meta[name="robots"]')?.getAttribute('content')).toBe(
      'noindex, nofollow',
    );
    expect(document.head.querySelector('link[rel="canonical"]')?.getAttribute('href')).toBe(
      `${DEFAULT_SITE_URL}/admin`,
    );
    expect(document.title).toContain('Admin Panel');

    const verifyMeta = getRouteSeoMeta('/verify-email?token=abc123');
    expect(verifyMeta.robots).toBe('noindex, nofollow');
    expect(verifyMeta.canonicalUrl).toBe(`${DEFAULT_SITE_URL}/verify-email`);
    expect(verifyMeta.canonicalUrl).not.toContain('abc123');
  });
});

describe('Optional GA4 integration', () => {
  beforeEach(() => {
    resetGa4ForTests();
    document.head.innerHTML = '';
  });

  it('is a safe no-op when VITE_GA_MEASUREMENT_ID is missing or invalid', () => {
    expect(resolveGaMeasurementId('')).toBeNull();
    expect(resolveGaMeasurementId('G-BAD')).toBeNull();
    expect(resolveGaMeasurementId('UA-12345-1')).toBeNull();
    expect(initGa4('')).toBe(false);
    expect(document.head.querySelectorAll('script[data-ga4-id]')).toHaveLength(0);
    expect(() => trackPageView('/login', '')).not.toThrow();
  });

  it('initializes idempotently with a valid GA4 ID and strips query/hash tokens on page_view', () => {
    const testId = 'G-TEST123456';
    expect(initGa4(testId)).toBe(true);
    expect(initGa4(testId)).toBe(true);

    const scripts = document.head.querySelectorAll(`script[data-ga4-id="${testId}"]`);
    expect(scripts).toHaveLength(1);
    expect(scripts[0].getAttribute('src')).toBe(
      `https://www.googletagmanager.com/gtag/js?id=${testId}`,
    );

    document.title = 'Verify Email';
    trackPageView('/verify-email?token=sensitive-secret#frag', testId);

    const events = (window.dataLayer || []).map((entry) => Array.from(entry as ArrayLike<unknown>));
    const pageViewCall = events.find((args) => args[0] === 'event' && args[1] === 'page_view');
    expect(pageViewCall).toBeDefined();
    expect(pageViewCall?.[2]).toEqual({
      page_path: '/verify-email',
      page_location: `${window.location.origin}/verify-email`,
      page_title: 'Verify Email',
    });
  });
});
