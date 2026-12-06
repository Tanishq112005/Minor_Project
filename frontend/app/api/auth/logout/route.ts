import { NextResponse } from 'next/server';
import {
  clearAuthCookies,
  getStoredTokens,
  proxyAuthenticatedJson,
} from '@/lib/auth-server';

export async function POST() {
  const { accessToken, refreshToken } = await getStoredTokens();

  if (accessToken || refreshToken) {
    await proxyAuthenticatedJson('/auth/logout', {
      method: 'POST',
      fallbackError: 'Logout failed',
    });
  }

  const response = NextResponse.json({
    message: 'Logged out successfully.',
    status: 'success',
  });
  clearAuthCookies(response);
  return response;
}
