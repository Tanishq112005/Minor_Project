'use client';

import React, { useEffect, useState } from 'react';
import Image from 'next/image';
import Link from 'next/link';
import {
  ArrowRight,
  LogIn,
  LogOut,
  MessageSquare,
  ShieldCheck,
  UserCheck,
  UserPlus,
  Zap,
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
import { Separator } from '@/components/ui/separator';
import { type AuthUser, getCurrentUser, logoutUser } from '@/lib/auth-client';

const highlights = [
  {
    title: 'Intelligent Chat',
    description:
      'Ask questions and get context-aware responses powered by the backend AI pipeline.',
    icon: MessageSquare,
  },
  {
    title: 'Secure Access',
    description:
      'Email, password, and OTP verification flows connected directly to the FastAPI backend.',
    icon: ShieldCheck,
  },
  {
    title: 'Fast Onboarding',
    description: 'Jump right into your account or register a new profile in seconds.',
    icon: Zap,
  },
];

export function HomeContent() {
  const [user, setUser] = useState<AuthUser | null>(null);
  const [checkingSession, setCheckingSession] = useState(true);
  const [loggingOut, setLoggingOut] = useState(false);

  useEffect(() => {
    let active = true;

    async function loadUser() {
      try {
        const currentUser = await getCurrentUser();
        if (active && currentUser) {
          setUser(currentUser);
        }
      } finally {
        if (active) {
          setCheckingSession(false);
        }
      }
    }

    loadUser();
    return () => {
      active = false;
    };
  }, []);

  const handleLogout = async () => {
    setLoggingOut(true);
    try {
      await logoutUser();
      setUser(null);
    } finally {
      setLoggingOut(false);
    }
  };

  return (
    <div className="flex min-h-screen flex-col bg-gradient-to-b from-background via-muted/30 to-background">
      <header className="border-b bg-background/80 backdrop-blur">
        <div className="mx-auto flex h-16 max-w-5xl items-center justify-between px-4 sm:px-6">
          <Link href="/" className="flex items-center gap-2 font-semibold tracking-tight">
            <span className="flex size-8 items-center justify-center rounded-full bg-white p-0.5 ring-1 ring-border">
              <Image
                src="/images/iiitbh-logo.png"
                alt="IIIT Bhagalpur"
                width={28}
                height={28}
                className="size-7 rounded-full object-contain"
              />
            </span>
            <span>IIIT Bhagalpur</span>
          </Link>

          <nav className="flex items-center gap-2">
            {user ? (
              <>
                <Badge variant="secondary" className="hidden gap-1.5 sm:inline-flex">
                  <UserCheck className="size-3.5" />
                  {user.name}
                </Badge>
                <Button
                  variant="ghost"
                  nativeButton={false}
                  render={<Link href="/account" />}
                >
                  <ShieldCheck className="size-4" />
                  Account
                </Button>
                <Button
                  variant="outline"
                  onClick={handleLogout}
                  disabled={loggingOut}
                >
                  <LogOut className="size-4" />
                  {loggingOut ? 'Logging out...' : 'Log Out'}
                </Button>
              </>
            ) : (
              <>
                <Button
                  variant="ghost"
                  nativeButton={false}
                  render={<Link href="/login" />}
                >
                  <LogIn className="size-4" />
                  Log In
                </Button>
                <Button nativeButton={false} render={<Link href="/signup" />}>
                  <UserPlus className="size-4" />
                  Sign Up
                </Button>
              </>
            )}
          </nav>
        </div>
      </header>

      <main className="mx-auto flex w-full max-w-5xl flex-1 flex-col justify-center gap-12 px-4 py-16 sm:px-6">
        <section className="mx-auto flex max-w-2xl flex-col items-center space-y-6 text-center">
          <Badge variant="secondary" className="gap-1.5 px-3 py-1">
            <Image
              src="/images/iiitbh-logo.png"
              alt="IIIT Bhagalpur"
              width={14}
              height={14}
              className="size-3.5 rounded-full object-contain bg-white"
            />
            Welcome to IIIT Bhagalpur
          </Badge>

          <h1 className="text-4xl font-bold tracking-tight text-foreground sm:text-5xl">
            Your smart assistant for campus, docs, and workflows
          </h1>

          <p className="text-base leading-relaxed text-muted-foreground sm:text-lg">
            Sign in to continue your conversations or create a new account to explore
            AI-powered search, email automation, and real-time assistance.
          </p>

          {!checkingSession && user ? (
            <Card className="w-full max-w-md border bg-card/90 text-left">
              <CardHeader>
                <div className="flex items-center justify-between gap-2">
                  <CardTitle className="flex items-center gap-2">
                    <UserCheck className="size-4 text-primary" />
                    Signed in as {user.name}
                  </CardTitle>
                  <Badge variant="secondary">{user.role}</Badge>
                </div>
                <CardDescription>{user.email}</CardDescription>
              </CardHeader>
              <CardContent className="flex flex-wrap justify-end gap-2">
                <Button
                  variant="ghost"
                  nativeButton={false}
                  render={<Link href="/account" />}
                >
                  <ShieldCheck className="size-4" />
                  Security
                </Button>
                <Button
                  variant="outline"
                  onClick={handleLogout}
                  disabled={loggingOut}
                >
                  <LogOut className="size-4" />
                  {loggingOut ? 'Logging out...' : 'Log Out'}
                </Button>
              </CardContent>
            </Card>
          ) : (
            <div className="flex flex-wrap items-center justify-center gap-3 pt-2">
              <Button
                size="lg"
                nativeButton={false}
                render={<Link href="/login" />}
              >
                <LogIn className="size-4" />
                Log In
                <ArrowRight className="size-4" />
              </Button>
              <Button
                size="lg"
                variant="outline"
                nativeButton={false}
                render={<Link href="/signup" />}
              >
                <UserPlus className="size-4" />
                Create Account
              </Button>
            </div>
          )}
        </section>

        <Separator />

        <section className="grid gap-4 sm:grid-cols-3">
          {highlights.map(({ title, description, icon: Icon }) => (
            <Card key={title} className="bg-card/80">
              <CardHeader>
                <div className="mb-2 flex size-9 items-center justify-center rounded-lg bg-accent text-accent-foreground">
                  <Icon className="size-4" />
                </div>
                <CardTitle>{title}</CardTitle>
                <CardDescription>{description}</CardDescription>
              </CardHeader>
            </Card>
          ))}
        </section>
      </main>
    </div>
  );
}
