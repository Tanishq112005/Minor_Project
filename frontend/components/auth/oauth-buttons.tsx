'use client';

import React from 'react';
import { Button } from '@/components/ui/button';
import { Separator } from '@/components/ui/separator';
import { GitHubIcon, GoogleIcon } from '@/components/auth/social-icons';

export async function parseJsonSafe(
  res: Response
): Promise<Record<string, unknown> | null> {
  const contentType = res.headers.get('content-type') ?? '';
  if (!contentType.includes('application/json')) {
    return null;
  }
  return res.json() as Promise<Record<string, unknown>>;
}

interface OAuthButtonsProps {
  disabled?: boolean;
  onSelect: (provider: 'Google' | 'GitHub') => void;
}

export function OAuthButtons({ disabled, onSelect }: OAuthButtonsProps) {
  return (
    <>
      <div className="my-5 flex items-center gap-3">
        <Separator className="flex-1" />
        <span className="text-xs uppercase text-muted-foreground">or</span>
        <Separator className="flex-1" />
      </div>

      <div className="grid gap-2.5 sm:grid-cols-2">
        <Button
          type="button"
          variant="outline"
          size="lg"
          onClick={() => onSelect('Google')}
          disabled={disabled}
        >
          <GoogleIcon className="size-4" />
          Google
        </Button>
        <Button
          type="button"
          variant="outline"
          size="lg"
          onClick={() => onSelect('GitHub')}
          disabled={disabled}
        >
          <GitHubIcon className="size-4" />
          GitHub
        </Button>
      </div>
    </>
  );
}
