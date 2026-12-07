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

export interface AuthTokens {
  accessToken: string;
  refreshToken?: string;
  tokenType: string;
}

export interface RefreshAuthResult {
  ok: boolean;
  status: number;
  tokens?: AuthTokens;
  data: Record<string, unknown>;
}

export interface AuthenticatedProxyResult extends BackendProxyResult {
  refreshedTokens?: AuthTokens;
  shouldClearCookies?: boolean;
}

export async function parseRequestJson(
  request: Request
): Promise<Record<string, unknown> | null> {
  try {
    const parsed: unknown = await request.json();
    if (parsed && typeof parsed === 'object' && !Array.isArray(parsed)) {
      return parsed as Record<string, unknown>;
    }
    return null;
  } catch {
    return null;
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

export function applyAuthCookiesFromResult(
  res: NextResponse,
  result: Pick<AuthenticatedProxyResult, 'refreshedTokens' | 'shouldClearCookies'>
) {
  if (result.refreshedTokens) {
    setAuthCookies(
      res,
      result.refreshedTokens.accessToken,
      result.refreshedTokens.refreshToken
    );
  } else if (result.shouldClearCookies) {
    clearAuthCookies(res);
  }
}

export async function refreshAuthTokens(
  refreshToken: string
): Promise<RefreshAuthResult> {
  const refreshRes = await proxyBackendJson('/auth/refresh-token', {
    method: 'POST',
    body: { refresh_token: refreshToken },
    fallbackError: 'Unable to refresh session',
  });

  if (!refreshRes.ok || typeof refreshRes.data.access_token !== 'string') {
    return {
      ok: false,
      status: refreshRes.ok ? 401 : refreshRes.status,
      data: refreshRes.ok
        ? { error: 'Invalid token refresh response' }
        : refreshRes.data,
    };
  }

  const nextRefresh =
    typeof refreshRes.data.refresh_token === 'string'
      ? refreshRes.data.refresh_token
      : refreshToken;
  const tokenType =
    typeof refreshRes.data.token_type === 'string'
      ? refreshRes.data.token_type
      : 'bearer';

  return {
    ok: true,
    status: refreshRes.status,
    tokens: {
      accessToken: refreshRes.data.access_token,
      refreshToken: nextRefresh,
      tokenType,
    },
    data: refreshRes.data,
  };
}

export async function proxyAuthenticatedJson(
  path: string,
  options: {
    method?: string;
    body?: unknown;
    fallbackError?: string;
  } = {}
): Promise<AuthenticatedProxyResult> {
  const { accessToken, refreshToken } = await getStoredTokens();

  if (!accessToken && !refreshToken) {
    return {
      ok: false,
      status: 401,
      data: { error: 'Not authenticated' },
      shouldClearCookies: false,
    };
  }

  if (accessToken) {
    const primaryRes = await proxyBackendJson(path, {
      ...options,
      token: accessToken,
    });
    if (primaryRes.ok || primaryRes.status !== 401) {
      return primaryRes;
    }
  }

  if (!refreshToken) {
    return {
      ok: false,
      status: 401,
      data: { error: 'Session expired' },
      shouldClearCookies: true,
    };
  }

  const refreshResult = await refreshAuthTokens(refreshToken);
  if (!refreshResult.ok || !refreshResult.tokens) {
    return {
      ok: false,
      status: 401,
      data: refreshResult.data,
      shouldClearCookies: true,
    };
  }

  const retryRes = await proxyBackendJson(path, {
    ...options,
    token: refreshResult.tokens.accessToken,
  });

  return {
    ...retryRes,
    refreshedTokens: refreshResult.tokens,
    shouldClearCookies: !retryRes.ok && retryRes.status === 401,
  };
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
  const body = await parseRequestJson(request);
  if (!body) {
    return NextResponse.json(
      { error: 'Invalid JSON request body' },
      { status: 400 }
    );
  }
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

export async function refreshStoredTokens(
  refreshToken: string
): Promise<{ accessToken: string; refreshToken: string } | null> {
  const refreshRes = await proxyBackendJson('/auth/refresh-token', {
    method: 'POST',
    body: { refresh_token: refreshToken },
    fallbackError: 'Unable to refresh session',
  });

  if (refreshRes.ok && typeof refreshRes.data.access_token === 'string') {
    const nextAccess = refreshRes.data.access_token;
    const nextRefresh =
      typeof refreshRes.data.refresh_token === 'string'
        ? refreshRes.data.refresh_token
        : refreshToken;
    return { accessToken: nextAccess, refreshToken: nextRefresh };
  }

  return null;
}

export async function proxyAuthenticatedRequest(
  req: Request,
  backendPath: string,
  fallbackError: string = 'Failed to reach backend service'
): Promise<NextResponse> {
  const url = new URL(req.url);
  const targetUrl = `${getBackendUrl()}${backendPath}${url.search}`;

  const { accessToken, refreshToken } = await getStoredTokens();
  const explicitAuth = req.headers.get('authorization');

  const bodyBuffer =
    req.method !== 'GET' && req.method !== 'HEAD'
      ? await req.arrayBuffer()
      : undefined;

  const forward = async (bearerToken?: string) => {
    const headers = new Headers();
    const contentType = req.headers.get('content-type');
    if (contentType) headers.set('content-type', contentType);

    if (explicitAuth) {
      headers.set('authorization', explicitAuth);
    } else if (bearerToken) {
      headers.set('authorization', `Bearer ${bearerToken}`);
    }

    const init: RequestInit = {
      method: req.method,
      headers,
      cache: 'no-store',
    };
    if (bodyBuffer !== undefined) {
      init.body = bodyBuffer;
    }

    return fetch(targetUrl, init);
  };

  try {
    let upstream = await forward(accessToken);
    let refreshedPair: { accessToken: string; refreshToken: string } | null = null;
    let shouldClearCookies = false;

    if (upstream.status === 401 && !explicitAuth && refreshToken) {
      refreshedPair = await refreshStoredTokens(refreshToken);
      if (refreshedPair) {
        upstream = await forward(refreshedPair.accessToken);
      } else {
        shouldClearCookies = true;
      }
    }

    const responseHeaders = new Headers();
    const upstreamType = upstream.headers.get('content-type');
    if (upstreamType) responseHeaders.set('content-type', upstreamType);
    const cacheControl = upstream.headers.get('cache-control');
    if (cacheControl) responseHeaders.set('cache-control', cacheControl);
    if (upstreamType?.includes('text/event-stream')) {
      responseHeaders.set('cache-control', 'no-cache, no-transform');
      responseHeaders.set('x-accel-buffering', 'no');
      responseHeaders.set('connection', 'keep-alive');
    }

    const response = new NextResponse(upstream.body, {
      status: upstream.status,
      headers: responseHeaders,
    });

    if (refreshedPair) {
      setAuthCookies(
        response,
        refreshedPair.accessToken,
        refreshedPair.refreshToken
      );
    } else if (shouldClearCookies) {
      clearAuthCookies(response);
    }

    return response;
  } catch (error) {
    return NextResponse.json(
      { error: fallbackError, detail: String(error) },
      { status: 502 }
    );
  }
}
