'use client';

import React, { useState, useRef, useEffect, useCallback } from 'react';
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
} from 'lucide-react';
import { createClient, type AnamClient } from '@anam-ai/js-sdk';
import { ChatProse } from '@/components/chat/chat-prose';

interface Message {
  id: string;
  role: 'user' | 'avatar';
  text: string;
  timestamp: string;
  isStreaming?: boolean;
}

interface ChatSession {
  id: string;
  title: string;
  messages: Message[];
}

const MODELS = [
  'Gemini 4 Hydrogen Low',
  'Gemini 4 Hydrogen Pro',
  'Mitra Core v2',
];

const formatTime = () =>
  new Date().toLocaleTimeString([], {
    hour: '2-digit',
    minute: '2-digit',
  });

export function BentoChatUI() {
  const [sessions, setSessions] = useState<ChatSession[]>([
    {
      id: 'default',
      title: 'New Conversation',
      messages: [],
    },
  ]);
  const [activeSessionId, setActiveSessionId] = useState<string>('default');
  const [inputValue, setInputValue] = useState('');
  const [searchQuery, setSearchQuery] = useState('');
  const [showSearch, setShowSearch] = useState(false);
  const [selectedModel, setSelectedModel] = useState(MODELS[0]);
  const [showModelMenu, setShowModelMenu] = useState(false);

  const [isThinking, setIsThinking] = useState(false);
  const [isSpeaking, setIsSpeaking] = useState(false);
  const [isMuted, setIsMuted] = useState(false);
  const [isListening, setIsListening] = useState(false);
  const [isTranscribing, setIsTranscribing] = useState(false);
  const [sttError, setSttError] = useState<string | null>(null);
  const [isLoadingSession, setIsLoadingSession] = useState(false);
  const [anamConnected, setAnamConnected] = useState(false);
  const [isConnectingAnam, setIsConnectingAnam] = useState(false);
  const [anamError, setAnamError] = useState<string | null>(null);

  const transcriptEndRef = useRef<HTMLDivElement>(null);
  const audioRef = useRef<HTMLAudioElement | null>(null);
  const mediaRecorderRef = useRef<MediaRecorder | null>(null);
  const audioChunksRef = useRef<Blob[]>([]);
  const anamClientRef = useRef<AnamClient | null>(null);
  const anamAutoStartedRef = useRef(false);

  const activeSession =
    sessions.find((s) => s.id === activeSessionId) ?? sessions[0];

  useEffect(() => {
    transcriptEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [activeSession.messages]);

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
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  const toggleAnamAvatar = async () => {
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
  };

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

  // Load session history from /api/ai/session/{session_id}
  const loadSession = async (sessionId: string) => {
    setActiveSessionId(sessionId);
    if (sessionId === 'default') return;

    setIsLoadingSession(true);
    try {
      const res = await fetch(`/api/ai/session/${encodeURIComponent(sessionId)}`);
      if (res.ok) {
        const data = await res.json();
        const rawMessages = data.messages || data.history || [];
        const mapped: Message[] = rawMessages.map(
          (m: { id?: string; role?: string; content?: string; text?: string; timestamp?: string }, idx: number) => ({
            id: m.id || `hist-${idx}`,
            role: m.role === 'user' ? 'user' : 'avatar',
            text: m.content || m.text || '',
            timestamp: m.timestamp || formatTime(),
          })
        );
        setSessions((prev) =>
          prev.map((s) => (s.id === sessionId ? { ...s, messages: mapped } : s))
        );
      }
    } catch {
      // Keep existing local messages if backend session isn't persisted yet
    } finally {
      setIsLoadingSession(false);
    }
  };

  // Send message to /api/ai/chat/stream (with /api/ai/chat fallback)
  const handleSend = async (overrideText?: string) => {
    const trimmed = (overrideText ?? inputValue).trim();
    if (!trimmed || isThinking) return;

    const now = formatTime();
    const userMsg: Message = {
      id: `u-${Date.now()}`,
      role: 'user',
      text: trimmed,
      timestamp: now,
    };

    const avatarMsgId = `a-${Date.now() + 1}`;
    const placeholderAvatarMsg: Message = {
      id: avatarMsgId,
      role: 'avatar',
      text: '',
      timestamp: now,
      isStreaming: true,
    };

    const currentSessionId =
      activeSessionId === 'default' ? undefined : activeSessionId;

    // Update title if first message
    setSessions((prev) =>
      prev.map((s) =>
        s.id === activeSessionId
          ? {
              ...s,
              title:
                s.messages.length === 0
                  ? trimmed.slice(0, 34) + (trimmed.length > 34 ? '...' : '')
                  : s.title,
              messages: [...s.messages, userMsg, placeholderAvatarMsg],
            }
          : s
      )
    );
    setInputValue('');
    setIsThinking(true);

    let fullText = '';
    let resolvedSessionId = activeSessionId;
    const isAnamActive = Boolean(anamClientRef.current?.isStreaming());
    const talkStream = isAnamActive
      ? anamClientRef.current!.createTalkMessageStream()
      : null;
    let usedStreaming = false;

    try {
      const res = await fetch('/api/ai/chat/stream', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          message: trimmed,
          session_id: currentSessionId,
        }),
      });

      if (res.ok && res.body) {
        usedStreaming = true;
        const reader = res.body.getReader();
        const decoder = new TextDecoder();

        while (true) {
          const { done, value } = await reader.read();
          if (done) break;
          const chunk = decoder.decode(value, { stream: true });
          const lines = chunk.split('\n');

          for (const line of lines) {
            if (!line.startsWith('data:')) continue;
            const payloadStr = line.slice(5).trim();
            if (!payloadStr || payloadStr === '[DONE]') continue;

            try {
              const parsed = JSON.parse(payloadStr);
              const token =
                parsed.token ?? parsed.delta ?? parsed.content ?? parsed.response ?? '';
              if (parsed.session_id && resolvedSessionId === 'default') {
                resolvedSessionId = parsed.session_id;
              }
              if (token) {
                fullText += token;
                if (talkStream?.isActive()) {
                  const cleanToken = token.replace(/[*#`|_>]/g, '');
                  if (cleanToken) {
                    talkStream.streamMessageChunk(cleanToken, false).catch(() => {});
                  }
                }
                setSessions((prev) =>
                  prev.map((s) =>
                    s.id === activeSessionId
                      ? {
                          ...s,
                          messages: s.messages.map((m) =>
                            m.id === avatarMsgId ? { ...m, text: fullText } : m
                          ),
                        }
                      : s
                  )
                );
              }
            } catch {
              fullText += payloadStr;
              if (talkStream?.isActive()) {
                talkStream.streamMessageChunk(payloadStr, false).catch(() => {});
              }
            }
          }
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
            session_id: currentSessionId,
          }),
        });
        if (syncRes.ok) {
          const data = await syncRes.json();
          fullText =
            data.response || data.reply || data.message || 'Response received.';
          if (data.session_id && resolvedSessionId === 'default') {
            resolvedSessionId = data.session_id;
          }
          if (isAnamActive && fullText && !isMuted) {
            anamClientRef.current?.talk(fullText).catch(() => {});
          }
        } else {
          fullText = 'Unable to reach the AI backend right now. Please try again.';
        }
      }
    } catch {
      fullText = 'Connection error while contacting the AI backend.';
    } finally {
      setIsThinking(false);
      setSessions((prev) =>
        prev.map((s) => {
          if (s.id !== activeSessionId) return s;
          return {
            ...s,
            id: resolvedSessionId,
            messages: s.messages.map((m) =>
              m.id === avatarMsgId
                ? {
                    ...m,
                    text: fullText || 'Done.',
                    isStreaming: false,
                  }
                : m
            ),
          };
        })
      );
      if (resolvedSessionId !== activeSessionId) {
        setActiveSessionId(resolvedSessionId);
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

  const handleNewChat = () => {
    const newId = `session-${Date.now()}`;
    const newSession: ChatSession = {
      id: newId,
      title: 'New Conversation',
      messages: [],
    };
    setSessions((prev) => [newSession, ...prev]);
    setActiveSessionId(newId);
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

  return (
    <div className="min-h-screen w-full bg-background text-foreground p-3 md:p-5 font-sans antialiased">
      {/* 3-Column Bento Grid */}
      <div className="mx-auto grid h-[calc(100vh-1.5rem)] md:h-[calc(100vh-2.5rem)] max-w-[1600px] grid-cols-1 gap-4 lg:grid-cols-12">
        {/* LEFT SECTION: Compact Chat History */}
        <aside className="hidden lg:flex lg:col-span-2 flex-col min-h-0 rounded-2xl border border-border/80 bg-card/95 backdrop-blur-md overflow-hidden shadow-sm transition-all">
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
                className="rounded-lg p-1.5 text-muted-foreground hover:bg-muted hover:text-foreground transition-colors"
                title="New chat"
              >
                <PanelLeft className="h-4 w-4" />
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
              className="flex w-full items-center gap-2.5 rounded-lg px-2.5 py-2 text-sm font-normal text-foreground hover:bg-muted/70 transition-colors"
            >
              <SquarePen className="h-4 w-4 text-primary" />
              New chat
            </button>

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
              <p className="px-2.5 pb-1.5 text-xs font-medium text-muted-foreground">
                Recents
              </p>
              {filteredSessions.map((session) => {
                const isActive = session.id === activeSessionId;
                return (
                  <button
                    key={session.id}
                    onClick={() => loadSession(session.id)}
                    className={`flex w-full items-center rounded-lg px-2.5 py-2 text-left text-sm leading-5 tracking-[-0.005em] transition-colors ${
                      isActive
                        ? 'bg-accent text-accent-foreground font-normal'
                        : 'text-foreground/85 hover:bg-muted/70 hover:text-foreground'
                    }`}
                  >
                    <span className="truncate">{session.title}</span>
                  </button>
                );
              })}
            </div>
          </div>
        </aside>

        {/* MIDDLE SECTION: Interactive AI Avatar Stage */}
        <main className="lg:col-span-6 flex flex-col min-h-0">
          <section className="relative flex-1 flex flex-col items-center justify-center rounded-2xl border border-border/80 bg-card/95 backdrop-blur-md p-8 md:p-12 overflow-hidden shadow-sm">
            {/* Subtle Ambient Glow */}
            <div className="pointer-events-none absolute inset-0 bg-[radial-gradient(circle_at_center,oklch(0.7686_0.1647_70.0804_/_0.07),transparent_65%)]" />
            {/* Top Status Bar */}
            <div className="absolute top-4 left-4 right-4 flex items-center justify-between">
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
              <div className="flex items-center gap-2">
                <button
                  onClick={toggleAnamAvatar}
                  disabled={isConnectingAnam}
                  className={`inline-flex items-center gap-1.5 rounded-xl border px-3 py-1.5 text-xs font-medium transition-colors ${
                    anamConnected
                      ? 'border-primary/40 bg-primary/15 text-primary hover:bg-primary/25'
                      : 'border-border bg-muted/50 text-foreground hover:bg-muted'
                  }`}
                  title={anamConnected ? 'Disconnect Anam Avatar' : 'Connect Anam Video Avatar'}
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
                  isSpeaking || isThinking ? 'scale-125 bg-primary/25' : 'scale-100'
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
            <div className="flex items-center gap-2">
              <Terminal className="h-4 w-4 text-primary" />
              <span className="text-sm font-semibold tracking-[-0.01em] text-foreground">
                Avatar Transcript
              </span>
            </div>
            <span className="text-xs text-muted-foreground tabular-nums">
              {isLoadingSession ? (
                <Loader2 className="h-3.5 w-3.5 animate-spin" />
              ) : (
                `${activeSession.messages.length} entries`
              )}
            </span>
          </div>

          {/* Transcript Messages */}
          <div className="flex-1 overflow-y-auto p-4 space-y-3.5">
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
                      <span className="text-[11px] tabular-nums">{msg.timestamp}</span>
                    </div>
                  </div>
                  <ChatProse text={msg.text} isStreaming={msg.isStreaming} />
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
              <div className="flex items-center gap-2 pb-2 text-xs text-muted-foreground">
                <span className="inline-flex items-center gap-1 rounded-md bg-muted px-2 py-0.5 border border-border font-medium">
                  Minor <ChevronDown className="h-3 w-3" />
                </span>
                <span className="inline-flex items-center gap-1 rounded-md bg-muted px-2 py-0.5 border border-border font-medium">
                  Local Checkout <ChevronDown className="h-3 w-3" />
                </span>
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
                    disabled={isThinking || !inputValue.trim()}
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
