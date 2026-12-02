import type { CiCdHealthData } from '../../services/api';
import type { WorkflowActivity } from '../../services/metricService';
import { MetricPanel } from './MetricPanel';

interface Props {
  ci?: CiCdHealthData;
  loading: boolean;
  activity: WorkflowActivity | null;
}

export function CiCdHealthCard({ ci, loading, activity }: Props) {
  return (
    <MetricPanel title="CI/CD Health" indicator={ci} loading={loading}>
      {ci && (
        <>
          {ci.details.total_runs ? (
            <dl className="grid grid-cols-3 gap-2">
              <div><dt>Pass rate</dt><dd className="font-semibold">{ci.details.workflow_success_rate == null ? '—' : `${ci.details.workflow_success_rate}%`}</dd></div>
              <div><dt>Total runs</dt><dd className="font-semibold">{ci.details.total_runs}</dd></div>
              <div><dt>Avg. duration</dt><dd className="font-semibold">{ci.details.average_duration_seconds == null ? '—' : `${Math.round(ci.details.average_duration_seconds)}s`}</dd></div>
            </dl>
          ) : <p>No workflow runs recorded. Sync GitHub Actions to check for runs.</p>}
          {activity && activity.mainFailures >= 2 && (
            <p className="rounded-lg bg-red-50 p-2 text-red-800">{activity.mainFailures} consecutive failures on main.</p>
          )}
          {activity == null ? <p>Recent workflow runs could not be loaded.</p> : activity.recentRuns.length > 0 && (
            <div>
              <h3 className="font-semibold">Recent workflow runs</h3>
              <ul className="mt-1 divide-y divide-slate-100">
                {activity.recentRuns.map(run => (
                  <li key={run.run_id} className="flex justify-between gap-3 py-1">
                    <span className="min-w-0 break-words">{run.workflow_name || 'Workflow'}</span>
                    <span className="shrink-0 capitalize">{(run.conclusion || run.status || 'Unknown').replace(/_/g, ' ')}</span>
                  </li>
                ))}
              </ul>
            </div>
          )}
        </>
      )}
    </MetricPanel>
  );
}
