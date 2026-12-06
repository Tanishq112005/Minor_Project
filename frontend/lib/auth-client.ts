'use client';

import { useSyncExternalStore } from 'react';

const emptySubscribe = () => () => {};

export function getSafeNextPath(): string {
  if (typeof window === 'undefined') return '/';
  const next = new URLSearchParams(window.location.search).get('next');
  if (next && next.startsWith('/') && !next.startsWith('//')) {
    return next;
  }
  return '/';
}

export function useSafeNextPath(): string {
  return useSyncExternalStore(emptySubscribe, getSafeNextPath, () => '/');
}

export interface AuthUser {
  user_id: string;
  name: string;
  email: string;
  role: string;
  created_at?: string;
}

export interface AuthMessageResponse {
  message: string;
  status?: string;
}

export interface RefreshTokenResponse {
  refreshed: boolean;
  token_type: string;
  message: string;
}

export interface VerifyPasswordResponse {
  valid: boolean;
  message: string;
  user_id?: string | null;
}

export class AuthApiError extends Error {
  status: number;

  constructor(message: string, status: number) {
    super(message);
    this.name = 'AuthApiError';
    this.status = status;
  }
}

export async function parseJsonSafe(
  res: Response
): Promise<Record<string, unknown> | null> {
  const contentType = res.headers.get('content-type') ?? '';
  if (!contentType.includes('application/json')) {
    return null;
  }
  try {
    return (await res.json()) as Record<string, unknown>;
  } catch {
    return null;
  }
}

export function extractAuthErrorMessage(
  data: Record<string, unknown> | null,
  fallback: string
): string {
  if (data) {
    if (typeof data.error === 'string' && data.error) {
      return data.error;
    }
    if (typeof data.detail === 'string' && data.detail) {
      return data.detail;
    }
    if (Array.isArray(data.detail) && data.detail.length > 0) {
      const first = data.detail[0] as Record<string, unknown>;
      if (typeof first?.msg === 'string' && first.msg) {
        return first.msg;
      }
    }
    if (typeof data.message === 'string' && data.message) {
      return data.message;
    }
  }
  return fallback;
}

let inFlightRefresh: Promise<RefreshTokenResponse> | null = null;

/**
 * Refresh the user's access and refresh tokens via the Next.js auth cookie proxy.
 * Concurrent calls share a single in-flight request to avoid token rotation races.
 */
export async function refreshSession(): Promise<RefreshTokenResponse> {
  if (inFlightRefresh) {
    return inFlightRefresh;
  }

  inFlightRefresh = (async () => {
    const res = await fetch('/api/auth/refresh-token', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({}),
      cache: 'no-store',
    });

    const data = await parseJsonSafe(res);
    if (!res.ok) {
      throw new AuthApiError(
        extractAuthErrorMessage(data, 'Unable to refresh session'),
        res.status
      );
    }

    return {
      refreshed: Boolean(data?.refreshed ?? true),
      token_type:
        typeof data?.token_type === 'string' ? data.token_type : 'bearer',
      message:
        typeof data?.message === 'string'
          ? data.message
          : 'Session refreshed successfully.',
    };
  })();

  try {
    return await inFlightRefresh;
  } finally {
    inFlightRefresh = null;
  }
}

interface AuthFetchOptions extends RequestInit {
  retryOnUnauthorized?: boolean;
  fallbackError?: string;
}

async function requestAuthJson<T>(
  url: string,
  options: AuthFetchOptions = {}
): Promise<T> {
  const {
    retryOnUnauthorized = false,
    fallbackError = 'Request failed',
    headers,
    ...init
  } = options;

  const makeRequest = () =>
    fetch(url, {
      ...init,
      headers: {
        ...(init.body ? { 'Content-Type': 'application/json' } : {}),
        ...(headers ?? {}),
      },
      cache: 'no-store',
    });

  let res = await makeRequest();

  if (res.status === 401 && retryOnUnauthorized) {
    try {
      await refreshSession();
      res = await makeRequest();
    } catch {
      // Fall through so the caller receives the 401 response/error
    }
  }

  const data = await parseJsonSafe(res);
  if (!res.ok) {
    throw new AuthApiError(
      extractAuthErrorMessage(data, fallbackError),
      res.status
    );
  }

  return (data ?? {}) as T;
}

export async function getCurrentUser(): Promise<AuthUser | null> {
  const res = await fetch('/api/auth/me', { cache: 'no-store' });
  if (!res.ok) {
    return null;
  }
  const data = await parseJsonSafe(res);
  const user = data?.user as AuthUser | null | undefined;
  if (user && typeof user.email === 'string') {
    return user;
  }
  return null;
}

export async function loginUser(
  email: string,
  password: string
): Promise<{ user: AuthUser | null; token_type: string }> {
  return requestAuthJson('/api/auth/login', {
    method: 'POST',
    body: JSON.stringify({ email, password }),
    fallbackError: 'Invalid email or password',
  });
}

export async function signupUser(
  name: string,
  email: string,
  password: string
): Promise<{ user: AuthUser | null; token_type: string }> {
  return requestAuthJson('/api/auth/signup', {
    method: 'POST',
    body: JSON.stringify({ name, email, password }),
    fallbackError: 'Failed to create account',
  });
}

export async function logoutUser(): Promise<AuthMessageResponse> {
  return requestAuthJson('/api/auth/logout', {
    method: 'POST',
    fallbackError: 'Failed to log out',
  });
}

export async function sendOtp(
  email: string,
  purpose: string = 'verification'
): Promise<AuthMessageResponse> {
  return requestAuthJson('/api/auth/send-otp', {
    method: 'POST',
    body: JSON.stringify({ email, purpose }),
    fallbackError: 'Failed to send OTP',
  });
}

export async function verifyOtp(
  email: string,
  otp: string
): Promise<AuthMessageResponse> {
  return requestAuthJson('/api/auth/verify-otp', {
    method: 'POST',
    body: JSON.stringify({ email, otp }),
    fallbackError: 'Failed to verify OTP',
  });
}

export async function forgotPassword(
  email: string
): Promise<AuthMessageResponse> {
  return requestAuthJson('/api/auth/forgot-password', {
    method: 'POST',
    body: JSON.stringify({ email }),
    fallbackError: 'Failed to send password reset OTP',
  });
}

export async function resetPassword(
  email: string,
  otp: string,
  newPassword: string
): Promise<AuthMessageResponse> {
  return requestAuthJson('/api/auth/reset-password', {
    method: 'POST',
    body: JSON.stringify({ email, otp, new_password: newPassword }),
    fallbackError: 'Failed to reset password',
  });
}

export async function verifyPassword(
  email: string,
  password: string
): Promise<VerifyPasswordResponse> {
  return requestAuthJson('/api/auth/verify-password', {
    method: 'POST',
    body: JSON.stringify({ email, password }),
    fallbackError: 'Invalid password',
  });
}

export async function changePassword(
  oldPassword: string,
  newPassword: string
): Promise<AuthMessageResponse> {
  return requestAuthJson('/api/auth/change-password', {
    method: 'POST',
    body: JSON.stringify({
      old_password: oldPassword,
      new_password: newPassword,
    }),
    retryOnUnauthorized: true,
    fallbackError: 'Failed to change password',
  });
}
