import { NextResponse } from 'next/server';
import {
  applyAuthCookiesFromResult,
  proxyAuthenticatedJson,
} from '@/lib/auth-server';

export async function GET() {
  const result = await proxyAuthenticatedJson('/auth/me', {
    method: 'GET',
    fallbackError: 'Session expired',
  });

  if (!result.ok) {
    const response = NextResponse.json({ user: null }, { status: result.status });
    applyAuthCookiesFromResult(response, result);
    return response;
  }

  const response = NextResponse.json({ user: result.data });
  applyAuthCookiesFromResult(response, result);
  return response;
}
