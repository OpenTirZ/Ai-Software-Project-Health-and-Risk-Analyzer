/// <reference types="vitest/jsdom" />
import React, { StrictMode } from 'react';
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import { act, render, screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { App } from '../App';
import {
  initGa4,
  resetGa4ForTests,
  resolveGaMeasurementId,
  trackPageView,
} from '../analytics/ga4';

function getDataLayerEntries(): unknown[][] {
  return (window.dataLayer || []).map((entry) => Array.from(entry as ArrayLike<unknown>));
}

function getPageViewEvents(): Array<{
  page_path?: string;
  page_location?: string;
  page_title?: string;
}> {
  return getDataLayerEntries()
    .filter((args) => args[0] === 'event' && args[1] === 'page_view')
    .map(
      (args) =>
        args[2] as { page_path?: string; page_location?: string; page_title?: string },
    );
}

describe('GA4 integration unit & edge-case coverage', () => {
  beforeEach(() => {
    resetGa4ForTests();
    document.head.innerHTML = '';
    document.title = '';
    vi.unstubAllEnvs();
    vi.restoreAllMocks();
  });

  afterEach(() => {
    resetGa4ForTests();
    vi.unstubAllEnvs();
    vi.unstubAllGlobals();
    vi.restoreAllMocks();
  });

  it('validates and normalizes valid GA4 Measurement IDs and rejects invalid/missing IDs', () => {
    expect(resolveGaMeasurementId('G-PBQX1K7Q0J')).toBe('G-PBQX1K7Q0J');
    expect(resolveGaMeasurementId(' g-pbqx1k7q0j ')).toBe('G-PBQX1K7Q0J');
    expect(resolveGaMeasurementId('')).toBeNull();
    expect(resolveGaMeasurementId('   ')).toBeNull();
    expect(resolveGaMeasurementId('G-BAD')).toBeNull();
    expect(resolveGaMeasurementId('GTM-ABCDEF')).toBeNull();
    expect(resolveGaMeasurementId('UA-123456-1')).toBeNull();
  });

  it('reads VITE_GA_MEASUREMENT_ID from environment and stays disabled when missing', () => {
    vi.stubEnv('VITE_GA_MEASUREMENT_ID', '');
    expect(resolveGaMeasurementId()).toBeNull();
    expect(initGa4()).toBe(false);
    expect(document.head.querySelectorAll('script')).toHaveLength(0);

    vi.stubEnv('VITE_GA_MEASUREMENT_ID', 'G-PBQX1K7Q0J');
    expect(resolveGaMeasurementId()).toBe('G-PBQX1K7Q0J');
    expect(initGa4()).toBe(true);
    expect(document.head.querySelectorAll('script[data-ga4-id="G-PBQX1K7Q0J"]')).toHaveLength(1);
  });

  it('handles non-browser / SSR environments safely without throwing', () => {
    vi.stubGlobal('window', undefined);
    expect(initGa4('G-PBQX1K7Q0J')).toBe(false);
    expect(() => trackPageView('/login', 'G-PBQX1K7Q0J')).not.toThrow();

    vi.unstubAllGlobals();
    vi.stubGlobal('document', undefined);
    expect(initGa4('G-PBQX1K7Q0J')).toBe(false);
  });

  it('injects async Google tag script, initializes dataLayer/gtag once, and sets send_page_view: false', () => {
    expect(initGa4('G-PBQX1K7Q0J')).toBe(true);
    expect(initGa4('G-PBQX1K7Q0J')).toBe(true);

    const scripts = document.head.querySelectorAll('script[data-ga4-id="G-PBQX1K7Q0J"]');
    expect(scripts).toHaveLength(1);
    expect(scripts[0].getAttribute('src')).toBe(
      'https://www.googletagmanager.com/gtag/js?id=G-PBQX1K7Q0J',
    );
    expect((scripts[0] as HTMLScriptElement).async).toBe(true);

    const entries = getDataLayerEntries();
    const jsCalls = entries.filter((args) => args[0] === 'js');
    const configCalls = entries.filter((args) => args[0] === 'config');
    expect(jsCalls).toHaveLength(1);
    expect(jsCalls[0][1]).toBeInstanceOf(Date);
    expect(configCalls).toHaveLength(1);
    expect(configCalls[0]).toEqual(['config', 'G-PBQX1K7Q0J', { send_page_view: false }]);
  });

  it('completes gtag setup instead of false success when script tag already exists without initialized gtag', () => {
    const preExisting = document.createElement('script');
    preExisting.async = true;
    preExisting.src = 'https://www.googletagmanager.com/gtag/js?id=G-PBQX1K7Q0J';
    document.head.appendChild(preExisting);

    expect(window.gtag).toBeUndefined();
    expect(window.__kavachGaInitializedId).toBeUndefined();

    expect(initGa4('G-PBQX1K7Q0J')).toBe(true);
    expect(document.head.querySelectorAll('script[src*="googletagmanager.com/gtag/js"]')).toHaveLength(1);
    expect(preExisting.getAttribute('data-ga4-id')).toBe('G-PBQX1K7Q0J');
    expect(typeof window.gtag).toBe('function');
    expect(window.__kavachGaInitializedId).toBe('G-PBQX1K7Q0J');

    document.title = 'Sign In | Kavach';
    trackPageView('/login', 'G-PBQX1K7Q0J');
    expect(getPageViewEvents()).toEqual([
      {
        page_path: '/login',
        page_location: `${window.location.origin}/login`,
        page_title: 'Sign In | Kavach',
      },
    ]);
  });

  it('strips query parameters and hashes from both page_path and page_location', () => {
    initGa4('G-PBQX1K7Q0J');
    document.title = 'Verify Email';
    trackPageView('/verify-email?token=jwt-secret-123&next=/projects#section', 'G-PBQX1K7Q0J');

    const events = getPageViewEvents();
    expect(events).toHaveLength(1);
    expect(events[0]).toEqual({
      page_path: '/verify-email',
      page_location: `${window.location.origin}/verify-email`,
      page_title: 'Verify Email',
    });
    expect(events[0].page_location).not.toContain('jwt-secret-123');
    expect(events[0].page_location).not.toContain('#section');
  });

  it('does not throw if window.gtag throws or script fails to load', () => {
    initGa4('G-PBQX1K7Q0J');
    const script = document.head.querySelector('script[data-ga4-id="G-PBQX1K7Q0J"]') as HTMLScriptElement;
    expect(() => script.dispatchEvent(new Event('error'))).not.toThrow();

    window.gtag = () => {
      throw new Error('Blocked by extension');
    };
    expect(() => trackPageView('/login', 'G-PBQX1K7Q0J')).not.toThrow();
  });
});

describe('GA4 React StrictMode & SPA router integration', () => {
  beforeEach(() => {
    resetGa4ForTests();
    document.head.innerHTML = '';
    document.title = '';
    localStorage.clear();
    vi.stubEnv('VITE_GA_MEASUREMENT_ID', 'G-PBQX1K7Q0J');
    window.history.replaceState({}, '', '/login');
  });

  afterEach(() => {
    resetGa4ForTests();
    localStorage.clear();
    vi.unstubAllEnvs();
    vi.restoreAllMocks();
  });

  it('emits exactly one initial page_view under React StrictMode and tracks SPA route changes', async () => {
    const user = userEvent.setup();
    render(
      <StrictMode>
        <App />
      </StrictMode>,
    );

    await screen.findByRole('heading', { name: /welcome back/i });

    expect(document.head.querySelectorAll('script[data-ga4-id="G-PBQX1K7Q0J"]')).toHaveLength(1);
    let pageViews = getPageViewEvents();
    expect(pageViews).toHaveLength(1);
    expect(pageViews[0].page_path).toBe('/login');
    expect(pageViews[0].page_location).toBe(`${window.location.origin}/login`);
    expect(pageViews[0].page_title).toContain('Sign In');

    // Navigate via UI button from /login to /signup
    const signUpBtn = screen.getByRole('button', { name: /sign up/i });
    await act(async () => {
      await user.click(signUpBtn);
    });

    await screen.findByLabelText(/full name/i);
    pageViews = getPageViewEvents();
    expect(pageViews).toHaveLength(2);
    expect(pageViews[1].page_path).toBe('/signup');
    expect(pageViews[1].page_location).toBe(`${window.location.origin}/signup`);
    expect(pageViews[1].page_title).toContain('Create Account');
  });

  it('renders cleanly and emits no GA4 scripts or events when Measurement ID is absent', async () => {
    vi.stubEnv('VITE_GA_MEASUREMENT_ID', '');
    render(
      <StrictMode>
        <App />
      </StrictMode>,
    );

    await screen.findByRole('heading', { name: /welcome back/i });
    expect(document.head.querySelectorAll('script[src*="googletagmanager"]')).toHaveLength(0);
    expect(getPageViewEvents()).toHaveLength(0);
  });
});
