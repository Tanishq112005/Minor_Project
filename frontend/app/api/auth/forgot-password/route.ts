import { forwardSimplePost } from '@/lib/auth-server';

export async function POST(request: Request) {
  return forwardSimplePost(
    request,
    '/auth/forgot-password',
    'Failed to send password reset OTP'
  );
}
