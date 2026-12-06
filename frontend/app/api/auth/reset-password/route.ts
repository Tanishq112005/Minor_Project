import { forwardSimplePost } from '@/lib/auth-server';

export async function POST(request: Request) {
  return forwardSimplePost(
    request,
    '/auth/reset-password',
    'Failed to reset password'
  );
}
