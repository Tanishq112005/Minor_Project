'use client';

import React, { useEffect, useState } from 'react';
import Link from 'next/link';
import { useRouter } from 'next/navigation';
import { Eye, EyeOff } from 'lucide-react';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { Label } from '@/components/ui/label';
import { AuthShell } from '@/components/auth/auth-shell';
import { OAuthButtons } from '@/components/auth/oauth-buttons';
import { loginUser } from '@/lib/auth-client';

function getSafeNextPath(): string {
  if (typeof window === 'undefined') return '/';
  const next = new URLSearchParams(window.location.search).get('next');
  if (next && next.startsWith('/') && !next.startsWith('//')) {
    return next;
  }
  return '/';
}

export function LoginForm() {
  const router = useRouter();

  const [nextPath, setNextPath] = useState('/');
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [showPassword, setShowPassword] = useState(false);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');
  const [success, setSuccess] = useState('');

  useEffect(() => {
    setNextPath(getSafeNextPath());
  }, []);

  const handleLogin = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!email || !password) {
      setError('Please enter both email and password');
      return;
    }

    setError('');
    setSuccess('');
    setLoading(true);

    try {
      await loginUser(email, password);

      const target = getSafeNextPath();
      setSuccess('Logged in successfully! Redirecting...');
      setTimeout(() => {
        router.push(target);
        router.refresh();
      }, 900);
    } catch (err) {
      const message =
        err instanceof Error ? err.message : 'Something went wrong during login';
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
        <>
          Welcome back to <span className="text-primary">IIIT Bhagalpur</span>
        </>
      }
      subtitle="Sign in to access your campus AI account"
      panelTitle="Sign in to continue"
      panelDescription="Pick up right where you left off with your IIIT Bhagalpur AI workspace and saved conversations."
      error={error}
      success={success}
    >
      <form onSubmit={handleLogin} className="space-y-4">
        <div className="space-y-2">
          <Label htmlFor="login-email">Email Address</Label>
          <Input
            type="email"
            id="login-email"
            placeholder="you@example.com"
            value={email}
            onChange={(e) => setEmail(e.target.value)}
            autoComplete="email"
            disabled={loading}
          />
        </div>

        <div className="space-y-2">
          <div className="flex items-center justify-between">
            <Label htmlFor="login-password">Password</Label>
            <Link
              href="/forgot-password"
              className="text-xs font-medium text-muted-foreground underline-offset-4 hover:text-foreground hover:underline"
            >
              Forgot password?
            </Link>
          </div>
          <div className="relative">
            <Input
              type={showPassword ? 'text' : 'password'}
              id="login-password"
              placeholder="Enter your password"
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              className="pr-10"
              autoComplete="current-password"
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
          {loading ? 'Logging In...' : 'Log In'}
        </Button>
      </form>

      <OAuthButtons disabled={loading} onSelect={handleOAuth} />

      <p className="mt-6 text-center text-sm text-muted-foreground">
        Don&apos;t have an account?{' '}
        <Link
          href={nextPath !== '/' ? `/signup?next=${encodeURIComponent(nextPath)}` : '/signup'}
          className="font-medium text-foreground underline-offset-4 hover:underline"
        >
          Sign up
        </Link>
      </p>
    </AuthShell>
  );
}
