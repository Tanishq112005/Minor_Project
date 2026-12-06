import { NextResponse } from 'next/server';
import {
  applyAuthCookiesFromResult,
  parseRequestJson,
  proxyAuthenticatedJson,
  proxyBackendJson,
} from '@/lib/auth-server';

export async function POST(request: Request) {
  const body = await parseRequestJson(request);
  if (!body) {
    return NextResponse.json(
      { error: 'Invalid JSON request body' },
      { status: 400 }
    );
  }

  const password = typeof body.password === 'string' ? body.password : '';
  if (!password) {
    return NextResponse.json(
      { error: 'Password is required' },
      { status: 400 }
    );
  }

  let email = typeof body.email === 'string' ? body.email.trim() : '';
  let sessionResult: Awaited<ReturnType<typeof proxyAuthenticatedJson>> | null =
    null;

  if (!email) {
    sessionResult = await proxyAuthenticatedJson('/auth/me', {
      method: 'GET',
      fallbackError: 'Unable to determine account email',
    });
    if (sessionResult.ok && typeof sessionResult.data.email === 'string') {
      email = sessionResult.data.email;
    }
  }

  if (!email) {
    const response = NextResponse.json(
      { error: 'Email is required to verify password' },
      { status: 400 }
    );
    if (sessionResult) {
      applyAuthCookiesFromResult(response, sessionResult);
    }
    return response;
  }

  const result = await proxyBackendJson('/auth/verify-password', {
    method: 'POST',
    body: { email, password },
    fallbackError: 'Failed to verify password',
  });

  const response = NextResponse.json(result.data, { status: result.status });
  if (sessionResult) {
    applyAuthCookiesFromResult(response, sessionResult);
  }
  return response;
}
