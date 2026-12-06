'use client';

import React, {
  useState,
  useRef,
  useEffect,
  useCallback,
  useSyncExternalStore,
} from 'react';
import Image from 'next/image';
import { useRouter } from 'next/navigation';
import { createClient, type AnamClient } from '@anam-ai/js-sdk';
import { AvatarStage } from '@/components/chat/avatar-stage';
import { ChatPanel } from '@/components/chat/chat-panel';
import { ChatSidebar, type ChatSession } from '@/components/chat/chat-sidebar';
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

function subscribeTheme(callback: () => void) {
  if (typeof window === 'undefined') return () => {};
  const observer = new MutationObserver(callback);
  observer.observe(document.documentElement, {
    attributes: true,
    attributeFilter: ['class'],
  });
  return () => observer.disconnect();
}

function getThemeSnapshot() {
  return document.documentElement.classList.contains('dark');
}

export function BentoChatUI() {
  const router = useRouter();
  const [user, setUser] = useState<AuthUser | null>(null);
  const [isAuthChecked, setIsAuthChecked] = useState(false);

  const [sessions, setSessions] = useState<ChatSession[]>([]);
  const [activeSessionId, setActiveSessionId] = useState<string>('');
  const [inputValue, setInputValue] = useState('');
  const [searchQuery, setSearchQuery] = useState('');
  const [showSearch, setShowSearch] = useState(false);
  const [sidebarCollapsed, setSidebarCollapsed] = useState(false);
  const [showMobileHistory, setShowMobileHistory] = useState(false);
  const isDark = useSyncExternalStore(
    subscribeTheme,
    getThemeSnapshot,
    () => false
  );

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
    if (localStorage.getItem('theme') === 'dark') {
      document.documentElement.classList.add('dark');
    }
  }, []);

  const toggleTheme = useCallback(() => {
    const next = !document.documentElement.classList.contains('dark');
    document.documentElement.classList.toggle('dark', next);
    localStorage.setItem('theme', next ? 'dark' : 'light');
  }, []);

  useEffect(() => {
    transcriptEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [activeSession.messages]);

  // Load authenticated user and existing chat conversations from backend
  useEffect(() => {
    let active = true;

    async function initChatWorkspace() {
      setIsInitializingChats(true);
      setChatError(null);
      let authenticatedUser: AuthUser | null = null;

      try {
        authenticatedUser = await getCurrentUser();
        if (!active) return;

        if (!authenticatedUser) {
          router.replace('/login?next=/chat');
          return;
        }

        setUser(authenticatedUser);
        setIsAuthChecked(true);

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
        if (!authenticatedUser) {
          router.replace('/login?next=/chat');
          return;
        }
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
  }, [router]);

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
    if (isAuthChecked && user && !anamAutoStartedRef.current) {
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
  }, [isAuthChecked, user, toggleAnamAvatar]);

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

  // Refresh sidebar summaries from GET /api/chat
  const refreshChatList = useCallback(async () => {
    if (!user) return;
    try {
      const summaries = await listChats();
      setSessions((prev) => {
        const prevMap = new Map(prev.map((s) => [s.id, s]));
        return summaries.map((summary) => {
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
      });
    } catch {
      // Keep local list if refresh fails transiently
    }
  }, [user]);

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

  const statusLabel = isTranscribing
    ? 'Transcribing'
    : isThinking
    ? 'Thinking'
    : isSpeaking
    ? 'Speaking'
    : isListening
    ? 'Listening'
    : 'Ready';

  const sidebarProps = {
    user,
    isAuthChecked,
    sessions,
    activeSessionId,
    searchQuery,
    onSearchQueryChange: setSearchQuery,
    showSearch,
    onToggleSearch: () => setShowSearch((prev) => !prev),
    isInitializingChats,
    isCreatingChat,
    isThinking,
    deletingSessionId,
    confirmClearAll,
    onConfirmClearAllChange: setConfirmClearAll,
    isClearingAll,
    editingSessionId,
    editingTitle,
    onEditingTitleChange: setEditingTitle,
    onCancelRename: () => setEditingSessionId(null),
    onSaveRename: handleSaveRename,
    onStartRename: handleStartRename,
    onDeleteChat: handleDeleteChat,
    onDeleteAllChats: handleDeleteAllChats,
    onSelectSession: loadSession,
    onNewChat: handleNewChat,
  };

  if (!isAuthChecked || !user) {
    return (
      <div className="flex h-dvh w-full flex-col items-center justify-center gap-4 bg-background text-foreground">
        <div className="flex h-14 w-14 items-center justify-center rounded-full bg-white p-1 shadow-md ring-1 ring-border">
          <Image
            src="/images/iiitbh-logo.png"
            alt="IIIT Bhagalpur"
            width={48}
            height={48}
            className="h-12 w-12 rounded-full object-contain"
            priority
          />
        </div>
        <p className="text-sm text-muted-foreground">
          Checking session and opening IIIT Bhagalpur Assistant...
        </p>
      </div>
    );
  }

  return (
    <div className="flex h-dvh w-full overflow-hidden bg-background text-foreground font-sans antialiased">
      {/* Mobile History Drawer */}
      {showMobileHistory && (
        <div className="fixed inset-0 z-50 flex lg:hidden">
          <div
            className="fixed inset-0 bg-black/50 backdrop-blur-xs"
            onClick={() => setShowMobileHistory(false)}
          />
          <aside className="relative z-10 flex h-full w-72 max-w-[85vw] flex-col border-r border-border shadow-2xl overflow-hidden">
            <ChatSidebar
              {...sidebarProps}
              onCollapseSidebar={() => setShowMobileHistory(false)}
            />
          </aside>
        </div>
      )}

      {/* LEFT: Collapsible ChatGPT-style History Sidebar */}
      <aside
        className={`hidden lg:flex shrink-0 flex-col border-r border-border/60 transition-[width] duration-200 overflow-hidden ${
          sidebarCollapsed ? 'w-0 border-r-0' : 'w-[260px]'
        }`}
      >
        <div className="h-full w-[260px]">
          <ChatSidebar
            {...sidebarProps}
            onCollapseSidebar={() => setSidebarCollapsed(true)}
          />
        </div>
      </aside>

      {/* CENTER + RIGHT WORKSPACE */}
      <div className="flex min-w-0 flex-1 flex-col lg:flex-row">
        {/* MIDDLE: Interactive AI Avatar Stage */}
        <main className="min-h-[280px] h-[40dvh] lg:h-full lg:min-w-0 lg:flex-1">
          <AvatarStage
            statusLabel={statusLabel}
            isListening={isListening}
            isThinking={isThinking}
            isSpeaking={isSpeaking}
            isTranscribing={isTranscribing}
            isMuted={isMuted}
            onToggleMute={() => {
              setIsMuted((prev) => {
                const next = !prev;
                if (next && audioRef.current) {
                  audioRef.current.pause();
                  setIsSpeaking(false);
                }
                return next;
              });
            }}
            anamConnected={anamConnected}
            isConnectingAnam={isConnectingAnam}
            anamError={anamError}
            onToggleAnamAvatar={toggleAnamAvatar}
            sidebarCollapsed={sidebarCollapsed}
            onExpandSidebar={() => setSidebarCollapsed(false)}
            onOpenMobileHistory={() => setShowMobileHistory(true)}
            isDark={isDark}
            onToggleTheme={toggleTheme}
          />
        </main>

        {/* RIGHT: Clean Chat Transcript & Simple Composer */}
        <div className="min-h-0 flex-1 lg:flex-none lg:w-[420px] xl:w-[460px]">
          <ChatPanel
            activeSession={activeSession}
            isLoadingSession={isLoadingSession}
            isSyncingSession={isSyncingSession}
            isThinking={isThinking}
            isCreatingChat={isCreatingChat}
            isListening={isListening}
            isTranscribing={isTranscribing}
            inputValue={inputValue}
            onInputChange={setInputValue}
            onSend={handleSend}
            onToggleListening={toggleListening}
            onReloadSession={handleReloadSession}
            onReplayTTS={playTTS}
            chatError={chatError}
            onDismissChatError={() => setChatError(null)}
            sttError={sttError}
            onDismissSttError={() => setSttError(null)}
            transcriptEndRef={transcriptEndRef}
          />
        </div>
      </div>
    </div>
  );
}
