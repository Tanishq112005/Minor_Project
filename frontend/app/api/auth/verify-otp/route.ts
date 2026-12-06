import { forwardSimplePost } from '@/lib/auth-server';

export async function POST(request: Request) {
  return forwardSimplePost(request, '/auth/verify-otp', 'Failed to verify OTP');
}
