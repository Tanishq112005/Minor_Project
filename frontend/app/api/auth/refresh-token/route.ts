import { NextResponse } from 'next/server';
import {
  clearAuthCookies,
  getStoredTokens,
  parseRequestJson,
  refreshAuthTokens,
  setAuthCookies,
} from '@/lib/auth-server';

export async function POST(request: Request) {
  const body = await parseRequestJson(request);
  const { refreshToken: cookieRefreshToken } = await getStoredTokens();

  const bodyRefreshToken =
    typeof body?.refresh_token === 'string' && body.refresh_token.trim()
      ? body.refresh_token.trim()
      : undefined;

  const refreshToken = bodyRefreshToken ?? cookieRefreshToken;

  if (!refreshToken) {
    const response = NextResponse.json(
      { error: 'Refresh token is missing. Please log in again.' },
      { status: 401 }
    );
    clearAuthCookies(response);
    return response;
  }

  const refreshResult = await refreshAuthTokens(refreshToken);

  if (!refreshResult.ok || !refreshResult.tokens) {
    const response = NextResponse.json(refreshResult.data, {
      status: refreshResult.status,
    });
    if (refreshResult.status === 401 || refreshResult.status === 404) {
      clearAuthCookies(response);
    }
    return response;
  }

  const response = NextResponse.json(
    {
      refreshed: true,
      token_type: refreshResult.tokens.tokenType,
      message: 'Session refreshed successfully.',
    },
    { status: 200 }
  );
  setAuthCookies(
    response,
    refreshResult.tokens.accessToken,
    refreshResult.tokens.refreshToken
  );
  return response;
}
