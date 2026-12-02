import type { DevelopmentMomentumData } from '../../services/api';
import { MetricPanel } from './MetricPanel';

interface Props {
  momentum?: DevelopmentMomentumData;
  loading: boolean;
}

export function DevelopmentMomentumCard({ momentum, loading }: Props) {
  return (
    <MetricPanel title="Development Momentum" indicator={momentum} loading={loading}>
      {momentum && (momentum.score == null ? (
        <p>Insufficient commit history to measure momentum.</p>
      ) : (
        <>
          {[['Last 14 days', momentum.details.commits_last_14_days], ['Previous 14 days', momentum.details.commits_prev_14_days]].map(([label, count]) => (
            <div key={label}>
              <div className="flex justify-between gap-2"><span>{label}</span><strong>{count} commits</strong></div>
              <div aria-hidden="true" className="mt-1 h-2 rounded-full bg-slate-100">
                <div className="h-full rounded-full bg-[#0B6B63]" style={{ width: `${Number(count) / Math.max(1, momentum.details.commits_last_14_days, momentum.details.commits_prev_14_days) * 100}%` }} />
              </div>
            </div>
          ))}
          <p>{momentum.details.active_commit_days_last_30} active days in the last 30 · Days since last commit: {momentum.details.days_since_last_commit ?? '—'}</p>
        </>
      ))}
    </MetricPanel>
  );
}
