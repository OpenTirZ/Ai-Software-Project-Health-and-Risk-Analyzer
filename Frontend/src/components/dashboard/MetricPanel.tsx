import type { FC, ReactNode } from 'react';

export const getStatusBadge = (status: string) => {
  switch (status) {
    case 'Good':
    case 'Low':
      return 'border-[#86EFAC] bg-[#DCFCE7] text-[#15803D]';
    case 'Caution':
    case 'Medium':
      return 'border-amber-200 bg-amber-50 text-amber-800';
    case 'At Risk':
    case 'High':
      return 'border-[#F8A9A9] bg-[#FEE2E2] text-[#CC1F2E]';
    default:
      return 'border-slate-200 bg-slate-50 text-slate-600';
  }
};

export const Panel: FC<{
  title: string;
  subtitle?: string;
  action?: ReactNode;
  className?: string;
  children: ReactNode;
}> = ({ title, subtitle, action, className = '', children }) => (
  <section
    className={`flex flex-col rounded-2xl border bg-white p-5 sm:p-6 ${className}`}
    style={{ borderColor: '#9ED4C8' }}
  >
    <header className="flex items-start justify-between gap-3">
      <div className="min-w-0">
        <h2 className="font-display text-lg font-semibold leading-tight text-slate-900">
          {title}
        </h2>
        {subtitle && (
          <p className="mt-1 text-xs text-slate-500">{subtitle}</p>
        )}
      </div>
      {action}
    </header>
    <div className="mt-5 flex min-h-0 flex-1 flex-col">{children}</div>
  </section>
);

export const MetricPanel: FC<{
  title: string;
  indicator?: { score: number | null; status: string };
  loading: boolean;
  children: ReactNode;
}> = ({ title, indicator, loading, children }) => (
  <Panel title={title} className="min-w-0 xl:col-span-6" action={!loading && indicator && (
    <span className={`rounded-full border px-2 py-1 text-xs font-semibold ${getStatusBadge(indicator.status)}`}>
      {indicator.status}
    </span>
  )}>
    {loading ? (
      <div role="status" aria-label={`Loading ${title}`} className="h-20 rounded-xl bg-slate-100 motion-safe:animate-pulse" />
    ) : !indicator ? (
      <p className="text-sm text-slate-600">Unable to load this metric.</p>
    ) : (
      <div className="space-y-4 text-sm text-slate-700">
        {indicator.score != null && <p className="font-display text-2xl font-bold">{indicator.score}<span className="text-sm font-normal"> / 100</span></p>}
        {children}
      </div>
    )}
  </Panel>
);
