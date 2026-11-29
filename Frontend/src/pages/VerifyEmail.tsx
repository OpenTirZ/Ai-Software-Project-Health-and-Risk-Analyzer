import React, { useEffect, useState } from 'react';
import { useSearchParams, useNavigate } from 'react-router-dom';
import { CheckCircle2, AlertCircle, Loader2, ArrowRight, Mail, RefreshCw } from 'lucide-react';
import { authApi } from '../services/api';
import type { PageView } from '../types';

interface VerifyEmailProps {
  onNavigate?: (view: PageView) => void;
}

export const VerifyEmail: React.FC<VerifyEmailProps> = ({ onNavigate }) => {
  const [searchParams] = useSearchParams();
  const navigate = useNavigate();
  const token = searchParams.get('token');

  const [status, setStatus] = useState<'loading' | 'success' | 'error'>('loading');
  const [message, setMessage] = useState<string>('');
  const [resendEmail, setResendEmail] = useState<string>('');
  const [isResending, setIsResending] = useState<boolean>(false);
  const [resendMessage, setResendMessage] = useState<{ type: 'success' | 'error'; text: string } | null>(null);

  useEffect(() => {
    if (!token || !token.trim()) {
      setStatus('error');
      setMessage('No verification token provided. Please ensure you clicked the full link sent to your email.');
      return;
    }

    let isMounted = true;
    authApi.verifyEmail(token)
      .then((res) => {
        if (isMounted) {
          setStatus('success');
          setMessage(res.message || 'Your email address has been successfully verified!');
        }
      })
      .catch((err: any) => {
        if (isMounted) {
          setStatus('error');
          setMessage(err.message || 'Verification failed. The link may have expired or is invalid.');
        }
      });

    return () => {
      isMounted = false;
    };
  }, [token]);

  const handleResend = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!resendEmail.trim()) {
      setResendMessage({ type: 'error', text: 'Please enter your email address.' });
      return;
    }
    setIsResending(true);
    setResendMessage(null);
    try {
      const res = await authApi.resendVerification(resendEmail.trim());
      setResendMessage({ type: 'success', text: res.message || 'Verification link sent! Please check your inbox.' });
    } catch (err: any) {
      setResendMessage({ type: 'error', text: err.message || 'Failed to resend verification link.' });
    } finally {
      setIsResending(false);
    }
  };

  const handleGoToLogin = () => {
    if (onNavigate) {
      onNavigate('login');
    } else {
      navigate('/login');
    }
  };

  return (
    <main className="flex min-h-screen w-full flex-col app-canvas md:flex-row">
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
            Account Security
          </p>
          <h1 className="!text-white text-3xl font-bold leading-tight tracking-tight sm:text-4xl lg:text-5xl">
            Identity verified.
            <span className="mt-1 block text-[#CDEFE6]">
              Platform secured.
            </span>
          </h1>
          <p className="mt-5 max-w-md text-sm leading-7 text-white/80 sm:text-base">
            Email verification ensures secure access to software telemetry, engineering metrics, and risk intelligence.
          </p>
        </div>

        <p className="text-xs text-white/60">
          Software Project Health &amp; Risk Analyzer
        </p>
      </section>

      <section className="flex flex-1 items-center justify-center p-5 sm:p-8 lg:p-12">
        <div className="w-full max-w-md rounded-xl border border-[#9ED4C8] bg-white p-6 sm:p-9 shadow-sm">
          {status === 'loading' && (
            <div className="text-center py-8">
              <div className="mx-auto flex h-16 w-16 items-center justify-center rounded-full bg-[#0F4C47]/10 text-[#0F4C47] mb-5">
                <Loader2 className="h-8 w-8 animate-spin" />
              </div>
              <h2 className="text-2xl font-bold text-[#0E2A2A] mb-2">Verifying Email Address</h2>
              <p className="text-sm text-slate-600">
                Please wait while we validate your verification token...
              </p>
            </div>
          )}

          {status === 'success' && (
            <div className="text-center py-4">
              <div className="mx-auto flex h-16 w-16 items-center justify-center rounded-full bg-emerald-100 text-emerald-600 mb-5">
                <CheckCircle2 className="h-10 w-10" />
              </div>
              <h2 className="text-2xl font-bold text-[#0E2A2A] mb-2">Email Verified Successfully</h2>
              <p className="text-sm text-slate-600 mb-6 leading-relaxed">
                {message || 'Your account has been successfully verified. You can now log in to access your projects and telemetry reports.'}
              </p>
              <button
                type="button"
                onClick={handleGoToLogin}
                className="w-full inline-flex items-center justify-center gap-2 rounded-lg bg-[#0F4C47] px-5 py-3.5 text-sm font-semibold text-white shadow-sm hover:bg-[#0B6B63] transition-colors focus:outline-none focus:ring-2 focus:ring-[#0F4C47] focus:ring-offset-2"
              >
                <span>Continue to Sign In</span>
                <ArrowRight className="h-4 w-4" />
              </button>
            </div>
          )}

          {status === 'error' && (
            <div className="py-2">
              <div className="text-center mb-6">
                <div className="mx-auto flex h-16 w-16 items-center justify-center rounded-full bg-red-100 text-[#CC1F2E] mb-5">
                  <AlertCircle className="h-10 w-10" />
                </div>
                <h2 className="text-2xl font-bold text-[#0E2A2A] mb-2">Verification Failed</h2>
                <p className="text-sm text-slate-600 leading-relaxed">
                  {message}
                </p>
              </div>

              <div className="mt-6 border-t border-slate-200 pt-6">
                <h3 className="text-sm font-semibold text-slate-900 mb-2">Need a new verification link?</h3>
                <p className="text-xs text-slate-500 mb-4">
                  Enter your email address below and we'll dispatch a fresh verification link to your inbox.
                </p>

                {resendMessage && (
                  <div
                    className={`mb-4 rounded-lg p-3 text-xs flex items-center gap-2 ${
                      resendMessage.type === 'success'
                        ? 'bg-emerald-50 text-emerald-700 border border-emerald-200'
                        : 'bg-red-50 text-red-700 border border-red-200'
                    }`}
                  >
                    {resendMessage.type === 'success' ? (
                      <CheckCircle2 className="h-4 w-4 shrink-0" />
                    ) : (
                      <AlertCircle className="h-4 w-4 shrink-0" />
                    )}
                    <span>{resendMessage.text}</span>
                  </div>
                )}

                <form onSubmit={handleResend} className="space-y-3">
                  <div className="flex items-center rounded-lg border border-[#9ED4C8] bg-white px-3 py-2.5 focus-within:ring-2 focus-within:ring-[#0B6B63]/20">
                    <Mail className="h-4 w-4 text-slate-400 mr-2 shrink-0" />
                    <input
                      type="email"
                      value={resendEmail}
                      onChange={(e) => setResendEmail(e.target.value)}
                      placeholder="name@example.com"
                      className="w-full text-sm outline-none bg-transparent"
                    />
                  </div>
                  <button
                    type="submit"
                    disabled={isResending}
                    className="w-full inline-flex items-center justify-center gap-2 rounded-lg bg-[#0F4C47] px-4 py-2.5 text-xs font-semibold text-white shadow-sm hover:bg-[#0B6B63] transition-colors disabled:opacity-60"
                  >
                    {isResending ? (
                      <>
                        <Loader2 className="h-3.5 w-3.5 animate-spin" />
                        <span>Sending Link...</span>
                      </>
                    ) : (
                      <>
                        <RefreshCw className="h-3.5 w-3.5" />
                        <span>Resend Verification Link</span>
                      </>
                    )}
                  </button>
                </form>

                <div className="mt-5 text-center">
                  <button
                    type="button"
                    onClick={handleGoToLogin}
                    className="text-xs font-semibold text-[#0B6B63] hover:underline"
                  >
                    Back to Sign In
                  </button>
                </div>
              </div>
            </div>
          )}
        </div>
      </section>
    </main>
  );
};
