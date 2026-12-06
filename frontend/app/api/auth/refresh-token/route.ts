import { NextResponse } from 'next/server';
import {
  clearAuthCookies,
  getStoredTokens,
  refreshStoredTokens,
  setAuthCookies,
} from '@/lib/auth-server';

export async function POST(request: Request) {
  const { refreshToken: cookieRefreshToken } = await getStoredTokens();
  let bodyToken: string | undefined;

  try {
    const body = (await request.json()) as { refresh_token?: unknown };
    if (typeof body?.refresh_token === 'string' && body.refresh_token) {
      bodyToken = body.refresh_token;
    }
  } catch {
    // Empty body is fine when refresh token comes from HttpOnly cookie
  }

  const tokenToUse = bodyToken || cookieRefreshToken;
  if (!tokenToUse) {
    return NextResponse.json(
      { error: 'Refresh token missing' },
      { status: 401 }
    );
  }

  const refreshed = await refreshStoredTokens(tokenToUse);
  if (!refreshed) {
    const res = NextResponse.json(
      { error: 'Unable to refresh session' },
      { status: 401 }
    );
    clearAuthCookies(res);
    return res;
  }

  const res = NextResponse.json({
    refreshed: true,
    token_type: 'bearer',
    message: 'Session refreshed successfully.',
  });
  setAuthCookies(res, refreshed.accessToken, refreshed.refreshToken);
  return res;
}
