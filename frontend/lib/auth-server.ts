import { cookies } from 'next/headers';
import { NextResponse } from 'next/server';

export const ACCESS_TOKEN_COOKIE = 'mitra_access_token';
export const REFRESH_TOKEN_COOKIE = 'mitra_refresh_token';

const COOKIE_BASE_OPTIONS = {
  httpOnly: true,
  sameSite: 'lax' as const,
  path: '/',
  secure: process.env.NODE_ENV === 'production',
};

export function getBackendUrl(): string {
  const url =
    process.env.BACKEND_URL ||
    process.env.NEXT_PUBLIC_BACKEND_URL ||
    process.env.NEXT_PUBLIC_API_URL ||
    'http://127.0.0.1:8000';
  return url.replace(/\/+$/, '');
}

export interface BackendProxyResult {
  ok: boolean;
  status: number;
  data: Record<string, unknown>;
}

export function extractBackendError(
  data: Record<string, unknown>,
  fallback: string
): string {
  if (typeof data.detail === 'string' && data.detail) {
    return data.detail;
  }
  if (Array.isArray(data.detail) && data.detail.length > 0) {
    const first = data.detail[0] as Record<string, unknown>;
    if (typeof first?.msg === 'string') {
      return first.msg;
    }
  }
  if (typeof data.error === 'string' && data.error) {
    return data.error;
  }
  if (typeof data.message === 'string' && data.message) {
    return data.message;
  }
  return fallback;
}

export async function proxyBackendJson(
  path: string,
  options: {
    method?: string;
    body?: unknown;
    token?: string;
    fallbackError?: string;
  } = {}
): Promise<BackendProxyResult> {
  const { method = 'POST', body, token, fallbackError = 'Backend request failed' } = options;

  const headers: Record<string, string> = {};
  if (body !== undefined) {
    headers['Content-Type'] = 'application/json';
  }
  if (token) {
    headers.Authorization = `Bearer ${token}`;
  }

  try {
    const res = await fetch(`${getBackendUrl()}${path}`, {
      method,
      headers,
      body: body !== undefined ? JSON.stringify(body) : undefined,
      cache: 'no-store',
    });

    const contentType = res.headers.get('content-type') ?? '';
    let data: Record<string, unknown> = {};

    if (contentType.includes('application/json')) {
      data = (await res.json()) as Record<string, unknown>;
    } else {
      const text = await res.text();
      if (text) {
        data = { detail: text };
      }
    }

    if (!res.ok) {
      return {
        ok: false,
        status: res.status,
        data: { ...data, error: extractBackendError(data, fallbackError) },
      };
    }

    return { ok: true, status: res.status, data };
  } catch (err) {
    const message =
      err instanceof Error ? err.message : 'Unable to reach authentication server';
    return {
      ok: false,
      status: 502,
      data: { error: message },
    };
  }
}

export function setAuthCookies(
  res: NextResponse,
  accessToken?: string,
  refreshToken?: string
) {
  if (accessToken) {
    res.cookies.set(ACCESS_TOKEN_COOKIE, accessToken, {
      ...COOKIE_BASE_OPTIONS,
      maxAge: 60 * 60 * 24,
    });
  }
  if (refreshToken) {
    res.cookies.set(REFRESH_TOKEN_COOKIE, refreshToken, {
      ...COOKIE_BASE_OPTIONS,
      maxAge: 60 * 60 * 24 * 7,
    });
  }
}

export function clearAuthCookies(res: NextResponse) {
  res.cookies.set(ACCESS_TOKEN_COOKIE, '', { ...COOKIE_BASE_OPTIONS, maxAge: 0 });
  res.cookies.set(REFRESH_TOKEN_COOKIE, '', { ...COOKIE_BASE_OPTIONS, maxAge: 0 });
}

export async function forwardAuthSessionResponse(
  backendPath: string,
  body: unknown,
  fallbackError: string
): Promise<NextResponse> {
  const result = await proxyBackendJson(backendPath, {
    method: 'POST',
    body,
    fallbackError,
  });

  if (!result.ok) {
    return NextResponse.json(result.data, { status: result.status });
  }

  const accessToken =
    typeof result.data.access_token === 'string'
      ? result.data.access_token
      : undefined;
  const refreshToken =
    typeof result.data.refresh_token === 'string'
      ? result.data.refresh_token
      : undefined;

  const response = NextResponse.json(
    {
      user: result.data.user ?? null,
      token_type: result.data.token_type ?? 'bearer',
    },
    { status: result.status }
  );
  setAuthCookies(response, accessToken, refreshToken);
  return response;
}

export async function forwardSimplePost(
  request: Request,
  backendPath: string,
  fallbackError: string
): Promise<NextResponse> {
  const body = await request.json();
  const result = await proxyBackendJson(backendPath, {
    method: 'POST',
    body,
    fallbackError,
  });
  return NextResponse.json(result.data, { status: result.status });
}

export async function getStoredTokens() {
  const cookieStore = await cookies();
  return {
    accessToken: cookieStore.get(ACCESS_TOKEN_COOKIE)?.value,
    refreshToken: cookieStore.get(REFRESH_TOKEN_COOKIE)?.value,
  };
}
