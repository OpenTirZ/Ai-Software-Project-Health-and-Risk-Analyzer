export const DEFAULT_SITE_URL = 'https://kavach-frontend-61js.onrender.com';

export interface RouteSeoMeta {
  title: string;
  description: string;
  canonicalUrl: string;
  robots: 'index, follow' | 'noindex, nofollow';
  ogTitle: string;
  ogDescription: string;
  ogUrl: string;
  ogType: 'website';
}

export function resolveSiteUrl(rawUrl?: string): string {
  const candidate = (
    rawUrl ??
    (import.meta.env?.VITE_SITE_URL as string | undefined) ??
    ''
  )
    .trim()
    .replace(/\/+$/, '');

  if (!candidate) {
    return DEFAULT_SITE_URL;
  }

  try {
    const parsed = new URL(candidate);
    const hostname = parsed.hostname.toLowerCase();
    if (
      (parsed.protocol === 'https:' || parsed.protocol === 'http:') &&
      hostname !== 'localhost' &&
      hostname !== '127.0.0.1'
    ) {
      return `${parsed.protocol}//${parsed.host}${parsed.pathname.replace(/\/+$/, '')}`;
    }
  } catch {
    // Fall back to default production URL if malformed
  }

  return DEFAULT_SITE_URL;
}

function normalizePathname(pathname: string): string {
  const clean = (pathname || '/').split('?')[0].split('#')[0].trim() || '/';
  if (clean.length > 1 && clean.endsWith('/')) {
    return clean.slice(0, -1);
  }
  return clean;
}

export function getRouteSeoMeta(pathname: string, siteUrl?: string): RouteSeoMeta {
  const baseUrl = resolveSiteUrl(siteUrl);
  const path = normalizePathname(pathname);

  if (path === '/login') {
    const title = 'Sign In | कVaच - AI Software Project Health & Risk Analyzer';
    const description =
      'Sign in to कVaच (Kavach) to access repository health scores, commit velocity, pull request bottlenecks, and risk analysis reports.';
    const url = `${baseUrl}/login`;
    return {
      title,
      description,
      canonicalUrl: url,
      robots: 'index, follow',
      ogTitle: title,
      ogDescription: description,
      ogUrl: url,
      ogType: 'website',
    };
  }

  if (path === '/signup') {
    const title = 'Create Account | कVaच - AI Software Project Health & Risk Analyzer';
    const description =
      'Create a कVaच (Kavach) account to connect GitHub repositories, track software project health indicators, and generate engineering risk reports.';
    const url = `${baseUrl}/signup`;
    return {
      title,
      description,
      canonicalUrl: url,
      robots: 'index, follow',
      ogTitle: title,
      ogDescription: description,
      ogUrl: url,
      ogType: 'website',
    };
  }

  if (path === '/') {
    const title = 'कVaच - AI Software Project Health & Risk Analyzer';
    const description =
      'कVaच (Kavach) — AI Software Project Health & Risk Analyzer for monitoring GitHub repository telemetry, pull request bottlenecks, workload distribution, stale issues, and project health reports.';
    const url = `${baseUrl}/`;
    return {
      title,
      description,
      canonicalUrl: url,
      robots: 'index, follow',
      ogTitle: title,
      ogDescription: description,
      ogUrl: url,
      ogType: 'website',
    };
  }

  // Authenticated, admin, and token-based routes should not be indexed
  const sectionTitles: Array<[string, string]> = [
    ['/verify-email', 'Verify Email'],
    ['/projects/create', 'Create Project'],
    ['/projects/connect', 'Connect Repository'],
    ['/projects', 'Projects'],
    ['/profile', 'User Profile'],
    ['/admin/audit-logs', 'Audit Logs'],
    ['/admin', 'Admin Panel'],
  ];
  const matched = sectionTitles.find(([prefix]) => path === prefix || path.startsWith(`${prefix}/`));
  const label = matched ? `${matched[1]} | ` : '';
  const title = `${label}कVaच - AI Software Project Health & Risk Analyzer`;
  const description =
    'Workspace for authorized कVaच (Kavach) project telemetry, health breakdowns, and AI risk analysis.';
  const url = `${baseUrl}${path}`;

  return {
    title,
    description,
    canonicalUrl: url,
    robots: 'noindex, nofollow',
    ogTitle: title,
    ogDescription: description,
    ogUrl: url,
    ogType: 'website',
  };
}

function upsertMetaTag(attrName: 'name' | 'property', attrValue: string, content: string): void {
  if (typeof document === 'undefined' || !document.head) return;
  let el = document.head.querySelector<HTMLMetaElement>(`meta[${attrName}="${attrValue}"]`);
  if (!el) {
    el = document.createElement('meta');
    el.setAttribute(attrName, attrValue);
    document.head.appendChild(el);
  }
  el.setAttribute('content', content);
}

function upsertCanonicalLink(href: string): void {
  if (typeof document === 'undefined' || !document.head) return;
  let link = document.head.querySelector<HTMLLinkElement>('link[rel="canonical"]');
  if (!link) {
    link = document.createElement('link');
    link.setAttribute('rel', 'canonical');
    document.head.appendChild(link);
  }
  link.setAttribute('href', href);
}

export function applyRouteSeo(pathname: string, siteUrl?: string): RouteSeoMeta {
  const meta = getRouteSeoMeta(pathname, siteUrl);
  if (typeof document !== 'undefined') {
    document.title = meta.title;
    upsertMetaTag('name', 'description', meta.description);
    upsertMetaTag('name', 'robots', meta.robots);
    upsertCanonicalLink(meta.canonicalUrl);
    upsertMetaTag('property', 'og:title', meta.ogTitle);
    upsertMetaTag('property', 'og:description', meta.ogDescription);
    upsertMetaTag('property', 'og:url', meta.ogUrl);
    upsertMetaTag('property', 'og:type', meta.ogType);
    upsertMetaTag('name', 'twitter:title', meta.ogTitle);
    upsertMetaTag('name', 'twitter:description', meta.ogDescription);
  }
  return meta;
}
