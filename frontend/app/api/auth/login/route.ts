import { NextResponse } from 'next/server';
import { forwardAuthSessionResponse, parseRequestJson } from '@/lib/auth-server';

export async function POST(request: Request) {
  const body = await parseRequestJson(request);
  if (!body) {
    return NextResponse.json(
      { error: 'Invalid JSON request body' },
      { status: 400 }
    );
  }
  return forwardAuthSessionResponse(
    '/auth/login',
    body,
    'Invalid email or password'
  );
}
