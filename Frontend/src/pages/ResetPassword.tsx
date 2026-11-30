import React, { useState } from 'react';
import { useSearchParams } from 'react-router-dom';
import type { PageView } from '../types';
import {
  Lock,
  AlertCircle,
  CheckCircle2,
  Loader2,
  Eye,
  EyeOff,
  ShieldCheck,
  ArrowRight,
  RefreshCw,
} from 'lucide-react';
import { authApi } from '../services/api';

interface ResetPasswordProps {
  onNavigate: (view: PageView) => void;
  onResetSuccess?: (message: string) => void;
}

export const ResetPassword: React.FC<ResetPasswordProps> = ({
  onNavigate,
  onResetSuccess,
}) => {
  const [searchParams] = useSearchParams();
  const token = searchParams.get('token') || '';

  const [password, setPassword] = useState('');
  const [confirmPassword, setConfirmPassword] = useState('');
  const [showPassword, setShowPassword] = useState(false);
  const [showConfirmPassword, setShowConfirmPassword] = useState(false);

  const [errors, setErrors] = useState<{ password?: string; confirmPassword?: string }>({});
  const [apiError, setApiError] = useState<string | null>(null);
  const [isLoading, setIsLoading] = useState(false);
  const [isSuccess, setIsSuccess] = useState(false);
  const [successMsg, setSuccessMsg] = useState('');

  const validate = (): boolean => {
    const errs: { password?: string; confirmPassword?: string } = {};

    if (!password) {
      errs.password = 'Password is required.';
    } else if (password.length < 8) {
      errs.password = 'Password must be at least 8 characters long.';
    } else if (/\s/.test(password)) {
      errs.password = 'Password cannot contain spaces or whitespace.';
    }

    if (!confirmPassword) {
      errs.confirmPassword = 'Please confirm your new password.';
    } else if (password !== confirmPassword) {
      errs.confirmPassword = 'Passwords do not match.';
    }

    setErrors(errs);
    return Object.keys(errs).length === 0;
  };

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setApiError(null);

    if (!token.trim()) {
      setApiError('Missing reset token. Please open the reset link sent to your email.');
      return;
    }

    if (!validate()) return;

    setIsLoading(true);
    try {
      const res = await authApi.resetPassword(token, password);
      setIsSuccess(true);
      const msg = res.message || 'Your password has been reset successfully! You can now sign in.';
      setSuccessMsg(msg);
      if (onResetSuccess) {
        onResetSuccess(msg);
      }
    } catch (err: any) {
      setApiError(err.message || 'Failed to reset password. The link may have expired or is invalid.');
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
            Security Credentials
          </p>
          <h1 className="!text-white text-3xl font-bold leading-tight tracking-tight sm:text-4xl lg:text-5xl">
            Choose a strong, secure new password.
          </h1>
          <p className="mt-4 text-sm leading-relaxed text-[#9ED4C8] sm:text-base">
            Once saved, your new password will be activated immediately for your account.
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
            <div className="flex h-12 w-12 items-center justify-center rounded-xl bg-[#EAF8F3] text-[#0B6B63] mb-4">
              <ShieldCheck className="h-6 w-6" />
            </div>
            <h2 className="text-2xl font-bold tracking-tight text-slate-900">
              Create new password
            </h2>
            <p className="mt-2 text-sm text-slate-600">
              Your new password must be at least 8 characters long and cannot contain spaces.
            </p>
          </div>

          {!token.trim() && (
            <div
              role="alert"
              className="mb-6 rounded-lg border border-amber-300 bg-amber-50 p-4 text-sm text-amber-900"
            >
              <div className="flex items-start gap-3">
                <AlertCircle className="mt-0.5 h-5 w-5 shrink-0 text-amber-600" />
                <div className="flex-1">
                  <p className="font-semibold text-amber-900 mb-1">Missing Reset Token</p>
                  <p className="text-xs leading-relaxed text-amber-800 mb-3">
                    No password reset token was found in the link. Please request a new password reset email.
                  </p>
                  <button
                    type="button"
                    onClick={() => onNavigate('forgot-password')}
                    className="inline-flex items-center gap-1.5 rounded-md bg-[#0F4C47] px-3 py-1.5 text-xs font-semibold text-white shadow-sm hover:bg-[#0B6B63] transition-colors"
                  >
                    <RefreshCw className="h-3 w-3" />
                    <span>Request new reset link</span>
                  </button>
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
                  <p className="font-semibold text-[#CC1F2E] mb-1">Password Reset Failed</p>
                  <p className="mb-2">{apiError}</p>
                  <button
                    type="button"
                    onClick={() => onNavigate('forgot-password')}
                    className="font-semibold underline hover:text-[#a01622]"
                  >
                    Request a new password reset link &rarr;
                  </button>
                </div>
              </div>
            </div>
          )}

          {isSuccess ? (
            <div className="rounded-xl border border-emerald-300 bg-emerald-50 p-6 text-center">
              <CheckCircle2 className="mx-auto h-12 w-12 text-emerald-600 mb-3" />
              <h3 className="text-lg font-bold text-emerald-950 mb-1">
                Password Reset Complete!
              </h3>
              <p className="text-sm text-emerald-800 mb-6">
                {successMsg}
              </p>
              <button
                type="button"
                onClick={() => onNavigate('login')}
                className="inline-flex w-full items-center justify-center gap-2 rounded-lg bg-[#0B6B63] px-5 py-3 text-sm font-semibold text-white hover:bg-[#084F49] transition-colors"
              >
                <span>Sign In Now</span>
                <ArrowRight className="h-4 w-4" />
              </button>
            </div>
          ) : (
            <form onSubmit={handleSubmit} className="space-y-5" noValidate>
              {/* New Password */}
              <div>
                <label
                  htmlFor="new-password"
                  className="mb-2 block text-sm font-semibold text-slate-900"
                >
                  New password
                </label>
                <div
                  className={`flex items-center rounded-lg border bg-white focus-within:ring-2 focus-within:ring-[#0B6B63]/15 ${
                    errors.password
                      ? 'border-[#CC1F2E]'
                      : 'border-[#9ED4C8] focus-within:border-[#0B6B63]'
                  }`}
                >
                  <Lock className="ml-4 h-5 w-5 shrink-0 text-slate-400" />
                  <input
                    id="new-password"
                    type={showPassword ? 'text' : 'password'}
                    autoComplete="new-password"
                    disabled={isLoading || !token.trim()}
                    value={password}
                    onChange={(e) => {
                      setPassword(e.target.value);
                      if (errors.password) {
                        setErrors((prev) => ({ ...prev, password: undefined }));
                      }
                    }}
                    placeholder="Enter new password (min. 8 characters)"
                    aria-invalid={Boolean(errors.password)}
                    aria-describedby={errors.password ? 'new-password-error' : undefined}
                    className="w-full min-w-0 bg-transparent px-4 py-3.5 text-sm text-slate-900 outline-none placeholder:text-slate-400 disabled:opacity-60"
                  />
                  <button
                    type="button"
                    onClick={() => setShowPassword((v) => !v)}
                    className="mr-3 rounded-md p-1.5 text-slate-500 hover:bg-slate-100 focus:outline-none focus:ring-2 focus:ring-[#0B6B63]"
                    title={showPassword ? 'Hide password' : 'Show password'}
                    aria-label={showPassword ? 'Hide password' : 'Show password'}
                  >
                    {showPassword ? <EyeOff className="h-5 w-5" /> : <Eye className="h-5 w-5" />}
                  </button>
                </div>
                {errors.password && (
                  <p
                    id="new-password-error"
                    className="mt-2 flex items-center gap-1.5 text-xs font-medium text-[#CC1F2E]"
                  >
                    <AlertCircle className="h-3.5 w-3.5" />
                    {errors.password}
                  </p>
                )}
              </div>

              {/* Confirm New Password */}
              <div>
                <label
                  htmlFor="confirm-password"
                  className="mb-2 block text-sm font-semibold text-slate-900"
                >
                  Confirm new password
                </label>
                <div
                  className={`flex items-center rounded-lg border bg-white focus-within:ring-2 focus-within:ring-[#0B6B63]/15 ${
                    errors.confirmPassword
                      ? 'border-[#CC1F2E]'
                      : 'border-[#9ED4C8] focus-within:border-[#0B6B63]'
                  }`}
                >
                  <Lock className="ml-4 h-5 w-5 shrink-0 text-slate-400" />
                  <input
                    id="confirm-password"
                    type={showConfirmPassword ? 'text' : 'password'}
                    autoComplete="new-password"
                    disabled={isLoading || !token.trim()}
                    value={confirmPassword}
                    onChange={(e) => {
                      setConfirmPassword(e.target.value);
                      if (errors.confirmPassword) {
                        setErrors((prev) => ({ ...prev, confirmPassword: undefined }));
                      }
                    }}
                    placeholder="Re-enter your new password"
                    aria-invalid={Boolean(errors.confirmPassword)}
                    aria-describedby={errors.confirmPassword ? 'confirm-password-error' : undefined}
                    className="w-full min-w-0 bg-transparent px-4 py-3.5 text-sm text-slate-900 outline-none placeholder:text-slate-400 disabled:opacity-60"
                  />
                  <button
                    type="button"
                    onClick={() => setShowConfirmPassword((v) => !v)}
                    className="mr-3 rounded-md p-1.5 text-slate-500 hover:bg-slate-100 focus:outline-none focus:ring-2 focus:ring-[#0B6B63]"
                    title={showConfirmPassword ? 'Hide password' : 'Show password'}
                    aria-label={showConfirmPassword ? 'Hide password' : 'Show password'}
                  >
                    {showConfirmPassword ? <EyeOff className="h-5 w-5" /> : <Eye className="h-5 w-5" />}
                  </button>
                </div>
                {errors.confirmPassword && (
                  <p
                    id="confirm-password-error"
                    className="mt-2 flex items-center gap-1.5 text-xs font-medium text-[#CC1F2E]"
                  >
                    <AlertCircle className="h-3.5 w-3.5" />
                    {errors.confirmPassword}
                  </p>
                )}
              </div>

              <button
                type="submit"
                disabled={isLoading || !token.trim()}
                className="flex min-h-12 w-full items-center justify-center gap-2 rounded-lg bg-[#0B6B63] px-5 py-3 text-sm font-semibold text-white hover:bg-[#084F49] focus:outline-none focus:ring-2 focus:ring-[#0B6B63] focus:ring-offset-2 disabled:cursor-not-allowed disabled:opacity-60 transition-colors"
              >
                {isLoading ? (
                  <>
                    <Loader2 className="h-4 w-4 animate-spin" />
                    Resetting password...
                  </>
                ) : (
                  'Change Password'
                )}
              </button>
            </form>
          )}

          <div className="mt-8 border-t border-[#9ED4C8] pt-5 text-center text-sm text-slate-600">
            Remember your password?
            <button
              type="button"
              onClick={() => onNavigate('login')}
              className="ml-1 font-semibold text-[#0B6B63] hover:underline focus:outline-none focus:ring-2 focus:ring-[#0B6B63] focus:ring-offset-2"
            >
              Sign in
            </button>
          </div>
        </div>
      </section>
    </main>
  );
};

export default ResetPassword;
