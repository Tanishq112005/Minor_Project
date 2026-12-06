import { NextRequest } from 'next/server';
import { proxyAuthenticatedRequest } from '@/lib/auth-server';

async function handleChatProxy(
  req: NextRequest,
  context: { params: Promise<{ path: string[] }> }
) {
  const { path } = await context.params;
  const encodedSegments = path.map((segment) => encodeURIComponent(segment));
  const targetPath = `/chat/${encodedSegments.join('/')}`;
  return proxyAuthenticatedRequest(
    req,
    targetPath,
    'Failed to reach Chat backend'
  );
}

export async function GET(
  req: NextRequest,
  context: { params: Promise<{ path: string[] }> }
) {
  return handleChatProxy(req, context);
}

export async function POST(
  req: NextRequest,
  context: { params: Promise<{ path: string[] }> }
) {
  return handleChatProxy(req, context);
}

export async function PATCH(
  req: NextRequest,
  context: { params: Promise<{ path: string[] }> }
) {
  return handleChatProxy(req, context);
}

export async function DELETE(
  req: NextRequest,
  context: { params: Promise<{ path: string[] }> }
) {
  return handleChatProxy(req, context);
}
