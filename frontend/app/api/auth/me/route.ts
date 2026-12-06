import { NextResponse } from 'next/server';
import {
  clearAuthCookies,
  getStoredTokens,
  proxyBackendJson,
  setAuthCookies,
} from '@/lib/auth-server';

export async function GET() {
  const { accessToken, refreshToken } = await getStoredTokens();

  if (!accessToken && !refreshToken) {
    return NextResponse.json({ user: null }, { status: 401 });
  }

  if (accessToken) {
    const meRes = await proxyBackendJson('/auth/me', {
      method: 'GET',
      token: accessToken,
      fallbackError: 'Session expired',
    });

    if (meRes.ok) {
      return NextResponse.json({ user: meRes.data });
    }
  }

  if (refreshToken) {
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

      const meRetry = await proxyBackendJson('/auth/me', {
        method: 'GET',
        token: nextAccess,
        fallbackError: 'Unable to load user profile',
      });

      if (meRetry.ok) {
        const response = NextResponse.json({ user: meRetry.data });
        setAuthCookies(response, nextAccess, nextRefresh);
        return response;
      }
    }
  }

  const response = NextResponse.json({ user: null }, { status: 401 });
  clearAuthCookies(response);
  return response;
}
