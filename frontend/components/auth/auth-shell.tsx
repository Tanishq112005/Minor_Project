'use client';

import React from 'react';
import Image from 'next/image';
import Link from 'next/link';
import { ArrowLeft } from 'lucide-react';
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
  badgeText = 'IIIT Bhagalpur',
  panelTitle = 'Welcome to IIIT Bhagalpur',
  panelDescription = 'Access your intelligent IIIT Bhagalpur campus assistant, manage conversations, and collaborate seamlessly.',
  error,
  success,
  children,
}: AuthShellProps) {
  return (
    <main className="relative flex min-h-screen items-center justify-center overflow-hidden bg-[#011844] px-4 py-10">
      {/* Subtle blurred campus backdrop */}
      <div className="pointer-events-none absolute inset-0 overflow-hidden">
        <Image
          src="/images/iiitbh-twilight-campus.jpg"
          alt="IIIT Bhagalpur Campus"
          fill
          priority
          sizes="100vw"
          className="object-cover object-center blur-[2px] brightness-[0.88]"
        />
        <div className="absolute inset-0 bg-[#011844]/30" />
      </div>

      <Card className="relative z-10 w-full max-w-4xl overflow-hidden border border-white/15 bg-card/98 p-0 shadow-2xl backdrop-blur-md md:grid md:min-h-[560px] md:grid-cols-5">
        <div className="relative hidden flex-col justify-between overflow-hidden bg-[#011844] p-8 text-white md:col-span-2 md:flex">
          <div className="pointer-events-none absolute inset-0 overflow-hidden">
            <Image
              src="/images/iiitbh-pyramid-campus.jpg"
              alt="IIIT Bhagalpur Library Pyramid"
              fill
              sizes="40vw"
              className="object-cover object-center brightness-[0.95] contrast-[1.05]"
            />
            <div className="absolute inset-0 bg-gradient-to-b from-[#011844]/75 via-[#011844]/25 to-[#011844]/85" />
          </div>

          <div className="relative z-10 space-y-5 drop-shadow-sm">
            <div className="flex items-center gap-3">
              <div className="flex h-12 w-12 shrink-0 items-center justify-center rounded-full bg-white p-0.5 shadow-md ring-2 ring-amber-300/60">
                <Image
                  src="/images/iiitbh-logo.png"
                  alt="IIIT Bhagalpur Logo"
                  width={44}
                  height={44}
                  className="h-11 w-11 rounded-full object-contain"
                />
              </div>
              <Badge
                variant="secondary"
                className="w-fit border border-white/20 bg-white/15 text-white backdrop-blur-sm hover:bg-white/20"
              >
                {badgeText}
              </Badge>
            </div>
            <h2 className="font-serif text-2xl font-semibold tracking-tight text-white">
              {panelTitle}
            </h2>
            <p className="text-sm leading-relaxed text-slate-200/90">
              {panelDescription}
            </p>
          </div>

          <div className="relative z-10 space-y-1.5 border-t border-white/20 pt-4 text-xs text-slate-300">
            <p className="font-medium text-amber-300">
              Indian Institute of Information Technology Bhagalpur
            </p>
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
