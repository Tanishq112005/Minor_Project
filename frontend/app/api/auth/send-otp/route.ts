import { forwardSimplePost } from '@/lib/auth-server';

export async function POST(request: Request) {
  return forwardSimplePost(request, '/auth/send-otp', 'Failed to send OTP');
}
