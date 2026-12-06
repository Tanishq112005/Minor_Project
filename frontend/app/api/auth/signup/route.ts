import { forwardAuthSessionResponse } from '@/lib/auth-server';

export async function POST(request: Request) {
  const body = await request.json();
  return forwardAuthSessionResponse(
    '/auth/signup',
    body,
    'Failed to create account'
  );
}
