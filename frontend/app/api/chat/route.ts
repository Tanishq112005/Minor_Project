import { NextRequest } from 'next/server';
import { proxyAuthenticatedRequest } from '@/lib/auth-server';

export async function GET(req: NextRequest) {
  return proxyAuthenticatedRequest(req, '/chat', 'Failed to fetch chat sessions');
}

export async function POST(req: NextRequest) {
  return proxyAuthenticatedRequest(req, '/chat', 'Failed to create chat session');
}

export async function DELETE(req: NextRequest) {
  return proxyAuthenticatedRequest(req, '/chat', 'Failed to delete chat sessions');
}
