import { NextRequest } from 'next/server';
import { proxyAuthenticatedRequest } from '@/lib/auth-server';

export const dynamic = 'force-dynamic';

async function handleAiProxy(
  req: NextRequest,
  context: { params: Promise<{ path: string[] }> }
) {
  const { path } = await context.params;
  const targetPath = `/ai/${path.join('/')}`;
  return proxyAuthenticatedRequest(req, targetPath, 'Failed to reach AI backend');
}

export async function GET(
  req: NextRequest,
  context: { params: Promise<{ path: string[] }> }
) {
  return handleAiProxy(req, context);
}

export async function POST(
  req: NextRequest,
  context: { params: Promise<{ path: string[] }> }
) {
  return handleAiProxy(req, context);
}
