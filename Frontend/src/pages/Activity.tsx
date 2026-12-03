import React, { useState, useEffect } from 'react';
import type { PageView, ActivityTab } from '../types';
import {
  dataSyncApi,
  type ProjectResponse,
} from '../services/api';
import {
  GitCommit,
  GitPullRequest,
  AlertCircle,
  Search,
  RefreshCw,
  ArrowLeft,
  ExternalLink,
} from 'lucide-react';

interface ActivityProps {
  project: ProjectResponse | null;
  onNavigate: (view: PageView) => void;
}

const getPRState = (pr: { state?: string; merged_at?: string | null; merged?: boolean }) =>
  pr.merged_at || pr.merged === true ? 'merged' : String(pr.state || 'open').toLowerCase();

function useActivityPage(projectId: string | undefined, tab: ActivityTab) {
  const [criteria, setCriteria] = useState({ page: 1, search: '', state: 'all', revision: 0 });
  const [data, setData] = useState<Awaited<ReturnType<typeof dataSyncApi.getActivityPage>>>();
  const [error, setError] = useState('');
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    if (!projectId) return;
    const controller = new AbortController();
    setLoading(true);
    setError('');
    const load = async () => {
      try {
        const result = await dataSyncApi.getActivityPage(projectId, tab, criteria.page, criteria.search, criteria.state, controller.signal);
        if (!controller.signal.aborted) setData(result);
      } catch (err) {
        if (!controller.signal.aborted) setError(err instanceof Error ? err.message : 'Could not load activity.');
      } finally {
        if (!controller.signal.aborted) setLoading(false);
      }
    };
    const timer = window.setTimeout(load, criteria.search ? 200 : 0);
    return () => {
      controller.abort();
      window.clearTimeout(timer);
    };
  }, [projectId, tab, criteria]);

  return {
    data, error, loading, criteria,
    setPage: (page: number) => setCriteria(previous => ({ ...previous, page })),
    setSearch: (search: string) => setCriteria(previous => ({ ...previous, search, page: 1 })),
    setStatus: (state: string) => setCriteria(previous => ({ ...previous, state, page: 1 })),
    refresh: () => setCriteria(previous => ({ ...previous, page: 1, revision: previous.revision + 1 })),
  };
}

export const Activity: React.FC<ActivityProps> = props => <ProjectActivity key={props.project?.id} {...props} />;

const ProjectActivity: React.FC<ActivityProps> = ({ project, onNavigate }) => {
  const [activeTab, setActiveTab] = useState<ActivityTab>('commits');
  const commits = useActivityPage(project?.id, 'commits');
  const prs = useActivityPage(project?.id, 'pull-requests');
  const issues = useActivityPage(project?.id, 'issues');
  const current = { commits, 'pull-requests': prs, issues }[activeTab];
  const { loading: isLoading, error: loadError } = current;
  const searchQuery = current.criteria.search;
  const prStatus = prs.criteria.state;
  const issueStatus = issues.criteria.state;
  const [isSyncing, setIsSyncing] = useState(false);
  const [syncFeedback, setSyncFeedback] = useState<string | null>(null);

  const handleSyncCurrent = async () => {
    if (!project?.id) return;

    setIsSyncing(true);
    setSyncFeedback(`Syncing latest ${activeTab.replace('-', ' ')} from GitHub...`);

    try {
      if (activeTab === 'commits') {
        await dataSyncApi.syncCommits(
          project.id,
          project.default_branch || 'main',
        );
        setSyncFeedback('Commits synchronized successfully!');
      } else if (activeTab === 'pull-requests') {
        await dataSyncApi.syncPRs(project.id);
        setSyncFeedback('Pull Requests synchronized successfully!');
      } else if (activeTab === 'issues') {
        await dataSyncApi.syncIssues(project.id);
        setSyncFeedback('Issues synchronized successfully!');
      }

      current.refresh();
      setTimeout(() => setSyncFeedback(null), 3500);

    } catch (err: any) {
      const status =
        err.status ||
        Number(err.message?.match(/\((\d{3})\)$/)?.[1]);

      let message = err.message || 'Synchronization failed.';

      if (status === 403) {
        message = 'You do not have permission to sync this data. Please check your project role and membership.';
      } else if (status === 404) {
        message = 'The requested project or GitHub repository could not be found.';
      } else if (status === 429) {
        message = 'GitHub API rate limit exceeded. Please try again later.';
      }

      setSyncFeedback(`Sync failed: ${message}`);
      setTimeout(() => setSyncFeedback(null), 5000);
    } finally {
      setIsSyncing(false);
    }
  };

  if (!project) {
    return (
      <div className="mx-auto max-w-4xl p-8 text-center">
        <div className="rounded-xl border border-[#9ED4C8] bg-white p-8">
          <p className="text-sm text-[#3F5F5C]">
            Please select an active project to view activity telemetry.
          </p>
          <button
            onClick={() => onNavigate('projects')}
            className="mt-4 rounded-lg bg-[#0B6B63] px-4 py-2 text-sm font-semibold text-white hover:bg-[#084F49] focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-[#0B6B63]"
          >
            View Projects
          </button>
        </div>
      </div>
    );
  }

  const tabs = [
    {
      id: 'commits' as const,
      label: 'Commits',
      count: commits.data?.total ?? '…',
      icon: GitCommit,
    },
    {
      id: 'pull-requests' as const,
      label: 'Pull Requests',
      count: prs.data?.total ?? '…',
      icon: GitPullRequest,
    },
    {
      id: 'issues' as const,
      label: 'Issues',
      count: issues.data?.total ?? '…',
      icon: AlertCircle,
    },
  ];

  const emptyState = (
    icon: React.ElementType,
    message: string,
  ) => {
    const Icon = icon;

    return (
      <div className="px-6 py-14 text-center">
        <div className="mx-auto flex h-12 w-12 items-center justify-center rounded-full bg-[#CDEFE6] text-[#0B6B63]">
          <Icon className="h-6 w-6" />
        </div>
        <p className="mt-4 text-sm font-medium text-[#3F5F5C]">
          {message}
        </p>
      </div>
    );
  };

  const stateBadge = (state: string, kind: 'pr' | 'issue') => {
    const normalized = state.toLowerCase();

    let styles = 'border-[#9ED4C8] bg-[#EAF8F3] text-[#3F5F5C]';

    if (normalized === 'open') {
      styles = 'border-[#0B6B63]/20 bg-[#0B6B63]/5 text-[#0B6B63]';
    } else if (normalized === 'merged') {
      styles = 'border-[#9ED4C8] bg-[#CDEFE6] text-[#0B6B63]';
    } else if (normalized === 'closed') {
      styles =
        kind === 'pr'
          ? 'border-[#CC1F2E]/20 bg-[#CC1F2E]/5 text-[#CC1F2E]'
          : 'border-[#9ED4C8] bg-[#EAF8F3] text-[#3F5F5C]';
    }

    return (
      <span
        className={`inline-flex shrink-0 rounded-md border px-2 py-1 text-[10px] font-bold uppercase ${styles}`}
      >
        {normalized}
      </span>
    );
  };

  const githubLink = (url?: string) => {
    if (!url) return null;

    return (
      <a
        href={url}
        target="_blank"
        rel="noreferrer"
        className="inline-flex shrink-0 items-center gap-1.5 rounded-md px-2 py-1.5 text-xs font-semibold text-[#0B6B63] hover:bg-[#CDEFE6] focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-[#0B6B63]"
      >
        GitHub
        <ExternalLink className="h-3.5 w-3.5" />
      </a>
    );
  };

  return (
    <div className="mx-auto max-w-7xl space-y-6 p-5 md:p-8">

      <div className="flex flex-col justify-between gap-4 sm:flex-row sm:items-center">
        <div>
          <button
            onClick={() => onNavigate('overview')}
            className="mb-2 inline-flex items-center gap-1.5 text-sm font-medium text-[#5F7C79] hover:text-[#0B6B63] focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-[#0B6B63]"
          >
            <ArrowLeft className="h-4 w-4" />
            Back to Project Overview
          </button>

          <h1 className="text-2xl font-bold tracking-tight text-[#0E2A2A] md:text-3xl">
            Activity Telemetry
          </h1>

          <p className="mt-1 text-sm text-[#3F5F5C]">
            Raw ingested GitHub telemetry for{' '}
            <span className="font-semibold text-[#0E2A2A]">
              {project.name}
            </span>
            .
          </p>
        </div>

        <button
          onClick={handleSyncCurrent}
          disabled={isSyncing}
          className="w-full sm:w-auto inline-flex shrink-0 items-center justify-center gap-2 rounded-lg bg-[#0B6B63] px-4 py-2.5 text-sm font-semibold text-white hover:bg-[#084F49] disabled:cursor-not-allowed disabled:opacity-60 focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-[#0B6B63]"
        >
          <RefreshCw className="h-4 w-4" />
          {isSyncing
            ? 'Synchronizing...'
            : `Sync ${activeTab.replace('-', ' ')}`}
        </button>
      </div>

      {syncFeedback && (
        <div
          role="status"
          className="rounded-lg border border-[#9ED4C8] bg-white px-4 py-3 text-sm text-[#3F5F5C]"
        >
          {syncFeedback}
        </div>
      )}

      {loadError && (
        <div
          role="alert"
          className="flex items-center gap-2 rounded-lg border border-[#CC1F2E]/30 bg-[#CC1F2E]/5 px-4 py-3 text-sm text-[#CC1F2E]"
        >
          <AlertCircle className="h-4 w-4 shrink-0" />
          <span>{loadError}</span>
          <button onClick={current.refresh} className="underline">Retry</button>
        </div>
      )}

      <div className="flex flex-col justify-between gap-4 lg:flex-row lg:items-center">
        <div
          className="grid grid-cols-3 gap-1 rounded-lg border border-[#9ED4C8] bg-white p-1"
          aria-label="Activity type"
        >
          {tabs.map((tab) => {
            const Icon = tab.icon;
            const isActive = activeTab === tab.id;

            return (
              <button
                key={tab.id}
                onClick={() => {
                  setActiveTab(tab.id);
                }}
                aria-pressed={isActive}
                className={`flex min-w-0 items-center justify-center gap-2 rounded-md px-3 py-2.5 text-xs font-semibold sm:text-sm ${
                  isActive
                    ? 'bg-[#0B6B63] text-white'
                    : 'text-[#3F5F5C] hover:bg-[#CDEFE6] hover:text-[#0B6B63]'
                }`}
              >
                <Icon className="h-4 w-4 shrink-0" />
                <span>{tab.label}</span>
                <span className="tabular-nums opacity-80">
                  {tab.count}
                </span>
              </button>
            );
          })}
        </div>

        <div className="flex w-full items-center gap-2 rounded-lg border border-[#9ED4C8] bg-white px-3 py-2.5 lg:max-w-sm">
          <Search className="h-4 w-4 shrink-0 text-[#5F7C79]" />
          <input
            type="text"
            value={searchQuery}
            onChange={(e) => current.setSearch(e.target.value)}
            placeholder={`Search ${activeTab.replace('-', ' ')}...`}
            aria-label={`Search ${activeTab.replace('-', ' ')}`}
            className="w-full bg-transparent text-sm text-[#0E2A2A] outline-none placeholder:text-[#5F7C79]"
          />
        </div>
      </div>

      {isLoading && (
        <div className="rounded-lg border border-[#9ED4C8] bg-white px-4 py-3 text-sm text-[#5F7C79]">
          Loading {activeTab.replace('-', ' ')}...
        </div>
      )}

      {activeTab === 'commits' && (
        <section className="overflow-hidden rounded-xl border border-[#9ED4C8] bg-white">
          <div className="border-b border-[#9ED4C8] px-5 py-4">
            <h2 className="text-sm font-semibold text-[#0E2A2A]">
              Commit History
            </h2>
            <p className="mt-1 text-xs text-[#5F7C79]">
              Repository commits and their authors.
            </p>
          </div>

          {isLoading || loadError ? null : !current.data?.items.length ? (
            emptyState(
              GitCommit,
              searchQuery
                ? 'No commits match your search.'
                : 'No commits found. Use Sync Commits to retrieve commit history from GitHub.',
            )
          ) : (
            <div className="divide-y divide-[#9ED4C8]">
              {current.data.items.map((c, i) => {
                const authorName =
                  (typeof c.author === 'string' ? c.author : c.author?.name) ||
                  c.author_name ||
                  c.author?.login ||
                  'Developer';
                const dateStr = c.timestamp || c.date || c.authored_date || c.created_at;
                const shortSha = (c.sha || '').substring(0, 7);

                return (
                  <div
                    key={c._id || c.sha || i}
                    className="flex flex-col justify-between gap-3 px-5 py-4 hover:bg-[#EAF8F3] sm:flex-row sm:items-start"
                  >
                    <div className="min-w-0 space-y-2">
                      <p className="break-words text-sm font-semibold leading-5 text-[#0E2A2A]">
                        {c.message || 'Commit with no message'}
                      </p>

                      <div className="flex flex-wrap items-center gap-x-2 gap-y-1 text-xs text-[#5F7C79]">
                        <span className="font-medium text-[#3F5F5C]">
                          {authorName}
                        </span>
                        <span className="hidden sm:inline">•</span>
                        <span>
                          {dateStr
                            ? new Date(dateStr).toLocaleString()
                            : 'N/A'}
                        </span>
                        {c.branch && (
                          <span className="rounded-md border border-[#9ED4C8] bg-[#EAF8F3] px-2 py-1 font-mono text-[11px] text-[#3F5F5C]">
                            {c.branch}
                          </span>
                        )}
                      </div>
                    </div>

                    {shortSha && (
                      <span className="w-fit shrink-0 rounded-md border border-[#9ED4C8] bg-[#EAF8F3] px-2.5 py-1.5 font-mono text-xs text-[#3F5F5C]">
                        {shortSha}
                      </span>
                    )}
                  </div>
                );
              })}
            </div>
          )}
        </section>
      )}

      {activeTab === 'pull-requests' && (
        <section className="overflow-hidden rounded-xl border border-[#9ED4C8] bg-white">
          <div className="border-b border-[#9ED4C8] px-5 py-4">
            <h2 className="text-sm font-semibold text-[#0E2A2A]">
              Pull Requests
            </h2>
            <div role="group" aria-label="Pull request status" className="mt-3 inline-flex gap-1 rounded-lg border border-[#9ED4C8] p-1">
              {(['all', 'open', 'merged', 'closed'] as const).map(status => (
                <button
                  key={status}
                  type="button"
                  aria-pressed={prStatus === status}
                  onClick={() => prs.setStatus(status)}
                  className={`rounded-md px-3 py-2 text-sm font-semibold capitalize ${prStatus === status ? 'bg-[#0B6B63] text-white' : 'text-[#3F5F5C] hover:bg-[#CDEFE6]'}`}
                >
                  {status}
                </button>
              ))}
            </div>
          </div>

          {isLoading || loadError ? null : !current.data?.items.length ? (
            emptyState(
              GitPullRequest,
              prStatus !== 'all' || searchQuery
                ? 'No pull requests match the selected filters.'
                : 'No pull requests found. Use Sync Pull Requests to retrieve them from GitHub.',
            )
          ) : (
            <div className="divide-y divide-[#9ED4C8]">
              {current.data.items.map((p, i) => {
                const state = getPRState(p);

                return (
                  <div
                    key={p._id || p.number || i}
                    className="flex flex-col justify-between gap-3 px-5 py-4 hover:bg-[#EAF8F3] sm:flex-row sm:items-start"
                  >
                    <div className="min-w-0 space-y-2">
                      <div className="flex flex-wrap items-center gap-2">
                        <span className="font-mono text-xs font-bold text-[#5F7C79]">
                          #{p.number || p.pr_number}
                        </span>
                        <h3 className="break-words text-sm font-semibold text-[#0E2A2A]">
                          {p.title || 'Untitled pull request'}
                        </h3>
                        {stateBadge(state, 'pr')}
                      </div>

                      <p className="text-xs text-[#5F7C79]">
                        Author:{' '}
                        <span className="font-medium text-[#3F5F5C]">
                          {p.author?.login || p.author || 'contributor'}
                        </span>
                        {' • '}Created:{' '}
                        {p.created_at
                          ? new Date(p.created_at).toLocaleDateString()
                          : 'N/A'}
                      </p>
                    </div>

                    {githubLink(p.html_url)}
                  </div>
                );
              })}
            </div>
          )}
        </section>
      )}

      {activeTab === 'issues' && (
        <section className="overflow-hidden rounded-xl border border-[#9ED4C8] bg-white">
          <div className="border-b border-[#9ED4C8] px-5 py-4">
            <h2 className="text-sm font-semibold text-[#0E2A2A]">
              Project Issues
            </h2>
            <div role="group" aria-label="Issue status" className="mt-3 inline-flex gap-1 rounded-lg border border-[#9ED4C8] p-1">
              {(['all', 'open', 'closed'] as const).map(status => (
                <button
                  key={status}
                  type="button"
                  aria-pressed={issueStatus === status}
                  onClick={() => issues.setStatus(status)}
                  className={`rounded-md px-3 py-2 text-sm font-semibold capitalize ${issueStatus === status ? 'bg-[#0B6B63] text-white' : 'text-[#3F5F5C] hover:bg-[#CDEFE6]'}`}
                >
                  {status}
                </button>
              ))}
            </div>
          </div>

          {isLoading || loadError ? null : !current.data?.items.length ? (
            emptyState(
              AlertCircle,
              issueStatus !== 'all' || searchQuery
                ? 'No issues match the selected filters.'
                : 'No issues found. Use Sync Issues to retrieve issue records from GitHub.',
            )
          ) : (
            <div className="divide-y divide-[#9ED4C8]">
              {current.data.items.map((issue, i) => {
                const state = String(issue.state || 'open').toLowerCase();

                return (
                  <div
                    key={issue._id || issue.number || i}
                    className="flex flex-col justify-between gap-3 px-5 py-4 hover:bg-[#EAF8F3] sm:flex-row sm:items-start"
                  >
                    <div className="min-w-0 space-y-2">
                      <div className="flex flex-wrap items-center gap-2">
                        <span className="font-mono text-xs font-bold text-[#5F7C79]">
                          #{issue.number || issue.issue_number}
                        </span>
                        <h3 className="break-words text-sm font-semibold text-[#0E2A2A]">
                          {issue.title || 'Untitled issue'}
                        </h3>
                        {stateBadge(state, 'issue')}
                      </div>

                      <p className="text-xs text-[#5F7C79]">
                        Author:{' '}
                        <span className="font-medium text-[#3F5F5C]">
                          {issue.author?.login || issue.author || 'user'}
                        </span>
                        {' • '}Last updated:{' '}
                        {issue.updated_at
                          ? new Date(issue.updated_at).toLocaleDateString()
                          : 'N/A'}
                      </p>
                    </div>

                    {githubLink(issue.html_url)}
                  </div>
                );
              })}
            </div>
          )}
        </section>
      )}
      {!isLoading && !loadError && current.data && current.data.matched > 50 && (
        <nav aria-label="Activity pagination" className="flex items-center justify-center gap-4 text-sm">
          <button className="rounded-lg border px-3 py-2 disabled:opacity-40" disabled={current.data.page <= 1} onClick={() => current.setPage(current.data!.page - 1)}>Previous</button>
          <span>Page {current.data.page} of {Math.ceil(current.data.matched / 50)}</span>
          <button className="rounded-lg border px-3 py-2 disabled:opacity-40" disabled={current.data.page * 50 >= current.data.matched} onClick={() => current.setPage(current.data!.page + 1)}>Next</button>
        </nav>
      )}
    </div>
  );
};
