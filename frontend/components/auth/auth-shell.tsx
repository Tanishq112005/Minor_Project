'use client';

import React from 'react';
import Link from 'next/link';
import { ArrowLeft, Sparkles } from 'lucide-react';
import { Card, CardContent } from '@/components/ui/card';
import { Badge } from '@/components/ui/badge';

interface AuthShellProps {
  title: React.ReactNode;
  subtitle: string;
  badgeText?: string;
  panelTitle?: string;
  panelDescription?: string;
  error?: string;
  success?: string;
  children: React.ReactNode;
}

export function AuthShell({
  title,
  subtitle,
  badgeText = 'Mitra AI',
  panelTitle = 'Welcome to Mitra AI',
  panelDescription = 'Access your intelligent assistant, manage conversations, and collaborate seamlessly.',
  error,
  success,
  children,
}: AuthShellProps) {
  return (
    <main className="relative flex min-h-screen items-center justify-center bg-gradient-to-br from-background via-muted/40 to-background px-4 py-10">
      <Card className="w-full max-w-4xl overflow-hidden border bg-card p-0 shadow-lg md:grid md:grid-cols-5">
        <div className="hidden flex-col justify-between bg-primary p-8 text-primary-foreground md:col-span-2 md:flex">
          <div className="space-y-4">
            <Badge
              variant="secondary"
              className="w-fit gap-1.5 bg-primary-foreground/15 text-primary-foreground hover:bg-primary-foreground/20"
            >
              <Sparkles className="size-3.5" />
              {badgeText}
            </Badge>
            <h2 className="text-2xl font-semibold tracking-tight">
              {panelTitle}
            </h2>
            <p className="text-sm leading-relaxed text-primary-foreground/80">
              {panelDescription}
            </p>
          </div>

          <div className="space-y-2 border-t border-primary-foreground/15 pt-4 text-xs text-primary-foreground/75">
            <p>Secure authentication with OTP verification and OAuth support.</p>
          </div>
        </div>

        <CardContent className="flex flex-col justify-center p-6 sm:p-8 md:col-span-3">
          <div className="mb-6 space-y-1.5">
            <h1 className="text-2xl font-semibold tracking-tight text-foreground">
              {title}
            </h1>
            <p className="text-sm text-muted-foreground">{subtitle}</p>
          </div>

          {error && (
            <div
              role="alert"
              className="mb-4 rounded-lg border border-destructive/30 bg-destructive/10 px-3.5 py-2.5 text-center text-sm font-medium text-destructive"
            >
              {error}
            </div>
          )}

          {success && (
            <div
              role="status"
              className="mb-4 rounded-lg border border-emerald-500/30 bg-emerald-500/10 px-3.5 py-2.5 text-center text-sm font-medium text-emerald-700 dark:text-emerald-400"
            >
              {success}
            </div>
          )}

          {children}

          <div className="mt-6 flex justify-center">
            <Link
              href="/"
              className="inline-flex items-center gap-1.5 text-sm text-muted-foreground transition-colors hover:text-foreground"
            >
              <ArrowLeft className="size-4" />
              Back to home
            </Link>
          </div>
        </CardContent>
      </Card>
    </main>
  );
}
