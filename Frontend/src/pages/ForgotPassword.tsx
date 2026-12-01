import React, { useState } from 'react';
import type { PageView } from '../types';
import {
  Mail,
  AlertCircle,
  CheckCircle2,
  Loader2,
  ArrowLeft,
  KeyRound,
} from 'lucide-react';
import { authApi } from '../services/api';

interface ForgotPasswordProps {
  onNavigate: (view: PageView) => void;
  initialEmail?: string;
}

export const ForgotPassword: React.FC<ForgotPasswordProps> = ({
  onNavigate,
  initialEmail,
}) => {
  const [email, setEmail] = useState(initialEmail || '');
  const [error, setError] = useState<string | null>(null);
  const [apiError, setApiError] = useState<string | null>(null);
  const [isLoading, setIsLoading] = useState(false);
  const [successMessage, setSuccessMessage] = useState<string | null>(null);

  const validate = (): boolean => {
    const emailRegex = /^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$/;
    if (!email.trim()) {
      setError('Email address is required.');
      return false;
    }
    if (!email.includes('@')) {
      setError('Email must include an "@" symbol (e.g. name@domain.com).');
      return false;
    }
    if (!emailRegex.test(email.trim())) {
      setError('Please enter a valid email address.');
      return false;
    }
    setError(null);
    return true;
  };

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setApiError(null);
    setSuccessMessage(null);

    if (!validate()) return;

    setIsLoading(true);
    try {
      const res = await authApi.forgotPassword(email.trim());
      setSuccessMessage(
        res.message || 'If an account exists with that email, a password reset link has been sent to your inbox.'
      );
    } catch (err: any) {
      setApiError(err.message || 'Unable to request password reset. Please try again.');
    } finally {
      setIsLoading(false);
    }
  };

  return (
    <main className="flex min-h-screen w-full flex-col app-canvas md:flex-row">
      {/* Left Brand Panel */}
      <section className="hero-vibrant flex w-full flex-col justify-between p-6 text-white sm:p-10 md:min-h-screen md:w-[43%] md:p-12 lg:p-16">
        <div className="flex items-center gap-4">
          <div className="flex h-16 w-16 items-center justify-center rounded-2xl overflow-hidden bg-white/10 backdrop-blur-md border border-white/20 p-1.5 shadow-lg shadow-black/20">
            <img 
              src="/assets/kavach-logo.png" 
              alt="कVaच Logo" 
              className="w-full h-full object-contain filter drop-shadow-md"
            />
          </div>
          <div>
            <div className="text-2xl sm:text-3xl font-black text-white leading-none tracking-tight flex items-center gap-0.5 mb-1 drop-shadow-[0_2px_4px_rgba(0,0,0,0.9)]">
              <span>क</span><span className="text-[#FF8A95]">Va</span><span>च</span>
            </div>
            <p className="text-xs sm:text-sm font-medium text-[#9ED4C8] leading-tight">
              See the Risks. Strengthen the Project.
            </p>
          </div>
        </div>

        <div className="my-10 max-w-lg md:my-0">
          <p className="mb-3 text-xs font-semibold uppercase tracking-[0.18em] text-[#9ED4C8]">
            Account Recovery
          </p>
          <h1 className="!text-white text-3xl font-bold leading-tight tracking-tight sm:text-4xl lg:text-5xl">
            Regain access to your engineering insights.
          </h1>
          <p className="mt-4 text-sm leading-relaxed text-[#9ED4C8] sm:text-base">
            Forgot your password? We will send a secure reset link to your registered email address.
          </p>
        </div>

        <div className="text-xs text-white/50">
          &copy; {new Date().getFullYear()} KAVACH &bull; Project Health &amp; Risk Intelligence
        </div>
      </section>

      {/* Right Form Panel */}
      <section className="flex flex-1 items-center justify-center p-6 sm:p-10 lg:p-16">
        <div className="w-full max-w-md">
          <div className="mb-8">
            <button
              type="button"
              onClick={() => onNavigate('login')}
              className="mb-4 inline-flex items-center gap-1.5 text-xs font-semibold text-[#0B6B63] hover:text-[#084F49] transition-colors"
            >
              <ArrowLeft className="h-3.5 w-3.5" />
              Back to Sign In
            </button>
            <div className="flex h-12 w-12 items-center justify-center rounded-xl bg-[#EAF8F3] text-[#0B6B63] mb-4">
              <KeyRound className="h-6 w-6" />
            </div>
            <h2 className="text-2xl font-bold tracking-tight text-slate-900">
              Forgot password?
            </h2>
            <p className="mt-2 text-sm text-slate-600">
              Enter your email address and we'll send you a link to reset your password.
            </p>
          </div>

          {successMessage && (
            <div
              role="alert"
              className="mb-6 rounded-lg border border-emerald-300 bg-emerald-50 p-4 text-sm text-emerald-900"
            >
              <div className="flex items-start gap-3">
                <CheckCircle2 className="mt-0.5 h-5 w-5 shrink-0 text-emerald-600" />
                <div className="flex-1">
                  <p className="font-semibold text-emerald-900 mb-1">Check your inbox</p>
                  <p className="text-xs leading-relaxed text-emerald-800">
                    {successMessage}
                  </p>
                  <p className="mt-3 text-xs text-emerald-700">
                    Be sure to check your spam/junk folder if you don't see it within a couple minutes.
                  </p>
                </div>
              </div>
            </div>
          )}

          {apiError && (
            <div
              role="alert"
              className="mb-6 rounded-lg border border-[#CC1F2E]/20 bg-[#CC1F2E]/5 p-4 text-sm text-[#CC1F2E]"
            >
              <div className="flex items-start gap-3">
                <AlertCircle className="mt-0.5 h-5 w-5 shrink-0 text-[#CC1F2E]" />
                <div className="flex-1 text-xs leading-relaxed">
                  {apiError}
                </div>
              </div>
            </div>
          )}

          {!successMessage ? (
            <form onSubmit={handleSubmit} className="space-y-5" noValidate>
              <div>
                <label
                  htmlFor="forgot-email"
                  className="mb-2 block text-sm font-semibold text-slate-900"
                >
                  Email address
                </label>
                <div
                  className={`flex items-center rounded-lg border bg-white focus-within:ring-2 focus-within:ring-[#0B6B63]/15 ${
                    error
                      ? 'border-[#CC1F2E]'
                      : 'border-[#9ED4C8] focus-within:border-[#0B6B63]'
                  }`}
                >
                  <Mail className="ml-4 h-5 w-5 shrink-0 text-slate-400" />
                  <input
                    id="forgot-email"
                    type="email"
                    autoComplete="email"
                    disabled={isLoading}
                    value={email}
                    onChange={(e) => {
                      setEmail(e.target.value);
                      if (error) setError(null);
                    }}
                    placeholder="name@example.com"
                    aria-invalid={Boolean(error)}
                    aria-describedby={error ? 'forgot-email-error' : undefined}
                    className="w-full rounded-lg bg-transparent px-4 py-3.5 text-sm text-slate-900 outline-none placeholder:text-slate-400 disabled:opacity-60"
                  />
                </div>
                {error && (
                  <p
                    id="forgot-email-error"
                    className="mt-2 flex items-center gap-1.5 text-xs font-medium text-[#CC1F2E]"
                  >
                    <AlertCircle className="h-3.5 w-3.5" />
                    {error}
                  </p>
                )}
              </div>

              <button
                type="submit"
                disabled={isLoading}
                className="flex min-h-12 w-full items-center justify-center gap-2 rounded-lg bg-[#0B6B63] px-5 py-3 text-sm font-semibold text-white hover:bg-[#084F49] focus:outline-none focus:ring-2 focus:ring-[#0B6B63] focus:ring-offset-2 disabled:cursor-not-allowed disabled:opacity-60 transition-colors"
              >
                {isLoading ? (
                  <>
                    <Loader2 className="h-4 w-4 animate-spin" />
                    Sending link...
                  </>
                ) : (
                  'Send Reset Link'
                )}
              </button>
            </form>
          ) : (
            <div className="space-y-3">
              <button
                type="button"
                onClick={() => {
                  setSuccessMessage(null);
                  setEmail('');
                }}
                className="w-full rounded-lg border border-slate-200 bg-white px-5 py-3 text-sm font-semibold text-slate-700 hover:bg-slate-50 transition-colors"
              >
                Send to another email
              </button>
              <button
                type="button"
                onClick={() => onNavigate('login')}
                className="w-full rounded-lg bg-[#0B6B63] px-5 py-3 text-sm font-semibold text-white hover:bg-[#084F49] transition-colors"
              >
                Return to Sign In
              </button>
            </div>
          )}

          <div className="mt-8 border-t border-[#9ED4C8] pt-5 text-center text-sm text-slate-600">
            Don't have an account?
            <button
              type="button"
              onClick={() => onNavigate('signup')}
              className="ml-1 font-semibold text-[#0B6B63] hover:underline focus:outline-none focus:ring-2 focus:ring-[#0B6B63] focus:ring-offset-2"
            >
              Sign up
            </button>
          </div>
        </div>
      </section>
    </main>
  );
};

export default ForgotPassword;
