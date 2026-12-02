declare global {
  interface Window {
    dataLayer?: unknown[];
    gtag?: (...args: unknown[]) => void;
    __kavachGaInitializedId?: string;
  }
}

const GA4_ID_PATTERN = /^G-[A-Z0-9]{4,}$/i;

export function resolveGaMeasurementId(explicitId?: string): string | null {
  const raw = (
    explicitId ??
    (import.meta.env?.VITE_GA_MEASUREMENT_ID as string | undefined) ??
    ''
  ).trim();
  if (!raw || !GA4_ID_PATTERN.test(raw)) {
    return null;
  }
  return raw.toUpperCase();
}

function sanitizePathname(pathname: string): string {
  const stripped = (pathname || '/').split('?')[0].split('#')[0].trim();
  if (!stripped) {
    return '/';
  }
  return stripped.startsWith('/') ? stripped : `/${stripped}`;
}

function buildSanitizedPageLocation(cleanPath: string): string {
  if (typeof window !== 'undefined' && window.location) {
    const { origin, protocol, host } = window.location;
    if (origin && origin !== 'null') {
      return `${origin}${cleanPath}`;
    }
    if (protocol && host) {
      return `${protocol}//${host}${cleanPath}`;
    }
  }
  return cleanPath;
}

function findExistingGaScript(measurementId: string): HTMLScriptElement | null {
  if (typeof document === 'undefined' || !document.head) {
    return null;
  }
  const encodedId = encodeURIComponent(measurementId);
  return (
    document.querySelector<HTMLScriptElement>(`script[data-ga4-id="${measurementId}"]`) ||
    document.querySelector<HTMLScriptElement>(
      `script[src*="googletagmanager.com/gtag/js?id=${encodedId}"]`
    )
  );
}

export function initGa4(explicitId?: string): boolean {
  if (typeof window === 'undefined' || typeof document === 'undefined' || !document.head) {
    return false;
  }

  const measurementId = resolveGaMeasurementId(explicitId);
  if (!measurementId) {
    return false;
  }

  try {
    const isAlreadyConfigured =
      window.__kavachGaInitializedId === measurementId &&
      typeof window.gtag === 'function' &&
      Array.isArray(window.dataLayer);

    if (isAlreadyConfigured) {
      return true;
    }

    window.dataLayer = Array.isArray(window.dataLayer) ? window.dataLayer : [];
    if (typeof window.gtag !== 'function') {
      // Standard GA4 gtag wrapper queueing commands into window.dataLayer
      window.gtag = function gtag(...args: unknown[]) {
        window.dataLayer!.push(args);
      };
    }

    const existingScript = findExistingGaScript(measurementId);
    if (existingScript) {
      if (!existingScript.getAttribute('data-ga4-id')) {
        existingScript.setAttribute('data-ga4-id', measurementId);
      }
    } else {
      const script = document.createElement('script');
      script.async = true;
      script.src = `https://www.googletagmanager.com/gtag/js?id=${encodeURIComponent(measurementId)}`;
      script.setAttribute('data-ga4-id', measurementId);
      script.onerror = () => {
        // Ignore network/ad-blocker load failures so analytics never impacts app stability
      };
      document.head.appendChild(script);
    }

    window.gtag('js', new Date());
    window.gtag('config', measurementId, { send_page_view: false });
    window.__kavachGaInitializedId = measurementId;

    return true;
  } catch {
    return false;
  }
}

export function trackPageView(pathname: string, explicitId?: string): void {
  if (typeof window === 'undefined') {
    return;
  }

  const measurementId = resolveGaMeasurementId(explicitId);
  if (!measurementId || typeof window.gtag !== 'function') {
    return;
  }

  try {
    // Strip query parameters/hashes so verification or auth tokens are never sent to GA4
    const cleanPath = sanitizePathname(pathname);
    const pageLocation = buildSanitizedPageLocation(cleanPath);
    const pageTitle =
      typeof document !== 'undefined' && document.title ? document.title : undefined;

    window.gtag('event', 'page_view', {
      page_path: cleanPath,
      page_location: pageLocation,
      page_title: pageTitle,
    });
  } catch {
    // Never let analytics errors propagate into React render/effect lifecycles
  }
}

export function resetGa4ForTests(): void {
  if (typeof window !== 'undefined') {
    delete window.__kavachGaInitializedId;
    delete window.gtag;
    delete window.dataLayer;
  }
  if (typeof document !== 'undefined') {
    document
      .querySelectorAll('script[data-ga4-id], script[src*="googletagmanager.com/gtag/js"]')
      .forEach((node) => node.parentNode?.removeChild(node));
  }
}
