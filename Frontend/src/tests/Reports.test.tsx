import React from 'react';
import { render, screen, within } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { afterEach, describe, expect, it, vi } from 'vitest';
import { Reports } from '../pages/Reports';
import type { ProjectResponse } from '../services/api';

const project: ProjectResponse = { id: 'alpha', name: 'API health', description: '', createdAt: '' };
const otherProject = { ...project, id: 'beta', name: 'Billing' };
const summary = (score: number | null, flagged: number) => ({
  health_score: score,
  flags_count: { total: flagged },
  summary_statement: score == null ? 'Insufficient telemetry.' : `Current health is ${score}/100.`,
  active_flags: [],
});
const breakdown = (aging: number | null) => ({
  indicators: {
    bottlenecks: { data_status: aging == null ? 'insufficient_data' : 'available', details: { aging_prs_count: aging } },
  },
  recommendations: aging ? [{ action: 'Review the aging PRs.', category: 'review', priority: 'HIGH' }] : [],
});

afterEach(() => vi.unstubAllGlobals());

describe('project reports', () => {
  it('refreshes current telemetry and keeps generated and reloaded snapshots consistent', async () => {
    const user = userEvent.setup();
    let score = 91;
    let aging = 0;
    let saved = false;
    const date = '2026-09-08T09:00:00Z';
    const health = { score: 47, risk_factors: [{ risk_id: 'backlog' }] };
    const prMetrics = { has_data: true, unreviewed_open_prs: 9 };
    const narrative = 'The review queue grew this week.';
    const actions = ['Assign a reviewer to the oldest open PR.'];

    vi.stubGlobal('fetch', vi.fn(async (url: string) => {
      if (url.endsWith('/health-summary')) return Response.json(summary(score, aging ? 2 : 0));
      if (url.endsWith('/metrics/breakdown')) return Response.json(breakdown(aging));
      if (url.endsWith('/reports/generate')) {
        saved = true;
        return Response.json({ report_id: 'saved', generated_at: date, report: {
          project_health: health, executive_summary: narrative, recommendations: actions,
          pull_request_report: { metrics: prMetrics, bottleneck_prs: [{}] },
        } });
      }
      if (url.endsWith('/reports')) return Response.json({ reports: saved ? [{
        _id: 'saved', generatedAt: date, summary: narrative, risks: health.risk_factors, recommendations: actions,
        metricsSnapshot: { project_health: health, pull_request_report: prMetrics, bottleneck_prs: [{}] },
      }] : [] });
      throw new Error(`Unexpected request ${url}`);
    }));

    const view = render(<Reports project={project} syncRevision={0} />);
    const current = within(screen.getByRole('region', { name: 'Current project health' }));
    expect(await current.findByText('91/100')).toBeVisible();
    expect(current.getAllByText('0')).toHaveLength(2);
    expect(await screen.findByText('No reports have been generated for API health.')).toBeVisible();

    score = 44;
    aging = 6;
    view.rerender(<Reports project={project} syncRevision={1} />);
    expect(await current.findByText('44/100')).toBeVisible();
    expect(await current.findByText('6')).toBeVisible();
    expect(current.getByText('2')).toBeVisible();
    expect(await screen.findByText('Review the aging PRs.')).toBeVisible();

    await user.click(screen.getByRole('button', { name: 'Generate Status Report' }));
    const assertSnapshot = (container: HTMLElement) => {
      const report = within(container);
      for (const value of ['47/100', '1', '9', narrative, actions[0]]) {
        expect(report.getByText(value)).toBeVisible();
      }
      expect(container).toHaveTextContent('API health');
      expect(container).toHaveTextContent('Sep 08, 2026');
    };
    assertSnapshot(await screen.findByRole('article'));
    await user.click(screen.getByRole('button', { name: 'View Report' }));
    assertSnapshot(screen.getByRole('dialog'));
    view.unmount();

    render(<Reports project={project} syncRevision={0} />);
    assertSnapshot(await screen.findByRole('article'));
  });

  it('ignores a previous project response and distinguishes missing telemetry from a zero score', async () => {
    let finish!: (response: Response) => void;
    const delayed = new Promise<Response>(resolve => { finish = resolve; });
    let score: number | null = null;
    vi.stubGlobal('fetch', vi.fn(async (url: string) => {
      if (url.includes('/alpha/health-summary')) return delayed;
      if (url.endsWith('/health-summary')) return Response.json(summary(score, 0));
      if (url.endsWith('/metrics/breakdown')) return Response.json(breakdown(null));
      return Response.json({ reports: [] });
    }));
    const view = render(<Reports key={project.id} project={project} syncRevision={0} />);
    view.rerender(<Reports key={otherProject.id} project={otherProject} syncRevision={0} />);
    finish(Response.json(summary(91, 0)));
    expect(await screen.findByText('Insufficient telemetry.')).toBeVisible();
    expect(screen.getAllByText('Unavailable')).toHaveLength(3);
    expect(screen.queryByText('91/100')).toBeNull();
    expect(screen.queryByText(/core-api-service/)).toBeNull();
    score = 0;
    view.rerender(<Reports key={otherProject.id} project={otherProject} syncRevision={1} />);
    expect(await screen.findByText('0/100')).toBeVisible();
  });

  it('retries a failed history read without generating a report', async () => {
    let reads = 0;
    const fetcher = vi.fn(async (url: string) => {
      if (url.endsWith('/reports') && ++reads === 1) return Response.json({ detail: 'History unavailable' }, { status: 503 });
      if (url.endsWith('/health-summary')) return Response.json(summary(82, 0));
      if (url.endsWith('/metrics/breakdown')) return Response.json(breakdown(0));
      return Response.json({ reports: [] });
    });
    vi.stubGlobal('fetch', fetcher);
    render(<Reports project={project} syncRevision={0} />);
    expect(await screen.findByRole('alert')).toHaveTextContent('History unavailable');
    await userEvent.click(screen.getByRole('button', { name: 'Retry history' }));
    expect(await screen.findByText('No reports have been generated for API health.')).toBeVisible();
    expect(fetcher.mock.calls.some(([url]) => url.endsWith('/generate'))).toBe(false);
  });

  it('shows a descriptive timeout/network error if generating a report fails with Failed to fetch', async () => {
    vi.stubGlobal('fetch', vi.fn(async (url: string) => {
      if (url.endsWith('/reports/generate')) throw new TypeError('Failed to fetch');
      if (url.endsWith('/health-summary')) return Response.json(summary(88, 0));
      if (url.endsWith('/metrics/breakdown')) return Response.json(breakdown(0));
      return Response.json({ reports: [] });
    }));
    render(<Reports project={project} syncRevision={0} />);
    await screen.findByText('No reports have been generated for API health.');
    await userEvent.click(screen.getByRole('button', { name: 'Generate Status Report' }));
    expect(await screen.findByRole('alert')).toHaveTextContent(
      'Unable to reach the backend server or the report request timed out. Please try again.'
    );
  });

  it('distinguishes dashboard summary score from LangGraph V3 report score with coverage and confidence', async () => {
    if (!globalThis.localStorage) {
      vi.stubGlobal('localStorage', { getItem: () => null, setItem: () => {}, removeItem: () => {}, clear: () => {} });
    }
    vi.stubGlobal('fetch', vi.fn(async (url: string) => {
      if (url.endsWith('/health-summary')) return Response.json(summary(55, 2));
      if (url.endsWith('/metrics/breakdown')) return Response.json(breakdown(0));
      if (url.endsWith('/reports')) {
        return Response.json({
          reports: [{
            _id: 'v3-rep',
            generatedAt: '2026-12-03T00:00:00Z',
            summary: 'V3 summary.',
            risks: [{ risk_id: 'inactivity' }, { risk_id: 'concentration' }],
            recommendations: ['Sync PRs and issues.'],
            metricsSnapshot: {
              project_health: {
                score: 24,
                status: 'at_risk',
                confidence: 'low',
                coverage_ratio: 0.4,
                risk_factors: [{ risk_id: 'inactivity' }, { risk_id: 'concentration' }],
              },
              pull_request_report: { has_data: false },
            },
          }],
        });
      }
      throw new Error(`Unexpected request ${url}`);
    }));

    render(<Reports project={project} syncRevision={0} />);

    const current = within(screen.getByRole('region', { name: 'Current project health' }));
    expect(await current.findByText('55/100')).toBeVisible();
    expect(current.getByText(/Dashboard health score — live indicator-based health summary/i)).toBeVisible();

    const generated = within(screen.getByRole('region', { name: 'Generated reports' }));
    expect(await generated.findByText('24/100')).toBeVisible();
    expect(
      generated.getByText(
        /Generated report health score — LangGraph V3 deterministic weighted heuristic · Telemetry coverage: 40% · Confidence: low/i
      )
    ).toBeVisible();
  });
});
