import { NextResponse } from 'next/server';
import {
  applyAuthCookiesFromResult,
  parseRequestJson,
  proxyAuthenticatedJson,
} from '@/lib/auth-server';

export async function POST(request: Request) {
  const body = await parseRequestJson(request);
  if (!body) {
    return NextResponse.json(
      { error: 'Invalid JSON request body' },
      { status: 400 }
    );
  }

  const oldPassword =
    typeof body.old_password === 'string' ? body.old_password : '';
  const newPassword =
    typeof body.new_password === 'string' ? body.new_password : '';

  if (!oldPassword || !newPassword) {
    return NextResponse.json(
      { error: 'Both current password and new password are required' },
      { status: 400 }
    );
  }

  const result = await proxyAuthenticatedJson('/auth/change-password', {
    method: 'POST',
    body: {
      old_password: oldPassword,
      new_password: newPassword,
    },
    fallbackError: 'Failed to change password',
  });

  const response = NextResponse.json(result.data, { status: result.status });
  applyAuthCookiesFromResult(response, result);
  return response;
}
