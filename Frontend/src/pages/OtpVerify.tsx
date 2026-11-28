import React, { useState, useRef, useEffect } from 'react';
import type { PageView } from '../types';
import {
  Mail,
  ShieldCheck,
  AlertCircle,
  Loader2,
  RefreshCw,
  CheckCircle2,
} from 'lucide-react';
import { authApi, type User } from '../services/api';

interface OtpVerifyProps {
  email: string;
  onNavigate: (view: PageView) => void;
  onVerifySuccess: (user: User) => void;
}

const OTP_LENGTH = 6;

export const OtpVerify: React.FC<OtpVerifyProps> = ({
  email,
  onNavigate,
  onVerifySuccess,
}) => {
  const [digits, setDigits] = useState<string[]>(Array(OTP_LENGTH).fill(''));
  const [apiError, setApiError] = useState<string | null>(null);
  const [isVerifying, setIsVerifying] = useState(false);
  const [isResending, setIsResending] = useState(false);
  const [resendCooldown, setResendCooldown] = useState(60);
  const [resendSuccess, setResendSuccess] = useState(false);
  const inputRefs = useRef<Array<HTMLInputElement | null>>(Array(OTP_LENGTH).fill(null));

  // Start the resend cooldown timer on mount
  useEffect(() => {
    if (resendCooldown <= 0) return;
    const timer = setInterval(() => {
      setResendCooldown((prev) => {
        if (prev <= 1) {
          clearInterval(timer);
          return 0;
        }
        return prev - 1;
      });
    }, 1000);
    return () => clearInterval(timer);
  }, []);

  const otp = digits.join('');
  const isOtpComplete = otp.length === OTP_LENGTH && digits.every((d) => /\d/.test(d));

  const handleDigitChange = (index: number, value: string) => {
    // Allow pasting full OTP at once
    if (value.length === OTP_LENGTH && /^\d+$/.test(value)) {
      const newDigits = value.split('');
      setDigits(newDigits);
      setApiError(null);
      inputRefs.current[OTP_LENGTH - 1]?.focus();
      return;
    }

    const digit = value.replace(/\D/g, '').slice(-1);
    const newDigits = [...digits];
    newDigits[index] = digit;
    setDigits(newDigits);
    setApiError(null);

    if (digit && index < OTP_LENGTH - 1) {
      inputRefs.current[index + 1]?.focus();
    }
  };

  const handleKeyDown = (index: number, e: React.KeyboardEvent<HTMLInputElement>) => {
    if (e.key === 'Backspace') {
      if (!digits[index] && index > 0) {
        const newDigits = [...digits];
        newDigits[index - 1] = '';
        setDigits(newDigits);
        inputRefs.current[index - 1]?.focus();
      } else {
        const newDigits = [...digits];
        newDigits[index] = '';
        setDigits(newDigits);
      }
    } else if (e.key === 'ArrowLeft' && index > 0) {
      inputRefs.current[index - 1]?.focus();
    } else if (e.key === 'ArrowRight' && index < OTP_LENGTH - 1) {
      inputRefs.current[index + 1]?.focus();
    }
  };

  const handleVerify = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!isOtpComplete) return;

    setApiError(null);
    setIsVerifying(true);

    try {
      const response = await authApi.verifyOtp(email, otp);
      onVerifySuccess(response.user);
    } catch (err: any) {
      setApiError(err.message || 'OTP verification failed. Please try again.');
      setDigits(Array(OTP_LENGTH).fill(''));
      setTimeout(() => inputRefs.current[0]?.focus(), 50);
    } finally {
      setIsVerifying(false);
    }
  };

  const handleResend = async () => {
    if (resendCooldown > 0 || isResending) return;
    setIsResending(true);
    setApiError(null);
    setResendSuccess(false);

    try {
      await authApi.requestOtp(email);
      setResendSuccess(true);
      setResendCooldown(60);
      setDigits(Array(OTP_LENGTH).fill(''));
      inputRefs.current[0]?.focus();

      // Start cooldown again
      const timer = setInterval(() => {
        setResendCooldown((prev) => {
          if (prev <= 1) {
            clearInterval(timer);
            return 0;
          }
          return prev - 1;
        });
      }, 1000);
    } catch (err: any) {
      setApiError(err.message || 'Failed to resend OTP. Please try again.');
    } finally {
      setIsResending(false);
    }
  };

  const maskedEmail = email.replace(/^(.{2})(.+)(@.+)$/, (_, a, b, c) => {
    return a + b.replace(/./g, '*') + c;
  });

  return (
    <main className="flex min-h-screen w-full flex-col app-canvas md:flex-row">

      {/* Left hero panel */}
      <section className="hero-vibrant flex w-full flex-col justify-between p-6 text-white sm:p-10 md:min-h-screen md:w-[43%] md:p-12 lg:p-16">
        <div className="flex items-center gap-3.5">
          <div className="flex h-12 w-12 items-center justify-center rounded-xl overflow-hidden bg-white/10 backdrop-blur-md border border-white/20 p-1.5 shadow-md">
            <img
              src="/assets/kavach-logo.png"
              alt="कVaच Logo"
              className="w-full h-full object-contain"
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
            Secure verification
          </p>
          <h1 className="!text-white text-3xl font-bold leading-tight tracking-tight sm:text-4xl lg:text-5xl">
            Verify your
            <span className="mt-1 block text-[#FF8A95]">
              identity.
            </span>
          </h1>
          <p className="mt-5 max-w-md text-sm leading-7 text-white/80 sm:text-base">
            We sent a 6-digit code to your email address. Enter it below to complete sign-in.
          </p>
        </div>

        <p className="text-xs text-white/60">
          Software Project Health &amp; Risk Analyzer
        </p>
      </section>

      {/* Right: OTP form */}
      <section className="flex flex-1 items-center justify-center p-5 sm:p-8 lg:p-12">
        <div className="w-full max-w-md rounded-xl border border-[#9ED4C8] bg-white p-6 sm:p-9">

          <div className="mb-7">
            <div className="mb-4 flex h-14 w-14 items-center justify-center rounded-full bg-[#0B6B63]/10">
              <ShieldCheck className="h-7 w-7 text-[#0B6B63]" />
            </div>
            <p className="mb-2 text-xs font-semibold uppercase tracking-wider text-[#0B6B63]">
              Email verification
            </p>
            <h2 className="text-2xl font-bold tracking-tight text-[#0E2A2A] sm:text-3xl">
              Check your email
            </h2>
          </div>

          <div className="mb-6 flex items-start gap-3 rounded-lg bg-[#0B6B63]/5 p-4">
            <Mail className="mt-0.5 h-5 w-5 shrink-0 text-[#0B6B63]" />
            <p className="text-sm text-slate-700">
              A 6-digit code was sent to{' '}
              <span className="font-semibold text-[#0B6B63]">{maskedEmail}</span>
              . Enter it below — it expires in 10 minutes.
            </p>
          </div>

          {resendSuccess && (
            <div className="mb-4 flex items-center gap-2 rounded-lg bg-green-50 px-4 py-3 text-sm font-medium text-green-700 border border-green-200">
              <CheckCircle2 className="h-4 w-4 shrink-0" />
              New OTP sent! Check your inbox.
            </div>
          )}

          {apiError && (
            <div
              role="alert"
              className="mb-4 flex items-start gap-2 rounded-lg bg-red-50 px-4 py-3 text-sm font-medium text-[#CC1F2E] border border-red-200"
            >
              <AlertCircle className="mt-0.5 h-4 w-4 shrink-0" />
              {apiError}
            </div>
          )}

          <form onSubmit={handleVerify} noValidate>
            {/* OTP digit boxes */}
            <div
              className="mb-6 flex justify-between gap-2 sm:gap-3"
              role="group"
              aria-label="One-time password input"
            >
              {digits.map((digit, i) => (
                <input
                  key={i}
                  ref={(el) => { inputRefs.current[i] = el; }}
                  type="text"
                  inputMode="numeric"
                  pattern="\d*"
                  maxLength={OTP_LENGTH}
                  value={digit}
                  disabled={isVerifying}
                  autoFocus={i === 0}
                  onChange={(e) => handleDigitChange(i, e.target.value)}
                  onKeyDown={(e) => handleKeyDown(i, e)}
                  onFocus={(e) => e.target.select()}
                  aria-label={`OTP digit ${i + 1}`}
                  className={`h-13 w-full max-w-[52px] rounded-lg border-2 text-center text-xl font-bold text-slate-900 outline-none transition-colors
                    ${digit ? 'border-[#0B6B63] bg-[#0B6B63]/5' : 'border-[#9ED4C8] bg-white'}
                    focus:border-[#0B6B63] focus:ring-2 focus:ring-[#0B6B63]/20
                    disabled:opacity-50`}
                  style={{ aspectRatio: '1' }}
                />
              ))}
            </div>

            <button
              type="submit"
              disabled={!isOtpComplete || isVerifying}
              className="flex min-h-12 w-full items-center justify-center gap-2 rounded-lg bg-[#0B6B63] px-5 py-3 text-sm font-semibold text-white hover:bg-[#084F49] focus:outline-none focus:ring-2 focus:ring-[#0B6B63] focus:ring-offset-2 disabled:cursor-not-allowed disabled:opacity-50"
            >
              {isVerifying ? (
                <>
                  <Loader2 className="h-4 w-4 animate-spin" />
                  Verifying…
                </>
              ) : (
                'Verify & Sign In'
              )}
            </button>
          </form>

          <div className="mt-5 flex flex-col items-center gap-3 border-t border-[#9ED4C8] pt-5">
            <button
              type="button"
              onClick={handleResend}
              disabled={resendCooldown > 0 || isResending}
              className="flex items-center gap-1.5 text-sm font-medium text-[#0B6B63] hover:underline disabled:cursor-not-allowed disabled:opacity-50 focus:outline-none focus:ring-2 focus:ring-[#0B6B63] rounded"
            >
              {isResending ? (
                <><Loader2 className="h-4 w-4 animate-spin" /> Sending…</>
              ) : (
                <>
                  <RefreshCw className="h-4 w-4" />
                  {resendCooldown > 0 ? `Resend in ${resendCooldown}s` : 'Resend OTP'}
                </>
              )}
            </button>

            <button
              type="button"
              onClick={() => onNavigate('login')}
              className="text-sm text-slate-500 hover:text-slate-700 hover:underline focus:outline-none focus:ring-2 focus:ring-[#0B6B63] rounded"
            >
              ← Back to Login
            </button>
          </div>
        </div>
      </section>
    </main>
  );
};
