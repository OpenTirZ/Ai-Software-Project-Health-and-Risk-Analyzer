import type { ReactNode } from 'react';
import { Navigate, useLocation } from 'react-router-dom';

interface ProtectedRouteProps {
  isLoading: boolean;
  isAuthenticated: boolean;
  userRole?: string;
  requiredRole?: string;
  children: ReactNode;
}

/** Waits for session restoration before deciding whether a route is accessible. */
export function ProtectedRoute({
  isLoading,
  isAuthenticated,
  userRole,
  requiredRole,
  children,
}: ProtectedRouteProps) {
  const location = useLocation();

  if (isLoading) {
    return (
      <main className="app-canvas grid min-h-dvh place-items-center px-5 py-8">
        <div role="status" className="flex w-full max-w-md flex-col items-center text-center">
          <svg aria-hidden="true" viewBox="0 0 240 96" className="mb-6 w-56 max-w-full text-brand-teal sm:w-64" fill="none">
            <path d="M16 24H224 M8 48H232 M16 72H224 M48 12V84 M96 8V88 M144 8V88 M192 12V84" stroke="currentColor" opacity=".12" strokeDasharray="1 5" strokeLinecap="round" />
            <g stroke="currentColor" strokeWidth="3" strokeLinecap="round" strokeLinejoin="round">
              <path d="M12 68H56Q62 68 66 62L84 38Q88 32 93 38L111 57Q115 62 120 56L151 22Q155 18 160 22L176 34Q181 38 187 35L207 26H228" opacity=".22" />
              <path className="session-trace" pathLength="100" d="M12 68H56Q62 68 66 62L84 38Q88 32 93 38L111 57Q115 62 120 56L151 22Q155 18 160 22L176 34Q181 38 187 35L207 26H228" />
            </g>
            <circle cx="228" cy="26" r="8" fill="currentColor" opacity=".12" />
            <circle cx="228" cy="26" r="3" fill="currentColor" />
          </svg>
          <h1 className="text-balance text-2xl font-semibold tracking-tight text-brand-teal-deep sm:text-3xl">Getting your workspace ready…</h1>
        </div>
      </main>
    );
  }

  if (!isAuthenticated) {
    return <Navigate to="/login" replace state={{ from: location }} />;
  }

  if (requiredRole && userRole !== requiredRole) {
    return <Navigate to="/projects" replace />;
  }

  return <>{children}</>;
}
