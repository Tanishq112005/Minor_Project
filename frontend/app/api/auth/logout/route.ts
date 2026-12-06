import { NextResponse } from 'next/server';
import {
  clearAuthCookies,
  getStoredTokens,
  proxyBackendJson,
} from '@/lib/auth-server';

export async function POST() {
  const { accessToken } = await getStoredTokens();

  if (accessToken) {
    await proxyBackendJson('/auth/logout', {
      method: 'POST',
      token: accessToken,
      fallbackError: 'Logout failed',
    });
  }

  const response = NextResponse.json({ message: 'Logged out successfully.' });
  clearAuthCookies(response);
  return response;
}
