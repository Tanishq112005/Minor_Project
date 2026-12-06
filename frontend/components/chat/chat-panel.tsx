'use client';

import React, { useEffect, useRef, useState } from 'react';
import Image from 'next/image';
import {
  ArrowUp,
  Check,
  Copy,
  Loader2,
  MessageSquareText,
  Mic,
  MicOff,
  RefreshCw,
  Square,
  Volume2,
  X,
} from 'lucide-react';
import { ChatProse } from '@/components/chat/chat-prose';
import type { ChatSession } from '@/components/chat/chat-sidebar';

const STARTER_PROMPTS = [
  'What B.Tech branches are offered at IIIT Bhagalpur?',
  'Tell me about hostel and mess facilities',
  'How are semester exams and grading structured?',
  'What student clubs and technical societies exist?',
];

interface ChatPanelProps {
  activeSession: ChatSession;
  isLoadingSession: boolean;
  isSyncingSession: boolean;
  isThinking: boolean;
  isSpeaking?: boolean;
  chatMode?: 'voice' | 'text';
  onChatModeChange?: (mode: 'voice' | 'text') => void;
  isCreatingChat: boolean;
  isListening: boolean;
  isTranscribing: boolean;
  inputValue: string;
  onInputChange: (value: string) => void;
  onSend: (overrideText?: string) => void;
  onStopSpeaking?: () => void;
  onToggleListening: () => void;
  onReloadSession: () => void;
  onReplayTTS: (text: string) => void;
  chatError: string | null;
  onDismissChatError: () => void;
  sttError: string | null;
  onDismissSttError: () => void;
  transcriptEndRef: React.RefObject<HTMLDivElement | null>;
}

export function ChatPanel({
  activeSession,
  isLoadingSession,
  isSyncingSession,
  isThinking,
  isSpeaking = false,
  chatMode = 'voice',
  onChatModeChange,
  isCreatingChat,
  isListening,
  isTranscribing,
  inputValue,
  onInputChange,
  onSend,
  onStopSpeaking,
  onToggleListening,
  onReloadSession,
  onReplayTTS,
  chatError,
  onDismissChatError,
  sttError,
  onDismissSttError,
  transcriptEndRef,
}: ChatPanelProps) {
  const [copiedId, setCopiedId] = useState<string | null>(null);
  const textareaRef = useRef<HTMLTextAreaElement>(null);

  // Auto-resize composer textarea like ChatGPT
  useEffect(() => {
    const el = textareaRef.current;
    if (!el) return;
    el.style.height = 'auto';
    el.style.height = `${Math.min(el.scrollHeight, 150)}px`;
  }, [inputValue]);

  const handleCopy = async (id: string, text: string) => {
    try {
      await navigator.clipboard.writeText(text);
      setCopiedId(id);
      setTimeout(() => {
        setCopiedId((prev) => (prev === id ? null : prev));
      }, 1800);
    } catch {
      // ignore clipboard failures
    }
  };

  const canSend = !isThinking && !isCreatingChat && inputValue.trim().length > 0;

  return (
    <aside className="flex h-full min-h-0 flex-col border-t lg:border-t-0 lg:border-l border-border/60 bg-background">
      {/* Clean Minimal Header */}
      <header className="flex h-14 shrink-0 items-center justify-between gap-2 border-b border-border/60 px-4">
        <h1 className="truncate text-sm font-semibold tracking-tight text-foreground">
          {activeSession.title || 'New Conversation'}
        </h1>

        <div className="flex items-center gap-1.5 shrink-0">
          {onChatModeChange && (
            <div
              className="inline-flex items-center rounded-full border border-border/80 bg-muted/50 p-0.5 text-[11px] font-medium"
              role="group"
              aria-label="Chat interaction mode"
            >
              <button
                type="button"
                onClick={() => onChatModeChange('text')}
                className={`inline-flex items-center gap-1 rounded-full px-2.5 py-1 transition-all ${
                  chatMode === 'text'
                    ? 'bg-background text-foreground shadow-2xs'
                    : 'text-muted-foreground hover:text-foreground'
                }`}
                title="Written text chat mode (silent replies)"
              >
                <MessageSquareText className="h-3 w-3" />
                <span>Text</span>
              </button>
              <button
                type="button"
                onClick={() => onChatModeChange('voice')}
                className={`inline-flex items-center gap-1 rounded-full px-2.5 py-1 transition-all ${
                  chatMode === 'voice'
                    ? 'bg-background text-foreground shadow-2xs'
                    : 'text-muted-foreground hover:text-foreground'
                }`}
                title="Voice + live avatar mode"
              >
                <Volume2 className="h-3 w-3" />
                <span>Voice</span>
              </button>
            </div>
          )}

          {isLoadingSession && (
            <Loader2 className="h-3.5 w-3.5 animate-spin text-muted-foreground" />
          )}
          {activeSession.isPersisted && (
            <button
              type="button"
              onClick={onReloadSession}
              disabled={isSyncingSession || isThinking}
              className="rounded-lg p-1.5 text-muted-foreground hover:bg-muted hover:text-foreground disabled:opacity-40 transition-colors"
              title="Sync conversation"
            >
              <RefreshCw
                className={`h-3.5 w-3.5 ${
                  isSyncingSession ? 'animate-spin' : ''
                }`}
              />
            </button>
          )}
        </div>
      </header>

      {/* Messages / Transcript */}
      <div className="chat-scrollbar flex-1 overflow-y-auto px-4 py-5 space-y-5">
        {chatError && (
          <div className="flex items-center justify-between gap-2 rounded-xl border border-destructive/30 bg-destructive/10 px-3.5 py-2.5 text-xs text-destructive">
            <span>{chatError}</span>
            <button
              type="button"
              onClick={onDismissChatError}
              className="shrink-0 hover:opacity-80"
              title="Dismiss"
            >
              <X className="h-3.5 w-3.5" />
            </button>
          </div>
        )}

        {activeSession.messages.length === 0 ? (
          <div className="flex min-h-full flex-col items-center justify-center px-2 py-4 text-center">
            <div className="flex h-20 w-20 items-center justify-center rounded-full bg-white p-1.5 shadow-md ring-1 ring-border">
              <Image
                src="/images/iiitbh-logo.png"
                alt="IIIT Bhagalpur"
                width={68}
                height={68}
                className="h-16 w-16 rounded-full object-contain"
              />
            </div>
            <h2 className="mt-4 text-lg font-semibold tracking-tight text-foreground">
              How can I help you today?
            </h2>
            <p className="mt-1 max-w-xs text-xs leading-relaxed text-muted-foreground">
              Type your question below or use the microphone to ask anything
              about IIIT Bhagalpur.
            </p>

            <div className="mt-6 grid w-full max-w-sm gap-2">
              {STARTER_PROMPTS.map((prompt) => (
                <button
                  key={prompt}
                  type="button"
                  onClick={() => onSend(prompt)}
                  disabled={isThinking || isCreatingChat}
                  className="rounded-xl border border-border/80 bg-muted/30 px-3.5 py-2.5 text-left text-xs text-foreground/85 hover:border-foreground/20 hover:bg-muted/70 disabled:opacity-50 transition-all"
                >
                  {prompt}
                </button>
              ))}
            </div>
          </div>
        ) : (
          activeSession.messages.map((msg) => {
            if (msg.role === 'user') {
              return (
                <div key={msg.id} className="flex justify-end">
                  <div className="max-w-[85%] rounded-2xl rounded-br-sm bg-muted px-4 py-2.5 text-[14.5px] leading-relaxed text-foreground">
                    <p className="whitespace-pre-wrap break-words">{msg.text}</p>
                  </div>
                </div>
              );
            }

            return (
              <div key={msg.id} className="group flex items-start gap-3">
                <div className="mt-0.5 flex h-7 w-7 shrink-0 items-center justify-center rounded-full bg-white p-0.5 ring-1 ring-border">
                  <Image
                    src="/images/iiitbh-logo.png"
                    alt="IIITBH Assistant"
                    width={22}
                    height={22}
                    className="h-5 w-5 rounded-full object-contain"
                  />
                </div>

                <div className="min-w-0 flex-1 space-y-1.5">
                  {msg.isStreaming && !msg.text ? (
                    <div className="flex items-center gap-1.5 py-2">
                      <span className="h-2 w-2 rounded-full bg-muted-foreground/50 animate-bounce [animation-delay:-0.25s]" />
                      <span className="h-2 w-2 rounded-full bg-muted-foreground/50 animate-bounce [animation-delay:-0.12s]" />
                      <span className="h-2 w-2 rounded-full bg-muted-foreground/50 animate-bounce" />
                    </div>
                  ) : (
                    <ChatProse
                      text={msg.text}
                      isStreaming={msg.isStreaming}
                      className="text-foreground"
                    />
                  )}

                  {msg.sources && msg.sources.length > 0 && (
                    <div className="flex flex-wrap gap-1.5 pt-1">
                      {msg.sources.map((src, idx) => (
                        <span
                          key={`${msg.id}-src-${idx}`}
                          className="rounded-md border border-border/70 bg-muted/40 px-2 py-0.5 text-[11px] text-muted-foreground"
                        >
                          {src}
                        </span>
                      ))}
                    </div>
                  )}

                  {msg.text && !msg.isStreaming && (
                    <div className="flex items-center gap-1 pt-0.5 opacity-0 group-hover:opacity-100 focus-within:opacity-100 transition-opacity">
                      <button
                        type="button"
                        onClick={() => handleCopy(msg.id, msg.text)}
                        className="inline-flex items-center gap-1 rounded-md px-1.5 py-1 text-[11px] text-muted-foreground hover:bg-muted hover:text-foreground transition-colors"
                        title="Copy response"
                      >
                        {copiedId === msg.id ? (
                          <>
                            <Check className="h-3 w-3 text-emerald-500" />
                            <span>Copied</span>
                          </>
                        ) : (
                          <>
                            <Copy className="h-3 w-3" />
                            <span>Copy</span>
                          </>
                        )}
                      </button>
                      <button
                        type="button"
                        onClick={() => onReplayTTS(msg.text)}
                        className="inline-flex items-center gap-1 rounded-md px-1.5 py-1 text-[11px] text-muted-foreground hover:bg-muted hover:text-foreground transition-colors"
                        title="Read aloud"
                      >
                        <Volume2 className="h-3 w-3" />
                        <span>Listen</span>
                      </button>
                      <span className="ml-auto text-[11px] text-muted-foreground/70 tabular-nums">
                        {msg.timestamp}
                      </span>
                    </div>
                  )}
                </div>
              </div>
            );
          })
        )}

        {sttError && (
          <div className="flex items-center justify-between gap-2 rounded-xl border border-destructive/30 bg-destructive/10 px-3.5 py-2.5 text-xs text-destructive">
            <span>{sttError}</span>
            <button
              type="button"
              onClick={onDismissSttError}
              className="shrink-0 hover:opacity-80"
              title="Dismiss"
            >
              <X className="h-3.5 w-3.5" />
            </button>
          </div>
        )}
        <div ref={transcriptEndRef} />
      </div>

      {/* Simple, Clean ChatGPT-style Composer */}
      <div className="shrink-0 border-t border-border/50 bg-background/95 px-4 pb-3 pt-2.5">
        <div className="rounded-2xl border border-border bg-card px-3.5 py-2.5 shadow-sm transition-all focus-within:border-primary/60 focus-within:ring-2 focus-within:ring-primary/15">
          <textarea
            ref={textareaRef}
            rows={1}
            value={inputValue}
            onChange={(e) => onInputChange(e.target.value)}
            onKeyDown={(e) => {
              if (e.key === 'Enter' && !e.shiftKey) {
                e.preventDefault();
                onSend();
              }
            }}
            placeholder={
              isListening
                ? 'Listening... tap mic to stop'
                : isTranscribing
                ? 'Transcribing speech...'
                : chatMode === 'text'
                ? 'Write a message (text mode)...'
                : 'Write a message or tap mic to speak...'
            }
            className="max-h-[150px] w-full resize-none bg-transparent py-1 text-[14.5px] leading-6 text-foreground placeholder:text-muted-foreground focus:outline-none"
          />

          <div className="mt-1.5 flex items-center justify-between gap-2">
            <span className="text-[11px] text-muted-foreground/75">
              {isListening
                ? 'Recording audio...'
                : isTranscribing
                ? 'Converting speech to text...'
                : chatMode === 'text'
                ? 'Text mode · Enter to send'
                : 'Enter to send · Shift+Enter for new line'}
            </span>

            <div className="flex items-center gap-1.5">
              <button
                type="button"
                onClick={onToggleListening}
                disabled={isTranscribing}
                className={`flex h-8 w-8 items-center justify-center rounded-full transition-all ${
                  isListening
                    ? 'bg-rose-500 text-white shadow-sm animate-pulse'
                    : 'text-muted-foreground hover:bg-muted hover:text-foreground'
                } disabled:opacity-40`}
                title={isListening ? 'Stop recording' : 'Voice input'}
              >
                {isTranscribing ? (
                  <Loader2 className="h-4 w-4 animate-spin" />
                ) : isListening ? (
                  <MicOff className="h-4 w-4" />
                ) : (
                  <Mic className="h-4 w-4" />
                )}
              </button>

              {(isThinking || isSpeaking) && onStopSpeaking && (
                <button
                  type="button"
                  onClick={onStopSpeaking}
                  className="inline-flex h-8 items-center gap-1 rounded-full bg-rose-500 px-2.5 text-xs font-medium text-white shadow-sm transition-all hover:bg-rose-600 active:scale-95"
                  title="Stop avatar response"
                >
                  <Square className="h-3 w-3 fill-current" />
                  <span>Stop</span>
                </button>
              )}

              <button
                type="button"
                onClick={() => onSend()}
                disabled={!canSend}
                className="inline-flex h-8 items-center gap-1 rounded-full bg-foreground px-3 text-xs font-medium text-background transition-all hover:opacity-90 disabled:bg-muted disabled:text-muted-foreground disabled:opacity-60"
                title="Send message"
              >
                {isThinking ? (
                  <Loader2 className="h-3.5 w-3.5 animate-spin" />
                ) : (
                  <ArrowUp className="h-3.5 w-3.5" />
                )}
                <span>Send</span>
              </button>
            </div>
          </div>
        </div>
      </div>
    </aside>
  );
}
