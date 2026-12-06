'use client';

import React, { useState, useRef, useEffect, useCallback } from 'react';
import Link from 'next/link';
import {
  Search,
  PanelLeft,
  SquarePen,
  Plus,
  Mic,
  MicOff,
  ArrowUp,
  ChevronDown,
  Sparkles,
  Volume2,
  VolumeX,
  FolderKanban,
  Radio,
  Terminal,
  Paperclip,
  Loader2,
  Play,
  Video,
  VideoOff,
  Trash2,
  Pencil,
  Check,
  X,
  RefreshCw,
  LogIn,
  MessageSquare,
} from 'lucide-react';
import { createClient, type AnamClient } from '@anam-ai/js-sdk';
import { ChatProse } from '@/components/chat/chat-prose';
import { getCurrentUser, type AuthUser } from '@/lib/auth-client';
import {
  createChat,
  deleteAllChats,
  deleteChat,
  deriveChatTitle,
  formatChatTimestamp,
  generateLocalSessionId,
  getChat,
  listChats,
  mapBackendMessagesToUi,
  reloadChat,
  updateChatTitle,
  type UiChatMessage,
} from '@/lib/chat-api';

interface ChatSession {
  id: string;
  title: string;
  messages: UiChatMessage[];
  messageCount?: number;
  updatedAt?: string;
  isPersisted: boolean;
  loaded?: boolean;
}

const MODELS = [
  'Gemini 4 Hydrogen Low',
  'Gemini 4 Hydrogen Pro',
  'Mitra Core v2',
];

function syncSessionInUrl(sessionId: string | null) {
  if (typeof window === 'undefined') return;
  const url = new URL(window.location.href);
  if (sessionId) {
    url.searchParams.set('session', sessionId);
  } else {
    url.searchParams.delete('session');
  }
  window.history.replaceState({}, '', url.toString());
}

export function BentoChatUI() {
  const [user, setUser] = useState<AuthUser | null>(null);
  const [isAuthChecked, setIsAuthChecked] = useState(false);

  const [sessions, setSessions] = useState<ChatSession[]>([]);
  const [activeSessionId, setActiveSessionId] = useState<string>('');
  const [inputValue, setInputValue] = useState('');
  const [searchQuery, setSearchQuery] = useState('');
  const [showSearch, setShowSearch] = useState(false);
  const [showMobileHistory, setShowMobileHistory] = useState(false);
  const [selectedModel, setSelectedModel] = useState(MODELS[0]);
  const [showModelMenu, setShowModelMenu] = useState(false);

  const [isInitializingChats, setIsInitializingChats] = useState(true);
  const [isCreatingChat, setIsCreatingChat] = useState(false);
  const [isLoadingSession, setIsLoadingSession] = useState(false);
  const [isSyncingSession, setIsSyncingSession] = useState(false);
  const [deletingSessionId, setDeletingSessionId] = useState<string | null>(null);
  const [confirmClearAll, setConfirmClearAll] = useState(false);
  const [isClearingAll, setIsClearingAll] = useState(false);
  const [editingSessionId, setEditingSessionId] = useState<string | null>(null);
  const [editingTitle, setEditingTitle] = useState('');
  const [chatError, setChatError] = useState<string | null>(null);

  const [isThinking, setIsThinking] = useState(false);
  const [isSpeaking, setIsSpeaking] = useState(false);
  const [isMuted, setIsMuted] = useState(false);
  const [isListening, setIsListening] = useState(false);
  const [isTranscribing, setIsTranscribing] = useState(false);
  const [sttError, setSttError] = useState<string | null>(null);
  const [anamConnected, setAnamConnected] = useState(false);
  const [isConnectingAnam, setIsConnectingAnam] = useState(false);
  const [anamError, setAnamError] = useState<string | null>(null);

  const transcriptEndRef = useRef<HTMLDivElement>(null);
  const audioRef = useRef<HTMLAudioElement | null>(null);
  const mediaRecorderRef = useRef<MediaRecorder | null>(null);
  const audioChunksRef = useRef<Blob[]>([]);
  const anamClientRef = useRef<AnamClient | null>(null);
  const anamAutoStartedRef = useRef(false);

  const activeSession: ChatSession = sessions.find(
    (s) => s.id === activeSessionId
  ) ??
    sessions[0] ?? {
      id: activeSessionId || 'pending',
      title: 'New Conversation',
      messages: [],
      isPersisted: false,
      loaded: true,
    };

  useEffect(() => {
    transcriptEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [activeSession.messages]);

  // Load authenticated user and existing chat conversations from backend
  useEffect(() => {
    let active = true;

    async function initChatWorkspace() {
      setIsInitializingChats(true);
      setChatError(null);

      try {
        const currentUser = await getCurrentUser();
        if (!active) return;
        setUser(currentUser);
        setIsAuthChecked(true);

        if (!currentUser) {
          const guestId = generateLocalSessionId();
          setSessions([
            {
              id: guestId,
              title: 'New Conversation',
              messages: [],
              isPersisted: false,
              loaded: true,
            },
          ]);
          setActiveSessionId(guestId);
          return;
        }

        const summaries = await listChats();
        if (!active) return;

        const mappedSessions: ChatSession[] = summaries.map((summary) => ({
          id: summary.chat_session_id,
          title: summary.title || 'New Conversation',
          messages: [],
          messageCount: summary.message_count,
          updatedAt: summary.updated_at,
          isPersisted: true,
          loaded: false,
        }));

        const requestedId =
          typeof window !== 'undefined'
            ? new URLSearchParams(window.location.search).get('session')
            : null;

        const targetId =
          requestedId && mappedSessions.some((s) => s.id === requestedId)
            ? requestedId
            : mappedSessions[0]?.id ?? '';

        if (!targetId) {
          const created = await createChat({ title: 'New Conversation' });
          if (!active) return;
          const createdSession: ChatSession = {
            id: created.chat_session_id,
            title: created.title,
            messages: mapBackendMessagesToUi(
              created.chat_session_id,
              created.messages
            ),
            messageCount: created.messages.length,
            updatedAt: created.updated_at,
            isPersisted: true,
            loaded: true,
          };
          setSessions([createdSession]);
          setActiveSessionId(created.chat_session_id);
          syncSessionInUrl(created.chat_session_id);
          return;
        }

        setSessions(mappedSessions);
        setActiveSessionId(targetId);
        syncSessionInUrl(targetId);

        setIsLoadingSession(true);
        try {
          const fullChat = await getChat(targetId);
          if (!active) return;
          const uiMsgs = mapBackendMessagesToUi(
            fullChat.chat_session_id,
            fullChat.messages
          );
          setSessions((prev) =>
            prev.map((s) =>
              s.id === fullChat.chat_session_id
                ? {
                    ...s,
                    title: fullChat.title,
                    messages: uiMsgs,
                    messageCount: fullChat.messages.length,
                    updatedAt: fullChat.updated_at,
                    loaded: true,
                  }
                : s
            )
          );
        } catch (err) {
          if (active) {
            setChatError(
              err instanceof Error
                ? err.message
                : 'Failed to load conversation history'
            );
          }
        } finally {
          if (active) setIsLoadingSession(false);
        }
      } catch (err) {
        if (!active) return;
        setIsAuthChecked(true);
        setChatError(
          err instanceof Error
            ? err.message
            : 'Unable to load chats from backend'
        );
        const fallbackId = generateLocalSessionId();
        setSessions([
          {
            id: fallbackId,
            title: 'New Conversation',
            messages: [],
            isPersisted: false,
            loaded: true,
          },
        ]);
        setActiveSessionId(fallbackId);
      } finally {
        if (active) setIsInitializingChats(false);
      }
    }

    initChatWorkspace();
    return () => {
      active = false;
    };
  }, []);

  const toggleAnamAvatar = useCallback(async () => {
    setAnamError(null);
    if (anamConnected && anamClientRef.current) {
      try {
        await anamClientRef.current.stopStreaming();
      } catch {
        // ignore stop errors
      }
      anamClientRef.current = null;
      setAnamConnected(false);
      return;
    }

    setIsConnectingAnam(true);
    try {
      const res = await fetch('/api/ai/anam-session', { method: 'POST' });
      if (!res.ok) {
        const errText = await res.text();
        throw new Error(`Anam session failed (${res.status}): ${errText}`);
      }
      const { sessionToken } = await res.json();
      const client = createClient(sessionToken, {
        disableInputAudio: true,
      });
      anamClientRef.current = client;
      setAnamConnected(true);
      await new Promise((r) => setTimeout(r, 50));
      await client.streamToVideoElement('anam-avatar-video');
    } catch (err) {
      setAnamError(
        err instanceof Error ? err.message : 'Failed to connect Anam avatar'
      );
      anamClientRef.current = null;
      setAnamConnected(false);
    } finally {
      setIsConnectingAnam(false);
    }
  }, [anamConnected]);

  useEffect(() => {
    if (!anamAutoStartedRef.current) {
      anamAutoStartedRef.current = true;
      toggleAnamAvatar();
    }

    const handleBeforeUnload = () => {
      if (anamClientRef.current?.isStreaming()) {
        anamClientRef.current.stopStreaming().catch(() => {});
      }
    };
    window.addEventListener('beforeunload', handleBeforeUnload);

    return () => {
      window.removeEventListener('beforeunload', handleBeforeUnload);
      if (anamClientRef.current?.isStreaming()) {
        anamClientRef.current.stopStreaming().catch(() => {});
      }
    };
  }, [toggleAnamAvatar]);

  // Play TTS via Anam Avatar when connected (synchronized lip-sync), else /api/ai/tts
  const playTTS = useCallback(
    async (text: string) => {
      if (isMuted || !text.trim()) return;

      if (anamConnected && anamClientRef.current) {
        try {
          setIsSpeaking(true);
          await anamClientRef.current.talk(text);
        } catch {
          // Fallback to /api/ai/tts if Anam talk fails
        } finally {
          setIsSpeaking(false);
        }
        return;
      }

      try {
        setIsSpeaking(true);
        const res = await fetch('/api/ai/tts', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ text }),
        });
        if (!res.ok) {
          setIsSpeaking(false);
          return;
        }
        const blob = await res.blob();
        const url = URL.createObjectURL(blob);
        if (audioRef.current) {
          audioRef.current.pause();
        }
        const audio = new Audio(url);
        audioRef.current = audio;
        audio.onended = () => {
          setIsSpeaking(false);
          URL.revokeObjectURL(url);
        };
        audio.onerror = () => {
          setIsSpeaking(false);
          URL.revokeObjectURL(url);
        };
        await audio.play();
      } catch {
        setIsSpeaking(false);
      }
    },
    [isMuted, anamConnected]
  );

  // Refresh sidebar summaries from GET /api/chat (also drains backend fallback queue)
  const refreshChatList = useCallback(async () => {
    if (!user) return;
    try {
      const summaries = await listChats();
      setSessions((prev) => {
        const prevMap = new Map(prev.map((s) => [s.id, s]));
        const merged = summaries.map((summary) => {
          const existing = prevMap.get(summary.chat_session_id);
          return {
            id: summary.chat_session_id,
            title: summary.title || existing?.title || 'New Conversation',
            messages: existing?.messages ?? [],
            messageCount: summary.message_count,
            updatedAt: summary.updated_at,
            isPersisted: true,
            loaded: existing?.loaded ?? false,
          };
        });
        return merged;
      });
    } catch {
      // Keep local list if refresh fails transiently
    }
  }, [user]);

  // Load particular session history from GET /api/chat/{chat_session_id}
  const loadSession = async (sessionId: string) => {
    setActiveSessionId(sessionId);
    setShowMobileHistory(false);
    setChatError(null);
    syncSessionInUrl(sessionId);

    const target = sessions.find((s) => s.id === sessionId);
    if (!target?.isPersisted) return;

    setIsLoadingSession(true);
    try {
      const data = await getChat(sessionId);
      const mapped = mapBackendMessagesToUi(data.chat_session_id, data.messages);
      setSessions((prev) =>
        prev.map((s) =>
          s.id === sessionId
            ? {
                ...s,
                title: data.title,
                messages: mapped,
                messageCount: data.messages.length,
                updatedAt: data.updated_at,
                loaded: true,
              }
            : s
        )
      );
    } catch (err) {
      setChatError(
        err instanceof Error
          ? err.message
          : 'Failed to load conversation from server'
      );
    } finally {
      setIsLoadingSession(false);
    }
  };

  // Explicitly reload and sync MongoDB + Redis via POST /api/chat/{chat_session_id}/reload
  const handleReloadSession = async () => {
    if (!activeSession.isPersisted || isSyncingSession || isThinking) return;
    setIsSyncingSession(true);
    setChatError(null);
    try {
      const data = await reloadChat(activeSession.id);
      const mapped = mapBackendMessagesToUi(data.chat_session_id, data.messages);
      setSessions((prev) =>
        prev.map((s) =>
          s.id === data.chat_session_id
            ? {
                ...s,
                title: data.title,
                messages: mapped,
                messageCount: data.messages.length,
                updatedAt: data.updated_at,
                loaded: true,
              }
            : s
        )
      );
    } catch (err) {
      setChatError(
        err instanceof Error ? err.message : 'Failed to sync conversation'
      );
    } finally {
      setIsSyncingSession(false);
    }
  };

  // Create a brand new conversation with a fresh backend-generated ID (POST /api/chat)
  const handleNewChat = async () => {
    if (isCreatingChat || isThinking) return;
    setChatError(null);
    setShowMobileHistory(false);

    if (!user) {
      const newId = generateLocalSessionId();
      const newSession: ChatSession = {
        id: newId,
        title: 'New Conversation',
        messages: [],
        isPersisted: false,
        loaded: true,
      };
      setSessions((prev) => [newSession, ...prev]);
      setActiveSessionId(newId);
      syncSessionInUrl(newId);
      return;
    }

    setIsCreatingChat(true);
    try {
      const created = await createChat({ title: 'New Conversation' });
      const newSession: ChatSession = {
        id: created.chat_session_id,
        title: created.title,
        messages: mapBackendMessagesToUi(
          created.chat_session_id,
          created.messages
        ),
        messageCount: created.messages.length,
        updatedAt: created.updated_at,
        isPersisted: true,
        loaded: true,
      };
      setSessions((prev) => [newSession, ...prev]);
      setActiveSessionId(created.chat_session_id);
      syncSessionInUrl(created.chat_session_id);
    } catch (err) {
      setChatError(
        err instanceof Error ? err.message : 'Failed to create new conversation'
      );
    } finally {
      setIsCreatingChat(false);
    }
  };

  // Update chat title (PATCH /api/chat/{chat_session_id}/title)
  const handleStartRename = (
    e: React.MouseEvent,
    session: ChatSession
  ) => {
    e.stopPropagation();
    setEditingSessionId(session.id);
    setEditingTitle(session.title);
  };

  const handleSaveRename = async (sessionId: string) => {
    const trimmed = editingTitle.trim();
    setEditingSessionId(null);
    if (!trimmed) return;

    const target = sessions.find((s) => s.id === sessionId);
    if (!target || trimmed === target.title) return;

    setSessions((prev) =>
      prev.map((s) => (s.id === sessionId ? { ...s, title: trimmed } : s))
    );

    if (target.isPersisted) {
      try {
        await updateChatTitle(sessionId, trimmed);
      } catch (err) {
        setChatError(
          err instanceof Error ? err.message : 'Failed to rename conversation'
        );
        setSessions((prev) =>
          prev.map((s) =>
            s.id === sessionId ? { ...s, title: target.title } : s
          )
        );
      }
    }
  };

  // Delete a single chat (DELETE /api/chat/{chat_session_id})
  const handleDeleteChat = async (
    e: React.MouseEvent,
    session: ChatSession
  ) => {
    e.stopPropagation();
    if (deletingSessionId || isThinking) return;

    setChatError(null);
    setDeletingSessionId(session.id);

    try {
      if (session.isPersisted) {
        await deleteChat(session.id);
      }

      const remaining = sessions.filter((s) => s.id !== session.id);
      if (remaining.length > 0) {
        setSessions(remaining);
        if (activeSessionId === session.id) {
          const next = remaining[0];
          setActiveSessionId(next.id);
          syncSessionInUrl(next.id);
          if (next.isPersisted && !next.loaded) {
            setIsLoadingSession(true);
            try {
              const fullChat = await getChat(next.id);
              const mapped = mapBackendMessagesToUi(
                fullChat.chat_session_id,
                fullChat.messages
              );
              setSessions((prev) =>
                prev.map((s) =>
                  s.id === next.id
                    ? {
                        ...s,
                        title: fullChat.title,
                        messages: mapped,
                        messageCount: fullChat.messages.length,
                        updatedAt: fullChat.updated_at,
                        loaded: true,
                      }
                    : s
                )
              );
            } finally {
              setIsLoadingSession(false);
            }
          }
        }
      } else if (user) {
        const created = await createChat({ title: 'New Conversation' });
        const fresh: ChatSession = {
          id: created.chat_session_id,
          title: created.title,
          messages: [],
          messageCount: 0,
          updatedAt: created.updated_at,
          isPersisted: true,
          loaded: true,
        };
        setSessions([fresh]);
        setActiveSessionId(fresh.id);
        syncSessionInUrl(fresh.id);
      } else {
        const guestId = generateLocalSessionId();
        setSessions([
          {
            id: guestId,
            title: 'New Conversation',
            messages: [],
            isPersisted: false,
            loaded: true,
          },
        ]);
        setActiveSessionId(guestId);
        syncSessionInUrl(guestId);
      }
    } catch (err) {
      setChatError(
        err instanceof Error ? err.message : 'Failed to delete conversation'
      );
    } finally {
      setDeletingSessionId(null);
    }
  };

  // Delete all user chats (DELETE /api/chat)
  const handleDeleteAllChats = async () => {
    if (isClearingAll || isThinking) return;
    setIsClearingAll(true);
    setChatError(null);

    try {
      if (user) {
        await deleteAllChats();
        const created = await createChat({ title: 'New Conversation' });
        const fresh: ChatSession = {
          id: created.chat_session_id,
          title: created.title,
          messages: [],
          messageCount: 0,
          updatedAt: created.updated_at,
          isPersisted: true,
          loaded: true,
        };
        setSessions([fresh]);
        setActiveSessionId(fresh.id);
        syncSessionInUrl(fresh.id);
      } else {
        const guestId = generateLocalSessionId();
        setSessions([
          {
            id: guestId,
            title: 'New Conversation',
            messages: [],
            isPersisted: false,
            loaded: true,
          },
        ]);
        setActiveSessionId(guestId);
        syncSessionInUrl(guestId);
      }
      setConfirmClearAll(false);
    } catch (err) {
      setChatError(
        err instanceof Error ? err.message : 'Failed to clear conversations'
      );
    } finally {
      setIsClearingAll(false);
    }
  };

  // Send message to /api/ai/chat/stream (with /api/ai/chat fallback)
  const handleSend = async (overrideText?: string) => {
    const trimmed = (overrideText ?? inputValue).trim();
    if (!trimmed || isThinking || isCreatingChat) return;

    setChatError(null);
    const derivedTitle = deriveChatTitle(trimmed);

    // Ensure we have a real backend-generated chat_session_id when authenticated
    let targetSessionId = activeSession.id;
    let isPersisted = activeSession.isPersisted;

    if (user && (!isPersisted || !targetSessionId || targetSessionId === 'pending')) {
      try {
        const created = await createChat({ title: derivedTitle });
        targetSessionId = created.chat_session_id;
        isPersisted = true;
        const createdSession: ChatSession = {
          id: targetSessionId,
          title: created.title,
          messages: [],
          messageCount: 0,
          updatedAt: created.updated_at,
          isPersisted: true,
          loaded: true,
        };
        setSessions((prev) => [
          createdSession,
          ...prev.filter((s) => s.id !== activeSession.id),
        ]);
        setActiveSessionId(targetSessionId);
        syncSessionInUrl(targetSessionId);
      } catch (err) {
        setChatError(
          err instanceof Error
            ? err.message
            : 'Unable to initialize backend chat session'
        );
        return;
      }
    } else if (!targetSessionId || targetSessionId === 'pending') {
      targetSessionId = generateLocalSessionId();
      setSessions((prev) => [
        {
          id: targetSessionId,
          title: derivedTitle,
          messages: [],
          isPersisted: false,
          loaded: true,
        },
        ...prev,
      ]);
      setActiveSessionId(targetSessionId);
      syncSessionInUrl(targetSessionId);
    }

    const isFirstTurn = activeSession.messages.length === 0;
    const isDefaultTitle =
      activeSession.title === 'New Conversation' ||
      activeSession.title === 'New Chat';

    if (isPersisted && isFirstTurn && isDefaultTitle) {
      updateChatTitle(targetSessionId, derivedTitle).catch(() => {});
    }

    const now = formatChatTimestamp();
    const userMsg: UiChatMessage = {
      id: `u-${Date.now()}`,
      role: 'user',
      text: trimmed,
      timestamp: now,
    };

    const avatarMsgId = `a-${Date.now() + 1}`;
    const placeholderAvatarMsg: UiChatMessage = {
      id: avatarMsgId,
      role: 'avatar',
      text: '',
      timestamp: now,
      isStreaming: true,
    };

    setSessions((prev) =>
      prev.map((s) =>
        s.id === targetSessionId
          ? {
              ...s,
              title: isFirstTurn && isDefaultTitle ? derivedTitle : s.title,
              messages: [...s.messages, userMsg, placeholderAvatarMsg],
              loaded: true,
            }
          : s
      )
    );
    setInputValue('');
    setIsThinking(true);

    let fullText = '';
    let resolvedSessionId = targetSessionId;
    let streamSources: string[] | undefined;
    const isAnamActive = Boolean(anamClientRef.current?.isStreaming());
    const talkStream = isAnamActive
      ? anamClientRef.current!.createTalkMessageStream()
      : null;
    let usedStreaming = false;

    const appendTokenToUi = (token: string) => {
      fullText += token;
      if (talkStream?.isActive()) {
        const cleanToken = token.replace(/[*#`|_>]/g, '');
        if (cleanToken) {
          talkStream.streamMessageChunk(cleanToken, false).catch(() => {});
        }
      }
      setSessions((prev) =>
        prev.map((s) =>
          s.id === targetSessionId
            ? {
                ...s,
                messages: s.messages.map((m) =>
                  m.id === avatarMsgId ? { ...m, text: fullText } : m
                ),
              }
            : s
        )
      );
    };

    try {
      const res = await fetch('/api/ai/chat/stream', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          message: trimmed,
          session_id: targetSessionId,
          user_name: user?.name,
          user_id: user?.user_id,
        }),
      });

      if (res.ok && res.body) {
        usedStreaming = true;
        const reader = res.body.getReader();
        const decoder = new TextDecoder();
        let lineBuffer = '';

        const processSseLine = (rawLine: string) => {
          const line = rawLine.trim();
          if (!line.startsWith('data:')) return;
          const payloadStr = line.slice(5).trim();
          if (!payloadStr || payloadStr === '[DONE]') return;

          try {
            const parsed = JSON.parse(payloadStr) as {
              type?: string;
              session_id?: string;
              sources?: string[];
              content?: string;
              token?: string;
              delta?: string;
              response?: string;
            };

            if (parsed.session_id && !targetSessionId) {
              resolvedSessionId = parsed.session_id;
            }
            if (parsed.type === 'sources' && Array.isArray(parsed.sources)) {
              streamSources = parsed.sources;
              return;
            }
            if (parsed.type === 'start' || parsed.type === 'done') {
              return;
            }

            const token =
              parsed.content ??
              parsed.token ??
              parsed.delta ??
              parsed.response ??
              '';
            if (token) {
              appendTokenToUi(token);
            }
          } catch {
            appendTokenToUi(payloadStr);
          }
        };

        while (true) {
          const { done, value } = await reader.read();
          if (done) break;
          lineBuffer += decoder.decode(value, { stream: true });
          const lines = lineBuffer.split('\n');
          lineBuffer = lines.pop() ?? '';
          for (const line of lines) {
            processSseLine(line);
          }
        }
        if (lineBuffer.trim()) {
          processSseLine(lineBuffer);
        }

        if (talkStream?.isActive()) {
          await talkStream.streamMessageChunk('', true).catch(() => {});
        }
      } else {
        // Fallback to synchronous /api/ai/chat
        const syncRes = await fetch('/api/ai/chat', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({
            message: trimmed,
            session_id: targetSessionId,
            user_name: user?.name,
            user_id: user?.user_id,
          }),
        });
        if (syncRes.ok) {
          const data = await syncRes.json();
          fullText =
            data.response || data.reply || data.message || 'Response received.';
          if (Array.isArray(data.sources)) {
            streamSources = data.sources;
          }
          if (data.session_id && !targetSessionId) {
            resolvedSessionId = data.session_id;
          }
          if (isAnamActive && fullText && !isMuted) {
            anamClientRef.current?.talk(fullText).catch(() => {});
          }
        } else {
          fullText =
            'Unable to reach the AI backend right now. Please try again.';
        }
      }
    } catch {
      fullText = 'Connection error while contacting the AI backend.';
    } finally {
      setIsThinking(false);
      setSessions((prev) =>
        prev.map((s) => {
          if (s.id !== targetSessionId) return s;
          return {
            ...s,
            id: resolvedSessionId,
            messageCount: Math.max(
              s.messageCount ?? 0,
              Math.ceil(s.messages.length / 2)
            ),
            messages: s.messages.map((m) =>
              m.id === avatarMsgId
                ? {
                    ...m,
                    text: fullText || 'Done.',
                    isStreaming: false,
                    sources: streamSources,
                  }
                : m
            ),
          };
        })
      );

      if (resolvedSessionId !== targetSessionId) {
        setActiveSessionId(resolvedSessionId);
        syncSessionInUrl(resolvedSessionId);
      }

      if (user) {
        refreshChatList();
      }

      if (fullText && !isAnamActive) {
        playTTS(fullText);
      } else if (usedStreaming && isAnamActive && !isMuted) {
        // Anam WebRTC video+audio stream handles synchronized playback
      }
    }
  };

  // Voice input via /api/ai/stt
  const toggleListening = async () => {
    setSttError(null);
    if (isListening) {
      mediaRecorderRef.current?.stop();
      setIsListening(false);
      return;
    }

    try {
      const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
      const recorder = new MediaRecorder(stream);
      audioChunksRef.current = [];

      recorder.ondataavailable = (e) => {
        if (e.data.size > 0) audioChunksRef.current.push(e.data);
      };

      recorder.onstop = async () => {
        stream.getTracks().forEach((t) => t.stop());
        const audioBlob = new Blob(audioChunksRef.current, {
          type: 'audio/webm',
        });
        if (audioBlob.size === 0) {
          setSttError('No audio captured. Please try speaking again.');
          return;
        }

        const formData = new FormData();
        formData.append('file', audioBlob, 'recording.webm');

        setIsTranscribing(true);
        try {
          const res = await fetch('/api/ai/stt', {
            method: 'POST',
            body: formData,
          });
          if (res.ok) {
            const data = await res.json();
            const transcript = (data.text || data.transcript || '').trim();
            if (transcript) {
              await handleSend(transcript);
            } else {
              setSttError('Could not transcribe any speech. Please try again.');
            }
          } else {
            const errText = await res.text();
            setSttError(`Speech-to-text failed (${res.status}): ${errText}`);
          }
        } catch (err) {
          setSttError(
            err instanceof Error ? err.message : 'Failed to reach /api/ai/stt'
          );
        } finally {
          setIsTranscribing(false);
        }
      };

      mediaRecorderRef.current = recorder;
      recorder.start();
      setIsListening(true);
    } catch (err) {
      setSttError(
        err instanceof Error
          ? err.message
          : 'Microphone access denied or unavailable.'
      );
      setIsListening(false);
    }
  };

  const filteredSessions = sessions.filter((s) =>
    s.title.toLowerCase().includes(searchQuery.toLowerCase())
  );

  const statusLabel = isTranscribing
    ? 'Transcribing'
    : isThinking
    ? 'Thinking'
    : isSpeaking
    ? 'Speaking'
    : isListening
    ? 'Listening'
    : 'Ready';

  const renderSidebarContent = () => (
    <>
      <div className="flex items-center justify-between border-b border-border/70 px-4 py-3.5 bg-muted/30">
        <span className="text-base font-semibold tracking-[-0.015em] text-foreground">
          Chat History
        </span>
        <div className="flex items-center gap-1">
          <button
            onClick={() => setShowSearch(!showSearch)}
            className="rounded-lg p-1.5 text-muted-foreground hover:bg-muted hover:text-foreground transition-colors"
            title="Search chats"
          >
            <Search className="h-4 w-4" />
          </button>
          <button
            onClick={handleNewChat}
            disabled={isCreatingChat || isThinking}
            className="rounded-lg p-1.5 text-muted-foreground hover:bg-muted hover:text-foreground disabled:opacity-40 transition-colors"
            title="New conversation"
          >
            {isCreatingChat ? (
              <Loader2 className="h-4 w-4 animate-spin" />
            ) : (
              <PanelLeft className="h-4 w-4" />
            )}
          </button>
        </div>
      </div>

      {showSearch && (
        <div className="px-3 pt-3">
          <input
            type="text"
            value={searchQuery}
            onChange={(e) => setSearchQuery(e.target.value)}
            placeholder="Search recents..."
            className="w-full rounded-xl border border-input bg-background px-3 py-2 text-sm text-foreground placeholder:text-muted-foreground focus:border-ring focus:outline-none transition-colors"
          />
        </div>
      )}

      <div className="flex-1 overflow-y-auto px-2.5 py-3 space-y-5">
        <button
          onClick={handleNewChat}
          disabled={isCreatingChat || isThinking}
          className="flex w-full items-center gap-2.5 rounded-lg px-2.5 py-2 text-sm font-normal text-foreground hover:bg-muted/70 disabled:opacity-50 transition-colors"
        >
          {isCreatingChat ? (
            <Loader2 className="h-4 w-4 text-primary animate-spin" />
          ) : (
            <SquarePen className="h-4 w-4 text-primary" />
          )}
          <span>New chat</span>
        </button>

        {isAuthChecked && !user && (
          <Link
            href="/login"
            className="flex items-center gap-2 rounded-lg border border-border/80 bg-muted/40 px-2.5 py-2 text-xs text-muted-foreground hover:bg-muted hover:text-foreground transition-colors"
          >
            <LogIn className="h-3.5 w-3.5 text-primary shrink-0" />
            <span>Sign in to save &amp; sync chats</span>
          </Link>
        )}

        <div className="space-y-1">
          <p className="px-2.5 text-xs font-medium text-muted-foreground">
            Projects
          </p>
          <div className="flex items-center gap-2.5 rounded-lg px-2.5 py-2 text-sm text-muted-foreground">
            <FolderKanban className="h-4 w-4 shrink-0" />
            <span>No projects</span>
          </div>
        </div>

        <div className="space-y-0.5">
          <div className="flex items-center justify-between px-2.5 pb-1.5">
            <p className="text-xs font-medium text-muted-foreground">Recents</p>
            {sessions.length > 0 && (
              confirmClearAll ? (
                <div className="flex items-center gap-1">
                  <button
                    onClick={handleDeleteAllChats}
                    disabled={isClearingAll}
                    className="text-[11px] font-medium text-destructive hover:underline"
                    title="Confirm delete all conversations"
                  >
                    {isClearingAll ? 'Clearing...' : 'Confirm'}
                  </button>
                  <button
                    onClick={() => setConfirmClearAll(false)}
                    className="text-[11px] text-muted-foreground hover:text-foreground"
                    title="Cancel"
                  >
                    Cancel
                  </button>
                </div>
              ) : (
                <button
                  onClick={() => setConfirmClearAll(true)}
                  className="text-[11px] text-muted-foreground hover:text-destructive transition-colors"
                  title="Delete all conversations"
                >
                  Clear all
                </button>
              )
            )}
          </div>

          {isInitializingChats ? (
            <div className="flex items-center gap-2 px-2.5 py-3 text-xs text-muted-foreground">
              <Loader2 className="h-3.5 w-3.5 animate-spin" />
              <span>Loading chats...</span>
            </div>
          ) : filteredSessions.length === 0 ? (
            <p className="px-2.5 py-2 text-xs text-muted-foreground">
              No matching conversations
            </p>
          ) : (
            filteredSessions.map((session) => {
              const isActive = session.id === activeSessionId;
              const isEditing = editingSessionId === session.id;
              const isDeleting = deletingSessionId === session.id;

              if (isEditing) {
                return (
                  <div
                    key={session.id}
                    className="flex items-center gap-1 rounded-lg bg-muted/80 px-2 py-1.5"
                  >
                    <input
                      type="text"
                      value={editingTitle}
                      onChange={(e) => setEditingTitle(e.target.value)}
                      onKeyDown={(e) => {
                        if (e.key === 'Enter') {
                          handleSaveRename(session.id);
                        } else if (e.key === 'Escape') {
                          setEditingSessionId(null);
                        }
                      }}
                      autoFocus
                      className="min-w-0 flex-1 rounded bg-background px-1.5 py-0.5 text-xs text-foreground border border-input focus:outline-none focus:border-ring"
                    />
                    <button
                      onClick={() => handleSaveRename(session.id)}
                      className="p-1 text-primary hover:text-foreground"
                      title="Save title"
                    >
                      <Check className="h-3.5 w-3.5" />
                    </button>
                    <button
                      onClick={() => setEditingSessionId(null)}
                      className="p-1 text-muted-foreground hover:text-foreground"
                      title="Cancel rename"
                    >
                      <X className="h-3.5 w-3.5" />
                    </button>
                  </div>
                );
              }

              return (
                <div
                  key={session.id}
                  onClick={() => loadSession(session.id)}
                  role="button"
                  tabIndex={0}
                  onKeyDown={(e) => {
                    if (e.key === 'Enter' || e.key === ' ') {
                      e.preventDefault();
                      loadSession(session.id);
                    }
                  }}
                  className={`group flex w-full cursor-pointer items-center justify-between gap-1.5 rounded-lg px-2.5 py-2 text-left text-sm leading-5 tracking-[-0.005em] transition-colors ${
                    isActive
                      ? 'bg-accent text-accent-foreground font-normal'
                      : 'text-foreground/85 hover:bg-muted/70 hover:text-foreground'
                  }`}
                >
                  <span className="truncate flex-1">{session.title}</span>
                  <div className="flex items-center gap-0.5 opacity-0 group-hover:opacity-100 focus-within:opacity-100 transition-opacity shrink-0">
                    <button
                      type="button"
                      onClick={(e) => handleStartRename(e, session)}
                      className="rounded p-1 text-muted-foreground hover:bg-background/60 hover:text-foreground"
                      title="Rename chat"
                    >
                      <Pencil className="h-3 w-3" />
                    </button>
                    <button
                      type="button"
                      onClick={(e) => handleDeleteChat(e, session)}
                      disabled={isDeleting}
                      className="rounded p-1 text-muted-foreground hover:bg-background/60 hover:text-destructive"
                      title="Delete chat"
                    >
                      {isDeleting ? (
                        <Loader2 className="h-3 w-3 animate-spin" />
                      ) : (
                        <Trash2 className="h-3 w-3" />
                      )}
                    </button>
                  </div>
                </div>
              );
            })
          )}
        </div>
      </div>

      {user && (
        <div className="border-t border-border/70 px-3 py-2.5 bg-muted/20 flex items-center justify-between gap-2 text-xs text-muted-foreground">
          <span className="truncate font-medium text-foreground/80">
            {user.name}
          </span>
          <span className="truncate text-[11px]">{user.email}</span>
        </div>
      )}
    </>
  );

  return (
    <div className="min-h-screen w-full bg-background text-foreground p-3 md:p-5 font-sans antialiased">
      {/* Mobile History Drawer */}
      {showMobileHistory && (
        <div className="fixed inset-0 z-50 flex lg:hidden">
          <div
            className="fixed inset-0 bg-black/50 backdrop-blur-xs"
            onClick={() => setShowMobileHistory(false)}
          />
          <aside className="relative z-10 flex w-72 max-w-[85vw] flex-col bg-card border-r border-border shadow-xl h-full overflow-hidden">
            {renderSidebarContent()}
          </aside>
        </div>
      )}

      {/* 3-Column Bento Grid */}
      <div className="mx-auto grid h-[calc(100vh-1.5rem)] md:h-[calc(100vh-2.5rem)] max-w-[1600px] grid-cols-1 gap-4 lg:grid-cols-12">
        {/* LEFT SECTION: Compact Chat History */}
        <aside className="hidden lg:flex lg:col-span-2 flex-col min-h-0 rounded-2xl border border-border/80 bg-card/95 backdrop-blur-md overflow-hidden shadow-sm transition-all">
          {renderSidebarContent()}
        </aside>

        {/* MIDDLE SECTION: Interactive AI Avatar Stage */}
        <main className="lg:col-span-6 flex flex-col min-h-0">
          <section className="relative flex-1 flex flex-col items-center justify-center rounded-2xl border border-border/80 bg-card/95 backdrop-blur-md p-8 md:p-12 overflow-hidden shadow-sm">
            {/* Subtle Ambient Glow */}
            <div className="pointer-events-none absolute inset-0 bg-[radial-gradient(circle_at_center,oklch(0.7686_0.1647_70.0804_/_0.07),transparent_65%)]" />
            {/* Top Status Bar */}
            <div className="absolute top-4 left-4 right-4 flex items-center justify-between gap-2">
              <div className="flex items-center gap-2">
                <button
                  type="button"
                  onClick={() => setShowMobileHistory(true)}
                  className="lg:hidden rounded-xl border border-border bg-muted/50 p-1.5 text-muted-foreground hover:bg-muted hover:text-foreground transition-colors"
                  title="Open chat history"
                >
                  <MessageSquare className="h-4 w-4" />
                </button>
                <span className="inline-flex items-center gap-2 rounded-full border border-border bg-muted/60 px-3 py-1 text-xs font-medium text-foreground shadow-2xs">
                  <Radio
                    className={`h-3 w-3 ${
                      isSpeaking || isThinking
                        ? 'text-primary animate-pulse'
                        : 'text-muted-foreground'
                    }`}
                  />
                  {statusLabel}
                </span>
              </div>
              <div className="flex items-center gap-2">
                <button
                  onClick={toggleAnamAvatar}
                  disabled={isConnectingAnam}
                  className={`inline-flex items-center gap-1.5 rounded-xl border px-3 py-1.5 text-xs font-medium transition-colors ${
                    anamConnected
                      ? 'border-primary/40 bg-primary/15 text-primary hover:bg-primary/25'
                      : 'border-border bg-muted/50 text-foreground hover:bg-muted'
                  }`}
                  title={
                    anamConnected
                      ? 'Disconnect Anam Avatar'
                      : 'Connect Anam Video Avatar'
                  }
                >
                  {isConnectingAnam ? (
                    <Loader2 className="h-3.5 w-3.5 animate-spin" />
                  ) : anamConnected ? (
                    <Video className="h-3.5 w-3.5" />
                  ) : (
                    <VideoOff className="h-3.5 w-3.5" />
                  )}
                  {isConnectingAnam
                    ? 'Connecting...'
                    : anamConnected
                    ? 'Avatar Live'
                    : 'Start Avatar'}
                </button>
                <button
                  onClick={() => {
                    setIsMuted(!isMuted);
                    if (!isMuted && audioRef.current) {
                      audioRef.current.pause();
                      setIsSpeaking(false);
                    }
                  }}
                  className="rounded-xl border border-border bg-muted/50 p-2 text-muted-foreground hover:bg-muted hover:text-foreground transition-colors"
                  title={isMuted ? 'Unmute avatar' : 'Mute avatar'}
                >
                  {isMuted ? (
                    <VolumeX className="h-4 w-4" />
                  ) : (
                    <Volume2 className="h-4 w-4" />
                  )}
                </button>
              </div>
            </div>

            {anamError && (
              <div className="mt-12 rounded-xl border border-destructive/40 bg-destructive/10 px-3.5 py-2.5 text-sm text-destructive max-w-sm text-center">
                {anamError}
              </div>
            )}

            {/* Central Avatar Stage: Anam WebRTC Video OR Fallback Orb */}
            {anamConnected ? (
              <div className="relative my-8 w-full max-w-xl aspect-[4/3] overflow-hidden rounded-3xl border border-primary/30 bg-black shadow-xl ring-1 ring-primary/10">
                <video
                  id="anam-avatar-video"
                  autoPlay
                  playsInline
                  muted={isMuted}
                  className="h-full w-full object-cover"
                />
              </div>
            ) : (
              <div className="relative flex items-center justify-center my-10">
                <div
                  className={`absolute h-64 w-64 rounded-full border border-primary/15 transition-transform duration-700 ${
                    isSpeaking ? 'scale-110 rotate-45' : 'scale-100'
                  }`}
                />
                <div
                  className={`absolute h-56 w-56 rounded-full bg-primary/15 blur-2xl transition-all duration-500 ${
                    isSpeaking || isThinking
                      ? 'scale-125 bg-primary/25'
                      : 'scale-100'
                  }`}
                />
                <div
                  className={`relative flex h-48 w-48 items-center justify-center rounded-full border-2 transition-all duration-300 ${
                    isSpeaking
                      ? 'border-primary shadow-xl scale-105'
                      : isThinking
                      ? 'border-primary/60 animate-pulse'
                      : 'border-border shadow-md'
                  } bg-gradient-to-b from-muted/80 to-card`}
                >
                  <div className="flex flex-col items-center gap-3.5">
                    <div className="flex items-center gap-5">
                      <span
                        className={`h-3.5 w-3.5 rounded-full bg-primary transition-transform duration-200 ${
                          isSpeaking ? 'scale-y-125' : ''
                        }`}
                      />
                      <span
                        className={`h-3.5 w-3.5 rounded-full bg-primary transition-transform duration-200 ${
                          isSpeaking ? 'scale-y-125' : ''
                        }`}
                      />
                    </div>
                    {/* Voice Waveform Bars */}
                    <div className="flex items-end gap-1.5 h-6">
                      {[0.4, 0.9, 0.6, 1, 0.5].map((h, i) => (
                        <span
                          key={i}
                          className={`w-1.5 rounded-full bg-primary transition-all duration-200 ${
                            isSpeaking ? 'animate-pulse' : 'opacity-35'
                          }`}
                          style={{
                            height: isSpeaking ? `${h * 22}px` : '4px',
                          }}
                        />
                      ))}
                    </div>
                  </div>
                </div>
              </div>
            )}
          </section>
        </main>

        {/* RIGHT SECTION: Avatar Transcript + Antigravity-style User Input */}
        <aside className="lg:col-span-4 flex flex-col min-h-0 rounded-2xl border border-border/80 bg-card/95 backdrop-blur-md overflow-hidden shadow-sm">
          {/* Transcript Header */}
          <div className="flex items-center justify-between border-b border-border/70 px-4 py-3.5 bg-muted/30">
            <div className="flex items-center gap-2 min-w-0">
              <Terminal className="h-4 w-4 text-primary shrink-0" />
              <span className="text-sm font-semibold tracking-[-0.01em] text-foreground truncate">
                {activeSession.title || 'Avatar Transcript'}
              </span>
            </div>
            <div className="flex items-center gap-2 shrink-0">
              {activeSession.isPersisted && (
                <button
                  type="button"
                  onClick={handleReloadSession}
                  disabled={isSyncingSession || isThinking}
                  className="rounded-md p-1 text-muted-foreground hover:bg-muted hover:text-foreground disabled:opacity-40 transition-colors"
                  title="Sync & reload conversation from MongoDB/Redis"
                >
                  <RefreshCw
                    className={`h-3.5 w-3.5 ${
                      isSyncingSession ? 'animate-spin' : ''
                    }`}
                  />
                </button>
              )}
              <span className="text-xs text-muted-foreground tabular-nums">
                {isLoadingSession ? (
                  <Loader2 className="h-3.5 w-3.5 animate-spin" />
                ) : (
                  `${activeSession.messages.length} entries`
                )}
              </span>
            </div>
          </div>

          {/* Transcript Messages */}
          <div className="flex-1 overflow-y-auto p-4 space-y-3.5">
            {chatError && (
              <div className="flex items-center justify-between gap-2 rounded-xl border border-destructive/40 bg-destructive/10 px-3.5 py-2.5 text-xs text-destructive">
                <span>{chatError}</span>
                <button
                  type="button"
                  onClick={() => setChatError(null)}
                  className="shrink-0 hover:opacity-80"
                  title="Dismiss error"
                >
                  <X className="h-3.5 w-3.5" />
                </button>
              </div>
            )}

            {activeSession.messages.length === 0 ? (
              <div className="h-full flex flex-col items-center justify-center text-center px-4 space-y-2.5">
                <Sparkles className="h-5 w-5 text-primary/60" />
                <p className="text-sm text-muted-foreground leading-relaxed">
                  No transcript yet. Send a message or use your voice below.
                </p>
              </div>
            ) : (
              activeSession.messages.map((msg) => (
                <div
                  key={msg.id}
                  className={`group flex flex-col gap-1.5 rounded-xl border p-3.5 transition-all ${
                    msg.role === 'avatar'
                      ? 'border-border/80 bg-muted/40 text-foreground'
                      : 'border-primary/20 bg-accent/60 text-accent-foreground ml-6'
                  }`}
                >
                  <div className="flex items-center justify-between text-xs text-muted-foreground">
                    <span className="font-medium text-foreground/80">
                      {msg.role === 'avatar' ? 'Mitra' : 'You'}
                    </span>
                    <div className="flex items-center gap-2">
                      {msg.role === 'avatar' && msg.text && !msg.isStreaming && (
                        <button
                          onClick={() => playTTS(msg.text)}
                          className="opacity-0 group-hover:opacity-100 transition-opacity text-primary hover:text-foreground"
                          title="Replay voice"
                        >
                          <Play className="h-3.5 w-3.5" />
                        </button>
                      )}
                      <span className="text-[11px] tabular-nums">
                        {msg.timestamp}
                      </span>
                    </div>
                  </div>
                  <ChatProse text={msg.text} isStreaming={msg.isStreaming} />
                  {msg.sources && msg.sources.length > 0 && (
                    <div className="mt-1 flex flex-wrap gap-1">
                      {msg.sources.map((src, idx) => (
                        <span
                          key={`${msg.id}-src-${idx}`}
                          className="rounded-md border border-border/70 bg-background/70 px-1.5 py-0.5 text-[10px] text-muted-foreground"
                        >
                          {src}
                        </span>
                      ))}
                    </div>
                  )}
                </div>
              ))
            )}
            {sttError && (
              <div className="rounded-xl border border-destructive/40 bg-destructive/10 px-3.5 py-2.5 text-sm text-destructive">
                {sttError}
              </div>
            )}
            <div ref={transcriptEndRef} />
          </div>

          {/* BOTTOM: Antigravity-style User Input */}
          <div className="p-3 border-t border-border/70 bg-muted/20">
            <div className="rounded-2xl border border-border bg-background p-3.5 shadow-xs focus-within:border-ring transition-colors">
              <div className="flex items-center justify-between gap-2 pb-2 text-xs text-muted-foreground">
                <div className="flex items-center gap-2">
                  <span className="inline-flex items-center gap-1 rounded-md bg-muted px-2 py-0.5 border border-border font-medium">
                    Minor <ChevronDown className="h-3 w-3" />
                  </span>
                  <span className="inline-flex items-center gap-1 rounded-md bg-muted px-2 py-0.5 border border-border font-medium">
                    Local Checkout <ChevronDown className="h-3 w-3" />
                  </span>
                </div>
                {activeSession.id && activeSession.id !== 'pending' && (
                  <span
                    className="truncate max-w-[110px] font-mono text-[10px] text-muted-foreground/80"
                    title={`Session ID: ${activeSession.id}`}
                  >
                    #{activeSession.id.slice(0, 8)}
                  </span>
                )}
              </div>

              <textarea
                rows={2}
                value={inputValue}
                onChange={(e) => setInputValue(e.target.value)}
                onKeyDown={(e) => {
                  if (e.key === 'Enter' && !e.shiftKey) {
                    e.preventDefault();
                    handleSend();
                  }
                }}
                placeholder="Ask anything or talk to the avatar..."
                className="w-full resize-none bg-transparent text-[15px] leading-6 text-foreground placeholder:text-muted-foreground focus:outline-none"
              />

              <div className="relative flex items-center justify-between pt-2">
                <div className="flex items-center gap-1">
                  <button
                    type="button"
                    className="rounded-lg p-1.5 text-muted-foreground hover:bg-muted hover:text-foreground transition-colors"
                    title="Attach file"
                  >
                    <Plus className="h-4 w-4" />
                  </button>
                  <button
                    type="button"
                    className="rounded-lg p-1.5 text-muted-foreground hover:bg-muted hover:text-foreground transition-colors"
                    title="Attach context"
                  >
                    <Paperclip className="h-3.5 w-3.5" />
                  </button>

                  <div className="relative">
                    <button
                      type="button"
                      onClick={() => setShowModelMenu(!showModelMenu)}
                      className="flex items-center gap-1.5 rounded-lg px-2.5 py-1 text-sm font-normal text-foreground hover:bg-muted transition-colors"
                    >
                      <Sparkles className="h-3.5 w-3.5 text-primary" />
                      <span className="truncate max-w-[150px]">
                        {selectedModel}
                      </span>
                      <ChevronDown className="h-3.5 w-3.5 text-muted-foreground" />
                    </button>

                    {showModelMenu && (
                      <div className="absolute bottom-9 left-0 z-20 w-52 rounded-xl border border-border bg-popover p-1 shadow-lg">
                        {MODELS.map((model) => (
                          <button
                            key={model}
                            onClick={() => {
                              setSelectedModel(model);
                              setShowModelMenu(false);
                            }}
                            className={`w-full rounded-lg px-2.5 py-1.5 text-left text-sm transition-colors ${
                              model === selectedModel
                                ? 'bg-accent text-accent-foreground font-medium'
                                : 'text-popover-foreground hover:bg-muted'
                            }`}
                          >
                            {model}
                          </button>
                        ))}
                      </div>
                    )}
                  </div>
                </div>

                <div className="flex items-center gap-1.5">
                  <button
                    type="button"
                    onClick={toggleListening}
                    className={`rounded-lg p-1.5 transition-colors ${
                      isListening
                        ? 'bg-primary/20 text-primary animate-pulse'
                        : 'text-muted-foreground hover:bg-muted hover:text-foreground'
                    }`}
                    title={isListening ? 'Stop recording' : 'Voice input'}
                  >
                    {isListening ? (
                      <MicOff className="h-4 w-4" />
                    ) : (
                      <Mic className="h-4 w-4" />
                    )}
                  </button>
                  <button
                    type="button"
                    onClick={() => handleSend()}
                    disabled={isThinking || isCreatingChat || !inputValue.trim()}
                    className="flex h-7 w-7 items-center justify-center rounded-full bg-primary text-primary-foreground hover:opacity-90 disabled:opacity-40 transition-all shadow-sm"
                    title="Send message"
                  >
                    {isThinking ? (
                      <Loader2 className="h-3.5 w-3.5 animate-spin" />
                    ) : (
                      <ArrowUp className="h-4 w-4" />
                    )}
                  </button>
                </div>
              </div>
            </div>
          </div>
        </aside>
      </div>
    </div>
  );
}
