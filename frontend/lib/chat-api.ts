'use client';

import {
  AuthApiError,
  extractAuthErrorMessage,
  refreshSession,
} from '@/lib/auth-client';

export interface BackendChatMessage {
  human_message: string;
  ai_response: string;
  time_asked: string;
}

export interface ChatSessionSummary {
  chat_session_id: string;
  user_id: string;
  title: string;
  message_count: number;
  created_at: string;
  updated_at: string;
}

export interface ChatSessionResponse {
  chat_session_id: string;
  user_id: string;
  title: string;
  messages: BackendChatMessage[];
  created_at: string;
  updated_at: string;
}

export interface ChatMessageResponse {
  message: string;
  status: string;
}

export interface CreateChatPayload {
  title?: string;
  initial_message?: string | null;
}

export interface CreateMessagePayload {
  human_message: string;
  ai_response?: string | null;
}

export interface UiChatMessage {
  id: string;
  role: 'user' | 'avatar';
  text: string;
  timestamp: string;
  isStreaming?: boolean;
  sources?: string[];
}

export function formatChatTimestamp(isoString?: string): string {
  const date = isoString ? new Date(isoString) : new Date();
  if (Number.isNaN(date.getTime())) {
    return new Date().toLocaleTimeString([], {
      hour: '2-digit',
      minute: '2-digit',
    });
  }
  return date.toLocaleTimeString([], {
    hour: '2-digit',
    minute: '2-digit',
  });
}

export function deriveChatTitle(message: string): string {
  const trimmed = message.trim().replace(/\s+/g, ' ');
  if (!trimmed) return 'New Conversation';
  return trimmed.length > 40 ? `${trimmed.slice(0, 37)}...` : trimmed;
}

export function generateLocalSessionId(): string {
  if (typeof crypto !== 'undefined' && typeof crypto.randomUUID === 'function') {
    return crypto.randomUUID();
  }
  return `session-${Date.now()}-${Math.random().toString(36).slice(2, 10)}`;
}

export function mapBackendMessagesToUi(
  sessionId: string,
  messages: BackendChatMessage[]
): UiChatMessage[] {
  const uiMessages: UiChatMessage[] = [];

  messages.forEach((turn, idx) => {
    const timestamp = formatChatTimestamp(turn.time_asked);
    if (turn.human_message && turn.human_message.trim()) {
      uiMessages.push({
        id: `${sessionId}-turn-${idx}-u`,
        role: 'user',
        text: turn.human_message,
        timestamp,
      });
    }
    if (turn.ai_response && turn.ai_response.trim()) {
      uiMessages.push({
        id: `${sessionId}-turn-${idx}-a`,
        role: 'avatar',
        text: turn.ai_response,
        timestamp,
      });
    }
  });

  return uiMessages;
}

async function parseResponseBody(res: Response): Promise<unknown> {
  const contentType = res.headers.get('content-type') ?? '';
  if (!contentType.includes('application/json')) {
    return null;
  }
  try {
    return await res.json();
  } catch {
    return null;
  }
}

async function requestChatJson<T>(
  url: string,
  options: RequestInit & { fallbackError?: string } = {}
): Promise<T> {
  const { fallbackError = 'Chat request failed', headers, ...init } = options;

  const makeRequest = () =>
    fetch(url, {
      ...init,
      headers: {
        ...(init.body ? { 'Content-Type': 'application/json' } : {}),
        ...(headers ?? {}),
      },
      cache: 'no-store',
    });

  let res = await makeRequest();

  if (res.status === 401) {
    try {
      await refreshSession();
      res = await makeRequest();
    } catch {
      // Let caller handle 401
    }
  }

  const data = await parseResponseBody(res);
  if (!res.ok) {
    const errorRecord =
      data && typeof data === 'object' && !Array.isArray(data)
        ? (data as Record<string, unknown>)
        : null;
    throw new AuthApiError(
      extractAuthErrorMessage(errorRecord, fallbackError),
      res.status
    );
  }

  return data as T;
}

export async function listChats(): Promise<ChatSessionSummary[]> {
  return requestChatJson<ChatSessionSummary[]>('/api/chat', {
    method: 'GET',
    fallbackError: 'Failed to load chat conversations',
  });
}

export async function createChat(
  payload: CreateChatPayload = { title: 'New Conversation' }
): Promise<ChatSessionResponse> {
  return requestChatJson<ChatSessionResponse>('/api/chat', {
    method: 'POST',
    body: JSON.stringify(payload),
    fallbackError: 'Failed to create new conversation',
  });
}

export async function getChat(
  chatSessionId: string
): Promise<ChatSessionResponse> {
  return requestChatJson<ChatSessionResponse>(
    `/api/chat/${encodeURIComponent(chatSessionId)}`,
    {
      method: 'GET',
      fallbackError: 'Failed to load conversation history',
    }
  );
}

export async function reloadChat(
  chatSessionId: string
): Promise<ChatSessionResponse> {
  return requestChatJson<ChatSessionResponse>(
    `/api/chat/${encodeURIComponent(chatSessionId)}/reload`,
    {
      method: 'POST',
      fallbackError: 'Failed to reload and sync conversation',
    }
  );
}

export async function addChatMessage(
  chatSessionId: string,
  payload: CreateMessagePayload
): Promise<ChatSessionResponse> {
  return requestChatJson<ChatSessionResponse>(
    `/api/chat/${encodeURIComponent(chatSessionId)}/message`,
    {
      method: 'POST',
      body: JSON.stringify(payload),
      fallbackError: 'Failed to save message to conversation',
    }
  );
}

export async function updateChatTitle(
  chatSessionId: string,
  title: string
): Promise<ChatMessageResponse> {
  return requestChatJson<ChatMessageResponse>(
    `/api/chat/${encodeURIComponent(chatSessionId)}/title`,
    {
      method: 'PATCH',
      body: JSON.stringify({ title }),
      fallbackError: 'Failed to update conversation title',
    }
  );
}

export async function deleteChat(
  chatSessionId: string
): Promise<ChatMessageResponse> {
  return requestChatJson<ChatMessageResponse>(
    `/api/chat/${encodeURIComponent(chatSessionId)}`,
    {
      method: 'DELETE',
      fallbackError: 'Failed to delete conversation',
    }
  );
}

export async function deleteAllChats(): Promise<ChatMessageResponse> {
  return requestChatJson<ChatMessageResponse>('/api/chat', {
    method: 'DELETE',
    fallbackError: 'Failed to delete all conversations',
  });
}
