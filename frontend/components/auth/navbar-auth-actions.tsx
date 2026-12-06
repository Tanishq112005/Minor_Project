'use client';

import React, { useEffect, useState } from 'react';
import Link from 'next/link';
import { LogOut, ShieldCheck, UserCheck } from 'lucide-react';
import { Badge } from '@/components/ui/badge';
import { Button } from '@/components/ui/button';
import { type AuthUser, getCurrentUser, logoutUser } from '@/lib/auth-client';

export function NavbarAuthActions() {
  const [user, setUser] = useState<AuthUser | null>(null);
  const [checking, setChecking] = useState(true);
  const [loggingOut, setLoggingOut] = useState(false);

  useEffect(() => {
    let active = true;

    async function loadUser() {
      try {
        const currentUser = await getCurrentUser();
        if (active) {
          setUser(currentUser);
        }
      } finally {
        if (active) {
          setChecking(false);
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

  if (!checking && user) {
    return (
      <div className="flex items-center gap-2">
        <Badge variant="secondary" className="hidden gap-1.5 sm:inline-flex">
          <UserCheck className="size-3.5" />
          {user.name}
        </Badge>
        <Button
          variant="ghost"
          size="sm"
          className="rounded-full px-3.5"
          nativeButton={false}
          render={<Link href="/account" />}
        >
          <ShieldCheck className="size-3.5" />
          Account
        </Button>
        <Button
          variant="outline"
          size="sm"
          className="rounded-full px-3.5"
          onClick={handleLogout}
          disabled={loggingOut}
        >
          <LogOut className="size-3.5" />
          {loggingOut ? 'Logging out...' : 'Log Out'}
        </Button>
      </div>
    );
  }

  return (
    <div className="flex items-center gap-2.5">
      <Button
        variant="ghost"
        size="sm"
        className="rounded-full px-4"
        nativeButton={false}
        render={<Link href="/login" />}
      >
        Login
      </Button>
      <Button
        size="sm"
        className="rounded-full px-4"
        nativeButton={false}
        render={<Link href="/signup" />}
      >
        Sign Up
      </Button>
    </div>
  );
}
