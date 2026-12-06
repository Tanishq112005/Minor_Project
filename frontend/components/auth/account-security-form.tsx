'use client';

import React, { useEffect, useState } from 'react';
import Image from 'next/image';
import Link from 'next/link';
import { useRouter } from 'next/navigation';
import {
  ArrowLeft,
  CheckCircle2,
  Eye,
  EyeOff,
  KeyRound,
  LogIn,
  LogOut,
  RefreshCw,
  ShieldCheck,
  UserCheck,
} from 'lucide-react';
import { Badge } from '@/components/ui/badge';
import { Button } from '@/components/ui/button';
import {
  Card,
  CardContent,
  CardDescription,
  CardHeader,
  CardTitle,
} from '@/components/ui/card';
import { Input } from '@/components/ui/input';
import { Label } from '@/components/ui/label';
import { Separator } from '@/components/ui/separator';
import {
  type AuthUser,
  changePassword,
  getCurrentUser,
  logoutUser,
  refreshSession,
  verifyPassword,
} from '@/lib/auth-client';

export function AccountSecurityForm() {
  const router = useRouter();

  const [user, setUser] = useState<AuthUser | null>(null);
  const [loadingUser, setLoadingUser] = useState(true);
  const [sessionMessage, setSessionMessage] = useState('');
  const [sessionError, setSessionError] = useState('');
  const [refreshing, setRefreshing] = useState(false);
  const [loggingOut, setLoggingOut] = useState(false);

  // Change password state
  const [oldPassword, setOldPassword] = useState('');
  const [newPassword, setNewPassword] = useState('');
  const [confirmPassword, setConfirmPassword] = useState('');
  const [showOldPwd, setShowOldPwd] = useState(false);
  const [showNewPwd, setShowNewPwd] = useState(false);
  const [changingPassword, setChangingPassword] = useState(false);
  const [changeError, setChangeError] = useState('');
  const [changeSuccess, setChangeSuccess] = useState('');

  // Verify password state
  const [verifyEmail, setVerifyEmail] = useState('');
  const [verifyPwd, setVerifyPwd] = useState('');
  const [showVerifyPwd, setShowVerifyPwd] = useState(false);
  const [verifying, setVerifying] = useState(false);
  const [verifyError, setVerifyError] = useState('');
  const [verifyResult, setVerifyResult] = useState<{
    message: string;
    userId?: string | null;
  } | null>(null);

  useEffect(() => {
    let active = true;

    async function loadSession() {
      try {
        const currentUser = await getCurrentUser();
        if (!active) return;
        setUser(currentUser);
        if (currentUser?.email) {
          setVerifyEmail((prev) => prev || currentUser.email);
        }
      } finally {
        if (active) {
          setLoadingUser(false);
        }
      }
    }

    loadSession();
    return () => {
      active = false;
    };
  }, []);

  const handleRefreshSession = async () => {
    setSessionError('');
    setSessionMessage('');
    setRefreshing(true);

    try {
      const res = await refreshSession();
      const updatedUser = await getCurrentUser();
      setUser(updatedUser);
      setSessionMessage(res.message || 'Session refreshed successfully.');
    } catch (err) {
      setSessionError(
        err instanceof Error ? err.message : 'Failed to refresh session'
      );
    } finally {
      setRefreshing(false);
    }
  };

  const handleLogout = async () => {
    setSessionError('');
    setSessionMessage('');
    setLoggingOut(true);

    try {
      await logoutUser();
      setUser(null);
      router.push('/login');
      router.refresh();
    } catch (err) {
      setSessionError(
        err instanceof Error ? err.message : 'Failed to log out'
      );
    } finally {
      setLoggingOut(false);
    }
  };

  const handleChangePassword = async (e: React.FormEvent) => {
    e.preventDefault();
    setChangeError('');
    setChangeSuccess('');

    if (!oldPassword || !newPassword || !confirmPassword) {
      setChangeError('Please fill in all password fields.');
      return;
    }
    if (newPassword !== confirmPassword) {
      setChangeError('New password and confirmation do not match.');
      return;
    }
    if (oldPassword === newPassword) {
      setChangeError('New password must be different from your current password.');
      return;
    }

    setChangingPassword(true);
    try {
      const res = await changePassword(oldPassword, newPassword);
      setChangeSuccess(res.message || 'Password changed successfully.');
      setOldPassword('');
      setNewPassword('');
      setConfirmPassword('');
    } catch (err) {
      setChangeError(
        err instanceof Error ? err.message : 'Failed to change password'
      );
    } finally {
      setChangingPassword(false);
    }
  };

  const handleVerifyPassword = async (e: React.FormEvent) => {
    e.preventDefault();
    setVerifyError('');
    setVerifyResult(null);

    if (!verifyEmail || !verifyPwd) {
      setVerifyError('Please enter both email and password.');
      return;
    }

    setVerifying(true);
    try {
      const res = await verifyPassword(verifyEmail, verifyPwd);
      setVerifyResult({
        message: res.message || 'Password verified successfully.',
        userId: res.user_id,
      });
    } catch (err) {
      setVerifyError(
        err instanceof Error ? err.message : 'Password verification failed'
      );
    } finally {
      setVerifying(false);
    }
  };

  return (
    <div className="min-h-screen bg-gradient-to-br from-background via-muted/30 to-background px-4 py-8 sm:px-6">
      <div className="mx-auto max-w-4xl space-y-6">
        <div className="flex flex-wrap items-center justify-between gap-4">
          <div className="space-y-1">
            <Badge variant="secondary" className="gap-1.5">
              <Image
                src="/images/iiitbh-logo.png"
                alt="IIIT Bhagalpur"
                width={14}
                height={14}
                className="size-3.5 rounded-full object-contain bg-white"
              />
              IIIT Bhagalpur · Account &amp; Security
            </Badge>
            <h1 className="text-2xl font-semibold tracking-tight text-foreground sm:text-3xl">
              Manage your credentials &amp; session
            </h1>
            <p className="text-sm text-muted-foreground">
              Verify your password, update account credentials, or refresh your active session.
            </p>
          </div>

          <div className="flex items-center gap-2">
            <Button
              variant="outline"
              nativeButton={false}
              render={<Link href="/" />}
            >
              <ArrowLeft className="size-4" />
              Home
            </Button>
            <Button nativeButton={false} render={<Link href="/chat" />}>
              Open Chat
            </Button>
          </div>
        </div>

        {/* Session Status Card */}
        <Card>
          <CardHeader>
            <div className="flex flex-wrap items-center justify-between gap-2">
              <div className="space-y-1">
                <CardTitle className="flex items-center gap-2">
                  <UserCheck className="size-4 text-primary" />
                  Active Session
                </CardTitle>
                <CardDescription>
                  Your authenticated account profile and token session controls.
                </CardDescription>
              </div>
              {user && <Badge variant="secondary">{user.role}</Badge>}
            </div>
          </CardHeader>
          <CardContent className="space-y-4">
            {sessionError && (
              <div
                role="alert"
                className="rounded-lg border border-destructive/30 bg-destructive/10 px-3.5 py-2.5 text-sm font-medium text-destructive"
              >
                {sessionError}
              </div>
            )}
            {sessionMessage && (
              <div
                role="status"
                className="rounded-lg border border-emerald-500/30 bg-emerald-500/10 px-3.5 py-2.5 text-sm font-medium text-emerald-700 dark:text-emerald-400"
              >
                {sessionMessage}
              </div>
            )}

            {loadingUser ? (
              <p className="text-sm text-muted-foreground">
                Checking active session...
              </p>
            ) : user ? (
              <div className="flex flex-col justify-between gap-4 sm:flex-row sm:items-center">
                <div className="space-y-1 text-sm">
                  <p className="font-medium text-foreground">{user.name}</p>
                  <p className="text-muted-foreground">{user.email}</p>
                  <p className="font-mono text-xs text-muted-foreground">
                    ID: {user.user_id}
                  </p>
                </div>

                <div className="flex flex-wrap items-center gap-2">
                  <Button
                    type="button"
                    variant="outline"
                    onClick={handleRefreshSession}
                    disabled={refreshing || loggingOut}
                  >
                    <RefreshCw
                      className={`size-4 ${refreshing ? 'animate-spin' : ''}`}
                    />
                    {refreshing ? 'Refreshing...' : 'Refresh Session'}
                  </Button>
                  <Button
                    type="button"
                    variant="destructive"
                    onClick={handleLogout}
                    disabled={loggingOut || refreshing}
                  >
                    <LogOut className="size-4" />
                    {loggingOut ? 'Logging out...' : 'Log Out'}
                  </Button>
                </div>
              </div>
            ) : (
              <div className="flex flex-col justify-between gap-4 sm:flex-row sm:items-center">
                <p className="text-sm text-muted-foreground">
                  You are not currently signed in. Sign in to change your password or refresh your session.
                </p>
                <Button nativeButton={false} render={<Link href="/login" />}>
                  <LogIn className="size-4" />
                  Log In
                </Button>
              </div>
            )}
          </CardContent>
        </Card>

        <div className="grid gap-6 md:grid-cols-2">
          {/* Change Password Card */}
          <Card>
            <CardHeader>
              <CardTitle className="flex items-center gap-2">
                <KeyRound className="size-4 text-primary" />
                Change Password
              </CardTitle>
              <CardDescription>
                Update your password using your current account password.
              </CardDescription>
            </CardHeader>
            <CardContent>
              {changeError && (
                <div
                  role="alert"
                  className="mb-4 rounded-lg border border-destructive/30 bg-destructive/10 px-3.5 py-2.5 text-sm font-medium text-destructive"
                >
                  {changeError}
                </div>
              )}
              {changeSuccess && (
                <div
                  role="status"
                  className="mb-4 rounded-lg border border-emerald-500/30 bg-emerald-500/10 px-3.5 py-2.5 text-sm font-medium text-emerald-700 dark:text-emerald-400"
                >
                  {changeSuccess}
                </div>
              )}

              <form onSubmit={handleChangePassword} className="space-y-4">
                <div className="space-y-2">
                  <Label htmlFor="old-password">Current Password</Label>
                  <div className="relative">
                    <Input
                      id="old-password"
                      type={showOldPwd ? 'text' : 'password'}
                      placeholder="Enter current password"
                      value={oldPassword}
                      onChange={(e) => setOldPassword(e.target.value)}
                      className="pr-10"
                      autoComplete="current-password"
                      disabled={!user || changingPassword}
                    />
                    <Button
                      type="button"
                      variant="ghost"
                      size="icon-sm"
                      onClick={() => setShowOldPwd(!showOldPwd)}
                      className="absolute top-1/2 right-1 -translate-y-1/2 text-muted-foreground hover:text-foreground"
                      disabled={!user || changingPassword}
                      aria-label={showOldPwd ? 'Hide password' : 'Show password'}
                    >
                      {showOldPwd ? (
                        <EyeOff className="size-4" />
                      ) : (
                        <Eye className="size-4" />
                      )}
                    </Button>
                  </div>
                </div>

                <div className="space-y-2">
                  <Label htmlFor="new-password">New Password</Label>
                  <div className="relative">
                    <Input
                      id="new-password"
                      type={showNewPwd ? 'text' : 'password'}
                      placeholder="Enter new password"
                      value={newPassword}
                      onChange={(e) => setNewPassword(e.target.value)}
                      className="pr-10"
                      autoComplete="new-password"
                      disabled={!user || changingPassword}
                    />
                    <Button
                      type="button"
                      variant="ghost"
                      size="icon-sm"
                      onClick={() => setShowNewPwd(!showNewPwd)}
                      className="absolute top-1/2 right-1 -translate-y-1/2 text-muted-foreground hover:text-foreground"
                      disabled={!user || changingPassword}
                      aria-label={showNewPwd ? 'Hide password' : 'Show password'}
                    >
                      {showNewPwd ? (
                        <EyeOff className="size-4" />
                      ) : (
                        <Eye className="size-4" />
                      )}
                    </Button>
                  </div>
                </div>

                <div className="space-y-2">
                  <Label htmlFor="confirm-password">Confirm New Password</Label>
                  <Input
                    id="confirm-password"
                    type={showNewPwd ? 'text' : 'password'}
                    placeholder="Re-enter new password"
                    value={confirmPassword}
                    onChange={(e) => setConfirmPassword(e.target.value)}
                    autoComplete="new-password"
                    disabled={!user || changingPassword}
                  />
                </div>

                <Button
                  type="submit"
                  className="w-full"
                  disabled={!user || changingPassword}
                >
                  {changingPassword ? 'Updating Password...' : 'Change Password'}
                </Button>
              </form>
            </CardContent>
          </Card>

          {/* Verify Password Card */}
          <Card>
            <CardHeader>
              <CardTitle className="flex items-center gap-2">
                <ShieldCheck className="size-4 text-primary" />
                Verify Password
              </CardTitle>
              <CardDescription>
                Confirm that a password matches an account before sensitive actions.
              </CardDescription>
            </CardHeader>
            <CardContent>
              {verifyError && (
                <div
                  role="alert"
                  className="mb-4 rounded-lg border border-destructive/30 bg-destructive/10 px-3.5 py-2.5 text-sm font-medium text-destructive"
                >
                  {verifyError}
                </div>
              )}
              {verifyResult && (
                <div
                  role="status"
                  className="mb-4 space-y-1 rounded-lg border border-emerald-500/30 bg-emerald-500/10 px-3.5 py-2.5 text-sm text-emerald-700 dark:text-emerald-400"
                >
                  <p className="flex items-center gap-1.5 font-medium">
                    <CheckCircle2 className="size-4" />
                    {verifyResult.message}
                  </p>
                  {verifyResult.userId && (
                    <p className="font-mono text-xs opacity-85">
                      Verified User ID: {verifyResult.userId}
                    </p>
                  )}
                </div>
              )}

              <form onSubmit={handleVerifyPassword} className="space-y-4">
                <div className="space-y-2">
                  <Label htmlFor="verify-email">Account Email</Label>
                  <Input
                    id="verify-email"
                    type="email"
                    placeholder="you@example.com"
                    value={verifyEmail}
                    onChange={(e) => setVerifyEmail(e.target.value)}
                    autoComplete="email"
                    disabled={verifying}
                  />
                </div>

                <div className="space-y-2">
                  <Label htmlFor="verify-password-input">Password</Label>
                  <div className="relative">
                    <Input
                      id="verify-password-input"
                      type={showVerifyPwd ? 'text' : 'password'}
                      placeholder="Enter password to verify"
                      value={verifyPwd}
                      onChange={(e) => setVerifyPwd(e.target.value)}
                      className="pr-10"
                      autoComplete="current-password"
                      disabled={verifying}
                    />
                    <Button
                      type="button"
                      variant="ghost"
                      size="icon-sm"
                      onClick={() => setShowVerifyPwd(!showVerifyPwd)}
                      className="absolute top-1/2 right-1 -translate-y-1/2 text-muted-foreground hover:text-foreground"
                      disabled={verifying}
                      aria-label={showVerifyPwd ? 'Hide password' : 'Show password'}
                    >
                      {showVerifyPwd ? (
                        <EyeOff className="size-4" />
                      ) : (
                        <Eye className="size-4" />
                      )}
                    </Button>
                  </div>
                </div>

                <Button
                  type="submit"
                  variant="outline"
                  className="w-full"
                  disabled={verifying}
                >
                  {verifying ? 'Verifying...' : 'Verify Password'}
                </Button>
              </form>

              <Separator className="my-5" />

              <p className="text-center text-xs text-muted-foreground">
                Forgot your password?{' '}
                <Link
                  href="/forgot-password"
                  className="font-medium text-foreground underline-offset-4 hover:underline"
                >
                  Reset via OTP
                </Link>
              </p>
            </CardContent>
          </Card>
        </div>
      </div>
    </div>
  );
}
