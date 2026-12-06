'use client';

import React, { useState } from 'react';
import Link from 'next/link';
import { useRouter } from 'next/navigation';
import { getCurrentUser } from '@/lib/auth-client';

interface ProtectedChatLinkProps {
  className?: string;
  children: React.ReactNode;
}

export function ProtectedChatLink({
  className,
  children,
}: ProtectedChatLinkProps) {
  const router = useRouter();
  const [checking, setChecking] = useState(false);

  const handleClick = async (e: React.MouseEvent<HTMLAnchorElement>) => {
    e.preventDefault();
    if (checking) return;

    setChecking(true);
    try {
      const user = await getCurrentUser();
      router.push(user ? '/chat' : '/login?next=/chat');
    } catch {
      router.push('/login?next=/chat');
    } finally {
      setChecking(false);
    }
  };

  return (
    <Link
      href="/chat"
      onClick={handleClick}
      aria-busy={checking}
      className={className}
    >
      {children}
    </Link>
  );
}
