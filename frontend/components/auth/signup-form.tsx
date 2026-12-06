'use client';

import React, { useState } from 'react';
import Link from 'next/link';
import { useRouter } from 'next/navigation';
import { Eye, EyeOff } from 'lucide-react';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { Label } from '@/components/ui/label';
import { AuthShell } from '@/components/auth/auth-shell';
import { OAuthButtons, parseJsonSafe } from '@/components/auth/oauth-buttons';

export function SignupForm() {
  const router = useRouter();

  const [fullname, setFullname] = useState('');
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [otp, setOtp] = useState('');

  const [otpSent, setOtpSent] = useState(false);
  const [showPassword, setShowPassword] = useState(false);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');
  const [success, setSuccess] = useState('');

  const handleSendOtp = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!fullname || !email || !password) {
      setError('Please fill in all fields');
      return;
    }

    setError('');
    setSuccess('');
    setLoading(true);

    try {
      const res = await fetch('/api/auth/send-otp', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ email, purpose: 'signup' }),
      });

      const data = await parseJsonSafe(res);

      if (!res.ok) {
        const message =
          (typeof data?.error === 'string' && data.error) ||
          (typeof data?.detail === 'string' && data.detail) ||
          'Failed to send OTP';
        throw new Error(message);
      }

      const baseMessage =
        typeof data?.message === 'string'
          ? data.message
          : 'Verification OTP sent to your email.';
      setSuccess(baseMessage);
      setOtpSent(true);
    } catch (err) {
      const message = err instanceof Error ? err.message : 'Something went wrong';
      setError(message);
    } finally {
      setLoading(false);
    }
  };

  const handleVerifyOtp = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!otp) {
      setError('Please enter the OTP code');
      return;
    }

    setError('');
    setSuccess('');
    setLoading(true);

    try {
      const verifyRes = await fetch('/api/auth/verify-otp', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ email, otp }),
      });

      const verifyData = await parseJsonSafe(verifyRes);

      if (!verifyRes.ok) {
        const message =
          (typeof verifyData?.error === 'string' && verifyData.error) ||
          (typeof verifyData?.detail === 'string' && verifyData.detail) ||
          'Failed to verify OTP';
        throw new Error(message);
      }

      const signupRes = await fetch('/api/auth/signup', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ name: fullname, email, password }),
      });

      const signupData = await parseJsonSafe(signupRes);

      if (!signupRes.ok) {
        const message =
          (typeof signupData?.error === 'string' && signupData.error) ||
          (typeof signupData?.detail === 'string' && signupData.detail) ||
          'Failed to create account';
        throw new Error(message);
      }

      setSuccess('Account created and verified! Redirecting...');
      setTimeout(() => {
        router.push('/');
        router.refresh();
      }, 1000);
    } catch (err) {
      const message = err instanceof Error ? err.message : 'Something went wrong';
      setError(message);
    } finally {
      setLoading(false);
    }
  };

  const handleOAuth = (provider: 'Google' | 'GitHub') => {
    setError('');
    setSuccess(
      provider === 'Google'
        ? 'Google login endpoint (/auth/google) expects a Google ID token from your Google OAuth client.'
        : 'GitHub OAuth is not configured on the backend yet.'
    );
  };

  return (
    <AuthShell
      title={
        otpSent ? (
          <>
            Verify <span className="text-primary">OTP</span>
          </>
        ) : (
          <>
            Create your <span className="text-primary">Mitra AI</span> account
          </>
        )
      }
      subtitle={
        otpSent
          ? 'Enter the verification code sent to your email'
          : 'Get started in just a few steps'
      }
      panelTitle="Join Mitra AI"
      panelDescription="Create an account to unlock personalized conversations, document search, and smart workflows."
      error={error}
      success={success}
    >
      {otpSent ? (
        <>
          <form onSubmit={handleVerifyOtp} className="space-y-4">
            <div className="space-y-2">
              <Label htmlFor="otp">OTP Code</Label>
              <Input
                type="text"
                id="otp"
                placeholder="Enter 6-digit code"
                value={otp}
                onChange={(e) => setOtp(e.target.value)}
                disabled={loading}
              />
            </div>

            <Button type="submit" size="lg" className="w-full" disabled={loading}>
              {loading ? 'Verifying & Creating Account...' : 'Verify Account'}
            </Button>
          </form>

          <p className="mt-6 text-center text-sm text-muted-foreground">
            Need to change your email?{' '}
            <button
              type="button"
              onClick={() => {
                setOtpSent(false);
                setError('');
                setSuccess('');
              }}
              className="font-medium text-foreground underline-offset-4 hover:underline"
              disabled={loading}
            >
              Go back
            </button>
          </p>
        </>
      ) : (
        <>
          <form onSubmit={handleSendOtp} className="space-y-4">
            <div className="space-y-2">
              <Label htmlFor="fullname">Full Name</Label>
              <Input
                type="text"
                id="fullname"
                placeholder="Alex Johnson"
                value={fullname}
                onChange={(e) => setFullname(e.target.value)}
                autoComplete="name"
                disabled={loading}
              />
            </div>

            <div className="space-y-2">
              <Label htmlFor="signup-email">Email Address</Label>
              <Input
                type="email"
                id="signup-email"
                placeholder="you@example.com"
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                autoComplete="email"
                disabled={loading}
              />
            </div>

            <div className="space-y-2">
              <Label htmlFor="signup-password">Password</Label>
              <div className="relative">
                <Input
                  type={showPassword ? 'text' : 'password'}
                  id="signup-password"
                  placeholder="Create a strong password"
                  value={password}
                  onChange={(e) => setPassword(e.target.value)}
                  className="pr-10"
                  autoComplete="new-password"
                  disabled={loading}
                />
                <Button
                  type="button"
                  variant="ghost"
                  size="icon-sm"
                  onClick={() => setShowPassword(!showPassword)}
                  className="absolute top-1/2 right-1 -translate-y-1/2 text-muted-foreground hover:text-foreground"
                  disabled={loading}
                  aria-label={showPassword ? 'Hide password' : 'Show password'}
                >
                  {showPassword ? <EyeOff className="size-4" /> : <Eye className="size-4" />}
                </Button>
              </div>
            </div>

            <Button type="submit" size="lg" className="w-full" disabled={loading}>
              {loading ? 'Sending OTP...' : 'Send OTP'}
            </Button>
          </form>

          <OAuthButtons disabled={loading} onSelect={handleOAuth} />

          <p className="mt-6 text-center text-sm text-muted-foreground">
            Already have an account?{' '}
            <Link
              href="/login"
              className="font-medium text-foreground underline-offset-4 hover:underline"
            >
              Log in
            </Link>
          </p>
        </>
      )}
    </AuthShell>
  );
}
