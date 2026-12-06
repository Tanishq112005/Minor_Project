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
import {
  AnamEvent,
  createClient,
  type AnamClient,
} from '@anam-ai/js-sdk';

type TalkStream = ReturnType<AnamClient['createTalkMessageStream']>;
import { AvatarStage } from '@/components/chat/avatar-stage';
import { ChatPanel } from '@/components/chat/chat-panel';
import { ChatSidebar, type ChatSession } from '@/components/chat/chat-sidebar';
import {
  DEFAULT_AVATAR_PRESETS,
  fetchAvatarPresets,
  sanitizeChunkForSpeech,
  sanitizeTextForSpeech,
  type AvatarPreset,
} from '@/lib/avatar-presets';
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
  const [chatMode, setChatMode] = useState<'voice' | 'text'>('voice');
  const [isMuted, setIsMuted] = useState(false);
  const [isListening, setIsListening] = useState(false);
  const [isTranscribing, setIsTranscribing] = useState(false);
  const [sttError, setSttError] = useState<string | null>(null);
  const [anamConnected, setAnamConnected] = useState(false);
  const [isConnectingAnam, setIsConnectingAnam] = useState(false);
  const [isVideoReady, setIsVideoReady] = useState(false);
  const [isAvatarPaused, setIsAvatarPaused] = useState(false);
  const [audioLevel, setAudioLevel] = useState(0);
  const [anamError, setAnamError] = useState<string | null>(null);
  const [avatarPresets, setAvatarPresets] = useState<AvatarPreset[]>(
    DEFAULT_AVATAR_PRESETS
  );
  const [selectedPresetId, setSelectedPresetId] = useState<string>(
    DEFAULT_AVATAR_PRESETS[0].id
  );

  const transcriptEndRef = useRef<HTMLDivElement>(null);
  const audioRef = useRef<HTMLAudioElement | null>(null);
  const mediaRecorderRef = useRef<MediaRecorder | null>(null);
  const audioChunksRef = useRef<Blob[]>([]);
  const anamClientRef = useRef<AnamClient | null>(null);
  const anamAutoStartedRef = useRef(false);
  const activeTalkStreamRef = useRef<TalkStream | null>(null);
  const streamAbortControllerRef = useRef<AbortController | null>(null);
  const cueChannelOpenRef = useRef(false);
  const isPausedRef = useRef(false);
  const isMutedRef = useRef(false);
  const chatModeRef = useRef<'voice' | 'text'>('voice');
  const talkStreamEndedRef = useRef(true);
  const lastAudioActiveAtRef = useRef(0);
  const audioContextRef = useRef<AudioContext | null>(null);
  const audioMonitorFrameRef = useRef<number | null>(null);
  const speakingTimerRef = useRef<ReturnType<typeof setTimeout> | null>(null);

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

  useEffect(() => {
    isPausedRef.current = isAvatarPaused;
  }, [isAvatarPaused]);

  useEffect(() => {
    isMutedRef.current = isMuted;
  }, [isMuted]);

  useEffect(() => {
    chatModeRef.current = chatMode;
  }, [chatMode]);

  const handleChangeChatMode = useCallback(
    (mode: 'voice' | 'text') => {
      chatModeRef.current = mode;
      setChatMode(mode);
      if (mode === 'text') {
        if (audioRef.current) {
          audioRef.current.pause();
        }
        if (activeTalkStreamRef.current?.isActive()) {
          activeTalkStreamRef.current.endMessage().catch(() => {});
          activeTalkStreamRef.current = null;
        }
        if (anamClientRef.current?.isStreaming()) {
          try {
            anamClientRef.current.interruptPersona();
          } catch {
            // ignore
          }
        }
        setIsSpeaking(false);
        setAudioLevel(0);
      }
    },
    []
  );

  const selectedPreset =
    avatarPresets.find((p) => p.id === selectedPresetId) ?? avatarPresets[0];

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

  const cleanupAudioMonitor = useCallback(() => {
    if (audioMonitorFrameRef.current !== null) {
      cancelAnimationFrame(audioMonitorFrameRef.current);
      audioMonitorFrameRef.current = null;
    }
    if (speakingTimerRef.current) {
      clearTimeout(speakingTimerRef.current);
      speakingTimerRef.current = null;
    }
    if (audioContextRef.current) {
      audioContextRef.current.close().catch(() => {});
      audioContextRef.current = null;
    }
    setAudioLevel(0);
  }, []);

  const syncMediaElementState = useCallback(
    (paused: boolean, muted: boolean) => {
      const videoEl = document.getElementById(
        'anam-avatar-video'
      ) as HTMLVideoElement | null;
      if (!videoEl) return;

      const stream = videoEl.srcObject as MediaStream | null;
      if (stream) {
        stream.getAudioTracks().forEach((track) => {
          track.enabled = !paused && !muted;
        });
      }

      if (paused) {
        videoEl.pause();
      } else {
        videoEl.play().catch(() => {});
      }
    },
    []
  );

  const attachAudioMonitor = useCallback(
    (stream: MediaStream) => {
      cleanupAudioMonitor();
      if (typeof window === 'undefined') return;
      const AudioCtx =
        window.AudioContext ||
        (window as unknown as { webkitAudioContext?: typeof AudioContext })
          .webkitAudioContext;
      if (!AudioCtx) return;

      try {
        const ctx = new AudioCtx();
        const source = ctx.createMediaStreamSource(stream);
        const analyser = ctx.createAnalyser();
        analyser.fftSize = 256;
        analyser.smoothingTimeConstant = 0.72;
        source.connect(analyser);
        audioContextRef.current = ctx;

        const data = new Uint8Array(analyser.fftSize);
        let lastTick = 0;

        const sample = (now: number) => {
          if (!audioContextRef.current) return;
          if (now - lastTick >= 45) {
            lastTick = now;
            analyser.getByteTimeDomainData(data);
            let sum = 0;
            for (let i = 0; i < data.length; i += 1) {
              const normalized = (data[i] - 128) / 128;
              sum += normalized * normalized;
            }
            const rms = Math.sqrt(sum / data.length);
            const scaled = Math.min(1, Math.max(0, (rms - 0.008) * 8));

            if (isPausedRef.current || isMutedRef.current) {
              setAudioLevel(0);
            } else {
              setAudioLevel(scaled);
              if (rms > 0.016) {
                lastAudioActiveAtRef.current = performance.now();
                setIsSpeaking(true);
              } else if (
                talkStreamEndedRef.current &&
                lastAudioActiveAtRef.current > 0 &&
                performance.now() - lastAudioActiveAtRef.current > 650
              ) {
                lastAudioActiveAtRef.current = 0;
                setIsSpeaking(false);
              }
            }
          }
          audioMonitorFrameRef.current = requestAnimationFrame(sample);
        };

        audioMonitorFrameRef.current = requestAnimationFrame(sample);
      } catch {
        // Ignore Web Audio analyser errors on restricted devices
      }
    },
    [cleanupAudioMonitor]
  );

  const interruptAnamSpeech = useCallback(() => {
    talkStreamEndedRef.current = true;
    lastAudioActiveAtRef.current = 0;
    if (activeTalkStreamRef.current) {
      if (activeTalkStreamRef.current.isActive()) {
        activeTalkStreamRef.current.endMessage().catch(() => {});
      }
      activeTalkStreamRef.current = null;
    }
    if (anamClientRef.current?.isStreaming()) {
      try {
        anamClientRef.current.interruptPersona();
      } catch {
        // ignore interrupt errors
      }
    }
  }, []);

  const stopAvatarSpeech = useCallback(() => {
    if (streamAbortControllerRef.current) {
      streamAbortControllerRef.current.abort();
      streamAbortControllerRef.current = null;
    }
    interruptAnamSpeech();
    if (audioRef.current) {
      audioRef.current.pause();
      try {
        audioRef.current.currentTime = 0;
      } catch {
        // ignore seek reset errors
      }
    }
    setIsThinking(false);
    setIsSpeaking(false);
    setAudioLevel(0);
  }, [interruptAnamSpeech]);

  const disconnectAnamAvatar = useCallback(async () => {
    interruptAnamSpeech();
    cleanupAudioMonitor();
    cueChannelOpenRef.current = false;
    if (anamClientRef.current) {
      try {
        await anamClientRef.current.stopStreaming();
      } catch {
        // ignore stop errors
      }
      anamClientRef.current = null;
    }
    setAnamConnected(false);
    setIsVideoReady(false);
    setIsAvatarPaused(false);
    isPausedRef.current = false;
    setIsSpeaking(false);
  }, [cleanupAudioMonitor, interruptAnamSpeech]);

  const connectAnamAvatar = useCallback(
    async (presetOverrideId?: string) => {
      const targetPresetId = presetOverrideId ?? selectedPresetId;
      setAnamError(null);
      setIsVideoReady(false);
      setIsAvatarPaused(false);
      isPausedRef.current = false;
      setIsConnectingAnam(true);

      try {
        const res = await fetch('/api/ai/anam-session', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ preset_id: targetPresetId }),
        });
        if (!res.ok) {
          const errText = await res.text();
          throw new Error(`Anam session failed (${res.status}): ${errText}`);
        }
        const { sessionToken } = await res.json();
        const client = createClient(sessionToken, {
          disableInputAudio: true,
        });

        client.addListener(AnamEvent.VIDEO_PLAY_STARTED, () => {
          setIsVideoReady(true);
          syncMediaElementState(isPausedRef.current, isMutedRef.current);
        });

        client.addListener(AnamEvent.DATA_CHANNEL_OPEN, () => {
          cueChannelOpenRef.current = true;
          try {
            client.sendDirectorNoteCue('warm');
          } catch {
            // Ignore cue errors on older engines
          }
        });

        client.addListener(AnamEvent.AUDIO_STREAM_STARTED, (audioStream) => {
          attachAudioMonitor(audioStream);
          syncMediaElementState(isPausedRef.current, isMutedRef.current);
        });

        client.addListener(AnamEvent.TALK_STREAM_INTERRUPTED, () => {
          talkStreamEndedRef.current = true;
          lastAudioActiveAtRef.current = 0;
          setIsSpeaking(false);
          setAudioLevel(0);
        });

        client.addListener(AnamEvent.CONNECTION_CLOSED, () => {
          cueChannelOpenRef.current = false;
          talkStreamEndedRef.current = true;
          lastAudioActiveAtRef.current = 0;
          cleanupAudioMonitor();
          if (anamClientRef.current === client) {
            anamClientRef.current = null;
            setAnamConnected(false);
            setIsVideoReady(false);
            setIsSpeaking(false);
            setIsAvatarPaused(false);
            isPausedRef.current = false;
          }
        });

        anamClientRef.current = client;
        setAnamConnected(true);
        await new Promise((r) => setTimeout(r, 60));
        await client.streamToVideoElement('anam-avatar-video');
      } catch (err) {
        setAnamError(
          err instanceof Error ? err.message : 'Failed to connect Anam avatar'
        );
        anamClientRef.current = null;
        setAnamConnected(false);
        setIsVideoReady(false);
      } finally {
        setIsConnectingAnam(false);
      }
    },
    [
      attachAudioMonitor,
      cleanupAudioMonitor,
      selectedPresetId,
      syncMediaElementState,
    ]
  );

  const toggleAnamAvatar = useCallback(async () => {
    setAnamError(null);
    if (anamConnected && anamClientRef.current) {
      await disconnectAnamAvatar();
      return;
    }
    await connectAnamAvatar();
  }, [anamConnected, connectAnamAvatar, disconnectAnamAvatar]);

  const togglePauseAvatar = useCallback(() => {
    if (audioContextRef.current?.state === 'suspended') {
      audioContextRef.current.resume().catch(() => {});
    }

    const nextPaused = !isPausedRef.current;
    isPausedRef.current = nextPaused;
    setIsAvatarPaused(nextPaused);

    if (nextPaused) {
      // Immediately halt any active avatar speech and freeze the frame right there
      interruptAnamSpeech();
      if (audioRef.current && !audioRef.current.paused) {
        audioRef.current.pause();
      }
      syncMediaElementState(true, isMutedRef.current);
      setIsSpeaking(false);
      setAudioLevel(0);
    } else {
      syncMediaElementState(false, isMutedRef.current);
      if (
        !anamConnected &&
        audioRef.current &&
        audioRef.current.paused &&
        audioRef.current.currentTime > 0 &&
        !audioRef.current.ended &&
        !isMutedRef.current
      ) {
        audioRef.current
          .play()
          .then(() => setIsSpeaking(true))
          .catch(() => {});
      }
    }
  }, [anamConnected, interruptAnamSpeech, syncMediaElementState]);

  const handleSelectPreset = useCallback(
    async (presetId: string) => {
      if (presetId === selectedPresetId) return;
      setSelectedPresetId(presetId);
      if (typeof window !== 'undefined') {
        localStorage.setItem('mitra_avatar_preset', presetId);
      }
      if (anamConnected || isConnectingAnam) {
        await disconnectAnamAvatar();
        await connectAnamAvatar(presetId);
      }
    },
    [
      anamConnected,
      connectAnamAvatar,
      disconnectAnamAvatar,
      isConnectingAnam,
      selectedPresetId,
    ]
  );

  useEffect(() => {
    if (isAuthChecked && user) {
      fetchAvatarPresets().then((presets) => {
        setAvatarPresets(presets);
        const savedPreset = localStorage.getItem('mitra_avatar_preset');
        if (savedPreset && presets.some((p) => p.id === savedPreset)) {
          setSelectedPresetId(savedPreset);
        }
      });
    }
  }, [isAuthChecked, user]);

  useEffect(() => {
    if (isAuthChecked && user && !anamAutoStartedRef.current) {
      anamAutoStartedRef.current = true;
      connectAnamAvatar(
        (typeof window !== 'undefined'
          ? localStorage.getItem('mitra_avatar_preset')
          : null) ?? undefined
      );
    }
  }, [isAuthChecked, user, connectAnamAvatar]);

  useEffect(() => {
    const handleBeforeUnload = () => {
      if (anamClientRef.current?.isStreaming()) {
        anamClientRef.current.stopStreaming().catch(() => {});
      }
    };
    window.addEventListener('beforeunload', handleBeforeUnload);

    return () => {
      window.removeEventListener('beforeunload', handleBeforeUnload);
      cleanupAudioMonitor();
      if (anamClientRef.current?.isStreaming()) {
        anamClientRef.current.stopStreaming().catch(() => {});
      }
    };
  }, [cleanupAudioMonitor]);

  // Play TTS via Anam Avatar when connected (synchronized lip-sync), else /api/ai/tts
  const playTTS = useCallback(
    async (text: string, options?: { force?: boolean }) => {
      const cleaned = sanitizeTextForSpeech(text).trim();
      if (!cleaned) return;
      if ((isMutedRef.current || chatModeRef.current === 'text') && !options?.force) {
        return;
      }

      if (isPausedRef.current) {
        if (!options?.force) return;
        isPausedRef.current = false;
        setIsAvatarPaused(false);
        syncMediaElementState(false, isMutedRef.current);
      }

      if (audioContextRef.current?.state === 'suspended') {
        audioContextRef.current.resume().catch(() => {});
      }

      if (anamConnected && anamClientRef.current?.isStreaming()) {
        try {
          interruptAnamSpeech();
          talkStreamEndedRef.current = false;
          setIsSpeaking(true);
          if (cueChannelOpenRef.current) {
            try {
              anamClientRef.current.sendDirectorNoteCue('warm');
            } catch {
              // ignore cue errors
            }
          }
          await anamClientRef.current.talk(cleaned);
          talkStreamEndedRef.current = true;
          lastAudioActiveAtRef.current = performance.now();
          if (speakingTimerRef.current) clearTimeout(speakingTimerRef.current);
          speakingTimerRef.current = setTimeout(() => {
            if (
              talkStreamEndedRef.current &&
              performance.now() - lastAudioActiveAtRef.current > 600
            ) {
              setIsSpeaking(false);
            }
          }, 1200);
        } catch {
          talkStreamEndedRef.current = true;
          setIsSpeaking(false);
        }
        return;
      }

      try {
        setIsSpeaking(true);
        const res = await fetch('/api/ai/tts', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ text: cleaned }),
        });
        if (!res.ok) {
          setIsSpeaking(false);
          return;
        }
        const blob = await res.blob();
        if (isPausedRef.current || isMutedRef.current) {
          setIsSpeaking(false);
          return;
        }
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
    [
      anamConnected,
      interruptAnamSpeech,
      syncMediaElementState,
    ]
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

    if (audioContextRef.current?.state === 'suspended') {
      audioContextRef.current.resume().catch(() => {});
    }

    // Stop any previous active speech before starting a fresh turn
    if (isSpeaking) {
      interruptAnamSpeech();
      if (audioRef.current) {
        audioRef.current.pause();
      }
      setIsSpeaking(false);
    }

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
    let wasAborted = false;

    const abortController = new AbortController();
    streamAbortControllerRef.current = abortController;

    const isAnamActive = Boolean(anamClientRef.current?.isStreaming());
    const shouldStreamSpeech =
      isAnamActive &&
      chatModeRef.current === 'voice' &&
      !isPausedRef.current &&
      !isMutedRef.current;
    const talkStream = shouldStreamSpeech
      ? anamClientRef.current!.createTalkMessageStream()
      : null;
    activeTalkStreamRef.current = talkStream;
    let didSendSpeechChunk = false;

    if (shouldStreamSpeech && cueChannelOpenRef.current) {
      try {
        anamClientRef.current?.sendDirectorNoteCue('warm');
      } catch {
        // ignore cue errors
      }
    }

    const appendTokenToUi = (token: string) => {
      fullText += token;
      if (
        talkStream?.isActive() &&
        !isPausedRef.current &&
        !isMutedRef.current
      ) {
        const cleanToken = sanitizeChunkForSpeech(token);
        if (cleanToken) {
          if (!didSendSpeechChunk) {
            didSendSpeechChunk = true;
            talkStreamEndedRef.current = false;
            setIsSpeaking(true);
          }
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
        signal: abortController.signal,
        body: JSON.stringify({
          message: trimmed,
          session_id: targetSessionId,
          user_name: user?.name,
          user_id: user?.user_id,
        }),
      });

      if (res.ok && res.body) {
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

        if (
          talkStream?.isActive() &&
          !isPausedRef.current &&
          !isMutedRef.current
        ) {
          await talkStream.streamMessageChunk('', true).catch(() => {});
        }
        talkStreamEndedRef.current = true;
        if (didSendSpeechChunk) {
          lastAudioActiveAtRef.current = performance.now();
          if (speakingTimerRef.current) clearTimeout(speakingTimerRef.current);
          speakingTimerRef.current = setTimeout(() => {
            if (
              talkStreamEndedRef.current &&
              performance.now() - lastAudioActiveAtRef.current > 700
            ) {
              setIsSpeaking(false);
            }
          }, 1800);
        }
      } else {
        const syncRes = await fetch('/api/ai/chat', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          signal: abortController.signal,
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
          if (
            isAnamActive &&
            fullText &&
            chatModeRef.current === 'voice' &&
            !isPausedRef.current &&
            !isMutedRef.current
          ) {
            playTTS(fullText);
          }
        } else {
          fullText =
            'Unable to reach the AI backend right now. Please try again.';
        }
      }
    } catch (err) {
      if (err instanceof DOMException && err.name === 'AbortError') {
        wasAborted = true;
      } else {
        fullText = 'Connection error while contacting the AI backend.';
      }
    } finally {
      streamAbortControllerRef.current = null;
      activeTalkStreamRef.current = null;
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
                    text: fullText || (wasAborted ? 'Stopped.' : 'Done.'),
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

      if (
        fullText &&
        !isAnamActive &&
        !wasAborted &&
        chatModeRef.current === 'voice' &&
        !isPausedRef.current &&
        !isMutedRef.current
      ) {
        playTTS(fullText);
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

    stopAvatarSpeech();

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

  const statusLabel = isAvatarPaused
    ? 'Paused'
    : isConnectingAnam
    ? 'Connecting'
    : isTranscribing
    ? 'Transcribing'
    : isThinking
    ? 'Thinking'
    : isSpeaking
    ? 'Speaking'
    : isListening
    ? 'Listening'
    : 'Ready';

  const handleToggleMute = useCallback(() => {
    setIsMuted((prev) => {
      const next = !prev;
      isMutedRef.current = next;
      if (next) {
        if (audioRef.current) {
          audioRef.current.pause();
        }
        interruptAnamSpeech();
        setIsSpeaking(false);
        setAudioLevel(0);
      }
      syncMediaElementState(isPausedRef.current, next);
      return next;
    });
  }, [interruptAnamSpeech, syncMediaElementState]);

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
      <div className="relative flex h-dvh w-full flex-col items-center justify-center overflow-hidden bg-[#011844] px-4 text-white">
        <div className="pointer-events-none absolute inset-0 overflow-hidden">
          <Image
            src="/images/iiitbh-pyramid-campus.jpg"
            alt="IIIT Bhagalpur Campus"
            fill
            priority
            sizes="100vw"
            className="object-cover object-center blur-[2px] brightness-[0.8]"
          />
          <div className="absolute inset-0 bg-[#011844]/50" />
        </div>

        <div className="relative z-10 flex flex-col items-center gap-5 text-center">
          <div className="flex h-36 w-36 sm:h-44 sm:w-44 items-center justify-center rounded-full bg-white p-2 shadow-2xl ring-4 ring-amber-300/60">
            <Image
              src="/images/iiitbh-logo.png"
              alt="IIIT Bhagalpur"
              width={160}
              height={160}
              className="h-32 w-32 sm:h-40 sm:w-40 rounded-full object-contain"
              priority
            />
          </div>
          <div className="space-y-1.5 drop-shadow-sm">
            <h1 className="font-serif text-2xl font-semibold tracking-tight text-white sm:text-3xl">
              IIIT Bhagalpur
            </h1>
            <p className="text-sm text-slate-200">
              Checking session and opening IIIT Bhagalpur Assistant...
            </p>
          </div>
        </div>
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
      <div className="flex min-h-0 min-w-0 flex-1 flex-col lg:flex-row">
        {/* MIDDLE: Interactive AI Avatar Stage */}
        <main className="min-h-[210px] h-[34dvh] shrink-0 lg:h-full lg:min-w-0 lg:flex-1">
          <AvatarStage
            statusLabel={statusLabel}
            isListening={isListening}
            isThinking={isThinking}
            isSpeaking={isSpeaking}
            isTranscribing={isTranscribing}
            isMuted={isMuted}
            onToggleMute={handleToggleMute}
            isAvatarPaused={isAvatarPaused}
            onTogglePause={togglePauseAvatar}
            onStopSpeaking={stopAvatarSpeech}
            anamConnected={anamConnected}
            isConnectingAnam={isConnectingAnam}
            isVideoReady={isVideoReady}
            audioLevel={audioLevel}
            anamError={anamError}
            onToggleAnamAvatar={toggleAnamAvatar}
            avatarPresets={avatarPresets}
            selectedPreset={selectedPreset}
            onSelectPreset={handleSelectPreset}
            sidebarCollapsed={sidebarCollapsed}
            onExpandSidebar={() => setSidebarCollapsed(false)}
            onOpenMobileHistory={() => setShowMobileHistory(true)}
            isDark={isDark}
            onToggleTheme={toggleTheme}
          />
        </main>

        {/* RIGHT: Clean Chat Transcript & Simple Composer */}
        <div className="flex min-h-0 flex-1 flex-col lg:flex-none lg:w-[420px] xl:w-[460px]">
          <ChatPanel
            activeSession={activeSession}
            isLoadingSession={isLoadingSession}
            isSyncingSession={isSyncingSession}
            isThinking={isThinking}
            isSpeaking={isSpeaking}
            chatMode={chatMode}
            onChatModeChange={handleChangeChatMode}
            isCreatingChat={isCreatingChat}
            isListening={isListening}
            isTranscribing={isTranscribing}
            inputValue={inputValue}
            onInputChange={setInputValue}
            onSend={handleSend}
            onStopSpeaking={stopAvatarSpeech}
            onToggleListening={toggleListening}
            onReloadSession={handleReloadSession}
            onReplayTTS={(text) => playTTS(text, { force: true })}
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
