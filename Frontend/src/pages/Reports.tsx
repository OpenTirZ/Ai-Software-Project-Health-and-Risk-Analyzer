import React, { useEffect, useState } from 'react';
import { Plus, Download, Eye, CheckCircle, X, Info, Loader2, ShieldAlert } from 'lucide-react';
import { reportApi, type GeneratedReport, type HealthSummaryData, type ProjectResponse } from '../services/api';
import { reportService } from '../services/reportService';
import { ExplanationDrawer } from '../components/reports/ExplanationDrawer';
import { RecommendationCards } from '../components/reports/RecommendationCard';

interface ReportsProps {
  project: ProjectResponse;
  syncRevision: number;
}

type ReportMetrics = Pick<GeneratedReport, 'healthScore' | 'healthStatus' | 'risksCount' | 'bottlenecksCount'>;

function ReportStats({ healthScore, healthStatus, risksCount, bottlenecksCount, bottleneckLabel }: ReportMetrics & { bottleneckLabel: string }) {
  const statusColors: Record<string, string> = {
    Good: 'text-[#0B6B63]', healthy: 'text-[#0B6B63]',
    Caution: 'text-[#B45309]', needs_attention: 'text-[#B45309]',
    'At Risk': 'text-[#CC1F2E]', at_risk: 'text-[#CC1F2E]',
  };
  const healthColor = statusColors[healthStatus ?? ''] ?? 'text-slate-500';
  const stats = [
    { label: 'Project health', value: healthScore == null ? 'Unavailable' : `${healthScore}/100`, color: healthColor },
    { label: 'Flagged risks', value: risksCount ?? 'Unavailable', color: risksCount ? 'text-[#CC1F2E]' : 'text-[#3F5F5C]' },
    { label: bottleneckLabel, value: bottlenecksCount ?? 'Unavailable', color: bottlenecksCount ? 'text-[#B45309]' : 'text-[#3F5F5C]' },
  ];
  return (
    <dl className="grid grid-cols-1 gap-3 sm:grid-cols-3">
      {stats.map(({ label, value, color }) => (
        <div key={label} className="rounded-lg border border-[#9ED4C8] bg-[#EAF8F3] p-4">
          <dt className="text-xs font-semibold uppercase tracking-wide text-[#5F7C79]">{label}</dt>
          <dd className={`mt-1 text-xl font-bold tabular-nums ${color}`}>{value}</dd>
        </div>
      ))}
    </dl>
  );
}

function ReportDetails({ report }: { report: GeneratedReport }) {
  const coveragePct =
    typeof report.coverageRatio === 'number' && Number.isFinite(report.coverageRatio)
      ? Math.round(report.coverageRatio * 100)
      : null;

  return (
    <>
      <div className="space-y-2">
        <p className="text-xs text-[#5F7C79]">
          Generated report health score — LangGraph V3 deterministic weighted heuristic
          {coveragePct !== null && ` · Telemetry coverage: ${coveragePct}%`}
          {report.confidence && ` · Confidence: ${report.confidence}`}
        </p>
        <ReportStats {...report} bottleneckLabel="Bottlenecks · PRs awaiting review" />
      </div>
      <div>
        <h3 className="mb-2 text-xs font-bold uppercase tracking-wide text-[#3F5F5C]">Executive summary</h3>
        <p className="text-sm leading-6 text-[#3F5F5C]">{report.executiveSummary}</p>
      </div>
      <div>
        <h3 className="mb-3 text-xs font-bold uppercase tracking-wide text-[#3F5F5C]">Key actionable recommendations</h3>
        {report.recommendations.length > 0 ? (
          <ul className="space-y-2">
            {report.recommendations.map((action, index) => (
              <li key={index} className="flex items-start gap-3 rounded-lg border border-[#9ED4C8] p-3 text-sm text-[#3F5F5C]">
                <CheckCircle className="mt-0.5 h-4 w-4 shrink-0 text-[#0B6B63]" />
                {action}
              </li>
            ))}
          </ul>
        ) : <p className="text-sm text-[#5F7C79]">No recommendations were recorded for this report.</p>}
      </div>
    </>
  );
}

const GenerationSkeleton: React.FC = () => (
  <div className="space-y-5 animate-pulse">
    <div className="rounded-xl border border-[#9ED4C8] bg-white p-6">
      <div className="flex items-center gap-3 mb-4">
        <Loader2 className="h-5 w-5 animate-spin text-[#0B6B63]" />
        <span className="text-sm font-semibold text-[#0B6B63]">
          Generating Status Report…
        </span>
      </div>
      <div className="space-y-3">
        <div className="h-4 w-3/4 rounded bg-slate-100" />
        <div className="h-4 w-1/2 rounded bg-slate-100" />
        <div className="grid grid-cols-3 gap-3 mt-4">
          {[...Array(3)].map((_, i) => (
            <div key={i} className="h-20 rounded-lg bg-slate-100" />
          ))}
        </div>
        <div className="mt-4 space-y-2">
          {[...Array(3)].map((_, i) => (
            <div key={i} className="h-10 rounded-lg bg-slate-50" />
          ))}
        </div>
      </div>
    </div>
  </div>
);

export function Reports({ project, syncRevision }: ReportsProps) {
  const [reports, setReports] = useState<GeneratedReport[]>([]);
  const [selectedReport, setSelectedReport] = useState<GeneratedReport | null>(null);
  const [loadingHistory, setLoadingHistory] = useState(true);
  const [historyError, setHistoryError] = useState('');
  const [historyAttempt, setHistoryAttempt] = useState(0);
  const [generating, setGenerating] = useState(false);
  const [actionError, setActionError] = useState('');
  const [downloadingPdf, setDownloadingPdf] = useState<string | null>(null);
  const [drawerFlag, setDrawerFlag] = useState<HealthSummaryData['active_flags'][number] | null>(null);
  const [health, setHealth] = useState<HealthSummaryData | null>(null);
  const [healthError, setHealthError] = useState('');
  const [advice, setAdvice] = useState<Awaited<ReturnType<typeof reportService.getBreakdownWithRecommendations>> | null>(null);
  const [adviceError, setAdviceError] = useState('');

  useEffect(() => {
    let active = true;
    setLoadingHistory(true);
    setHistoryError('');
    reportApi.getReports(project.id, project.name)
      .then(items => { if (active) setReports(items); })
      .catch(err => { if (active) setHistoryError(err.message || 'Failed to load report history.'); })
      .finally(() => { if (active) setLoadingHistory(false); });
    return () => { active = false; };
  }, [project.id, project.name, historyAttempt]);

  useEffect(() => {
    let active = true;
    setHealth(null);
    setAdvice(null);
    setHealthError('');
    setAdviceError('');
    setDrawerFlag(null);
    reportService.getHealthFlags(project.id)
      .then(summary => { if (active) setHealth(summary); })
      .catch(err => { if (active) setHealthError(err.message || 'Failed to load current project health.'); });
    reportService.getBreakdownWithRecommendations(project.id)
      .then(result => { if (active) setAdvice(result); })
      .catch(err => { if (active) setAdviceError(err.message || 'Failed to load the metrics breakdown.'); });
    return () => { active = false; };
  }, [project.id, syncRevision]);

  const handleGenerateReport = async () => {
    setGenerating(true);
    setActionError('');
    try {
      const report = await reportApi.generateReport(project.id, project.name);
      setReports(previous => [report, ...previous.filter(item => item.id !== report.id)]);
    } catch (error) {
      setActionError(error instanceof Error ? error.message : 'Failed to generate report.');
    } finally {
      setGenerating(false);
    }
  };

  const handleDownloadPDF = async (report: GeneratedReport) => {
    setDownloadingPdf(report.id);
    setActionError('');
    try {
      await reportService.downloadPDF(project.id, report.id, report);
    } catch (error) {
      setActionError(error instanceof Error ? error.message : 'Failed to download report.');
    } finally {
      setDownloadingPdf(null);
    }
  };

  const bottlenecks = advice?.breakdown.indicators?.bottlenecks;
  return (
    <div className="mx-auto max-w-7xl space-y-6 p-5 md:p-8">
      <div className="flex flex-col items-start justify-between gap-4 sm:flex-row sm:items-center">
        <div>
          <h1 className="text-2xl font-bold tracking-tight text-[#0E2A2A] md:text-3xl">Reports</h1>
          <p className="mt-1 text-sm text-[#3F5F5C]">Project health reports for <strong>{project.name}</strong></p>
        </div>
        <button
          onClick={handleGenerateReport}
          disabled={generating || loadingHistory || project.status === 'archived'}
          className="inline-flex items-center gap-2 rounded-lg bg-[#0B6B63] px-5 py-2.5 text-sm font-semibold text-white hover:bg-[#084F49] disabled:opacity-60"
        >
          {generating ? <Loader2 className="h-4 w-4 animate-spin" /> : <Plus className="h-4 w-4" />}
          {generating ? 'Generating Report…' : 'Generate Status Report'}
        </button>
      </div>
      {actionError && <p role="alert" className="text-sm text-[#CC1F2E]">{actionError}</p>}
      {generating && <GenerationSkeleton />}

      <section aria-label="Current project health" className="space-y-4 rounded-xl border border-[#9ED4C8] bg-white p-5 md:p-7">
        <div>
          <h2 className="text-lg font-bold text-[#0E2A2A]">Current project health</h2>
          <p className="mt-1 text-xs text-[#5F7C79]">
            Dashboard health score — live indicator-based health summary
            {health?.evaluated_at ? ` · Evaluated ${new Date(health.evaluated_at).toLocaleString()}` : ''}
          </p>
        </div>
        {healthError ? <p role="alert" className="text-sm text-[#CC1F2E]">{healthError}</p> : health ? (
          <>
            <ReportStats
              healthScore={health.health_score}
              healthStatus={health.status}
              risksCount={health.health_score == null ? null : health.flags_count?.total}
              bottlenecksCount={bottlenecks?.data_status === 'available' ? bottlenecks.details.aging_prs_count : null}
              bottleneckLabel="Bottlenecks · aging pull requests"
            />
            <p className="text-sm leading-6 text-[#3F5F5C]">{health.summary_statement}</p>
          </>
        ) : <p role="status" className="text-sm text-[#5F7C79]">Loading current health…</p>}
      </section>

      {/* ─── Active Flags (clickable for AI explanation) ─── */}
      {Array.isArray(health?.active_flags) && health.active_flags.length > 0 && (
        <section className="rounded-xl border border-[#9ED4C8] bg-white p-5">
          <div className="flex items-center gap-2 mb-3">
            <ShieldAlert className="h-5 w-5 text-[#CC1F2E]" />
            <h2 className="text-sm font-bold text-[#0E2A2A]">Active Risk Flags</h2>
            <span className="rounded-full bg-red-50 px-2 py-0.5 text-[11px] font-semibold text-red-700">
              {health.active_flags.length}
            </span>
            <span className="ml-auto text-[11px] text-slate-400">
              Click a flag for AI-powered explanation
            </span>
          </div>
          <div className="space-y-2">
            {health.active_flags.map((flag) => {
              const isHigh = flag.severity === 'high';
              const isMed = flag.severity === 'medium';
              return (
                <button
                  key={flag.id}
                  type="button"
                  onClick={() => setDrawerFlag(flag)}
                  className="flex w-full items-center gap-3 rounded-lg border px-4 py-3 text-left transition-colors hover:bg-slate-50"
                  style={{
                    borderColor: isHigh ? '#FECACA' : isMed ? '#FDE68A' : '#BBF7D0',
                    backgroundColor: isHigh ? '#FEF2F2' : isMed ? '#FFFBEB' : '#F0FDF4',
                  }}
                >
                  <Info className="h-4 w-4 shrink-0 text-slate-400" />
                  <div className="min-w-0 flex-1">
                    <span className="text-xs font-semibold text-slate-800 block truncate">
                      {flag.message}
                    </span>
                    <span className="text-[11px] text-slate-500">
                      {flag.type} · {flag.severity}
                    </span>
                  </div>
                  <span
                    className="shrink-0 rounded-full px-2 py-0.5 text-[10px] font-bold uppercase"
                    style={{
                      color: isHigh ? '#991B1B' : isMed ? '#92400E' : '#166534',
                      backgroundColor: isHigh ? '#FEE2E2' : isMed ? '#FEF3C7' : '#DCFCE7',
                    }}
                  >
                    Explain
                  </span>
                </button>
              );
            })}
          </div>
        </section>
      )}

      <section className="rounded-xl border border-[#9ED4C8] bg-white p-5">
        <RecommendationCards recommendations={advice?.recommendations ?? []} isLoading={!advice && !adviceError} error={adviceError} />
      </section>

      <section aria-label="Generated reports" className="space-y-5">
        <h2 className="text-lg font-bold text-[#0E2A2A]">Generated reports</h2>
        {loadingHistory ? <p role="status">Loading report history…</p> : historyError ? (
          <div role="alert" className="flex items-center gap-3 text-sm text-[#CC1F2E]">
            {historyError}
            <button onClick={() => setHistoryAttempt(n => n + 1)} className="font-semibold underline">Retry history</button>
          </div>
        ) : reports.length === 0 && (
          <p className="rounded-xl border border-[#9ED4C8] bg-white p-5 text-sm text-[#3F5F5C]">
            No reports have been generated for {project.name}.
          </p>
        )}
        {reports.map(report => (
          <article key={report.id} className="space-y-6 rounded-xl border border-[#9ED4C8] bg-white p-5 md:p-7">
            <header className="border-b border-[#9ED4C8] pb-4">
              <h3 className="text-lg font-bold text-[#0E2A2A]">{report.title}</h3>
              <p className="mt-1 text-sm font-semibold text-[#3F5F5C]">{report.project}</p>
              <p className="mt-1 text-xs text-[#5F7C79]">Generated on {report.generatedDate}</p>
            </header>
            <ReportDetails report={report} />
            <div className="flex flex-wrap justify-end gap-2 border-t border-[#9ED4C8] pt-4">
              <button
                onClick={() => setSelectedReport(report)}
                className="inline-flex items-center gap-2 rounded-lg border border-[#9ED4C8] bg-white px-4 py-2 text-sm font-semibold text-[#0B6B63] hover:bg-[#CDEFE6] focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-[#0B6B63]"
              >
                <Eye className="h-4 w-4" />
                View Report
              </button>

              <button
                onClick={() => handleDownloadPDF(report)}
                disabled={downloadingPdf === report.id}
                className="inline-flex items-center gap-2 rounded-lg bg-[#0B6B63] px-4 py-2 text-sm font-semibold text-white hover:bg-[#084F49] disabled:opacity-60 focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-[#0B6B63]"
              >
                {downloadingPdf === report.id ? (
                  <Loader2 className="h-4 w-4 animate-spin" />
                ) : (
                  <Download className="h-4 w-4" />
                )}
                {downloadingPdf === report.id ? 'Downloading…' : 'Download PDF'}
              </button>
            </div>
          </article>
        ))}
      </section>

      {selectedReport && (
        <div
          className="fixed inset-0 z-50 flex items-center justify-center bg-[#0E2A2A]/60 p-4"
          onClick={() => setSelectedReport(null)}
        >
          <div
            role="dialog"
            aria-modal="true"
            aria-labelledby="report-modal-title"
            className="max-h-[90vh] w-full max-w-2xl space-y-6 overflow-y-auto rounded-xl border border-[#9ED4C8] bg-white p-5 md:p-7"
            onClick={(event) => event.stopPropagation()}
          >
            <div className="flex items-start justify-between gap-4 border-b border-[#9ED4C8] pb-4">
              <div>
                <h3
                  id="report-modal-title"
                  className="text-lg font-bold text-[#0E2A2A]"
                >
                  {selectedReport.title}
                </h3>
                <p className="mt-1 text-xs text-[#5F7C79]">
                  Target: {selectedReport.project} ·{' '}
                  {selectedReport.generatedDate}
                </p>
              </div>

              <button
                onClick={() => setSelectedReport(null)}
                aria-label="Close report details"
                className="rounded-md p-1.5 text-[#5F7C79] hover:bg-[#CDEFE6] hover:text-[#0B6B63] focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-[#0B6B63]"
              >
                <X className="h-5 w-5" />
              </button>
            </div>

            <ReportDetails report={selectedReport} />
            <div className="flex flex-wrap justify-end gap-2 border-t border-[#9ED4C8] pt-4">
              <button
                onClick={() => setSelectedReport(null)}
                className="rounded-lg border border-[#9ED4C8] bg-white px-4 py-2 text-sm font-semibold text-[#3F5F5C] hover:bg-[#EAF8F3]"
              >
                Close
              </button>

              <button
                onClick={() => handleDownloadPDF(selectedReport)}
                disabled={downloadingPdf === selectedReport.id}
                className="inline-flex items-center gap-2 rounded-lg bg-[#0B6B63] px-4 py-2 text-sm font-semibold text-white hover:bg-[#084F49] disabled:opacity-60"
              >
                {downloadingPdf === selectedReport.id ? (
                  <Loader2 className="h-4 w-4 animate-spin" />
                ) : (
                  <Download className="h-4 w-4" />
                )}
                Export PDF
              </button>
            </div>
          </div>
        </div>
      )}

      <ExplanationDrawer projectId={project.id} flag={drawerFlag} isOpen={drawerFlag !== null} onClose={() => setDrawerFlag(null)} />
    </div>
  );
}
