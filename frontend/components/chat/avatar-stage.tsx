'use client';

import React from 'react';
import Image from 'next/image';
import {
  Loader2,
  Moon,
  PanelLeftOpen,
  Sun,
  Video,
  VideoOff,
  Volume2,
  VolumeX,
} from 'lucide-react';

interface AvatarStageProps {
  statusLabel: string;
  isListening: boolean;
  isThinking: boolean;
  isSpeaking: boolean;
  isTranscribing: boolean;
  isMuted: boolean;
  onToggleMute: () => void;
  anamConnected: boolean;
  isConnectingAnam: boolean;
  anamError: string | null;
  onToggleAnamAvatar: () => void;
  sidebarCollapsed: boolean;
  onExpandSidebar: () => void;
  onOpenMobileHistory: () => void;
  isDark: boolean;
  onToggleTheme: () => void;
}

export function AvatarStage({
  statusLabel,
  isListening,
  isThinking,
  isSpeaking,
  isTranscribing,
  isMuted,
  onToggleMute,
  anamConnected,
  isConnectingAnam,
  anamError,
  onToggleAnamAvatar,
  sidebarCollapsed,
  onExpandSidebar,
  onOpenMobileHistory,
  isDark,
  onToggleTheme,
}: AvatarStageProps) {
  const isActiveState = isSpeaking || isThinking || isListening || isTranscribing;

  const statusDotClass = isListening
    ? 'bg-rose-500 animate-pulse'
    : isSpeaking
    ? 'bg-emerald-500 animate-pulse'
    : isThinking || isTranscribing
    ? 'bg-amber-500 animate-pulse'
    : 'bg-emerald-500/80';

  const stageCaption = isTranscribing
    ? 'Transcribing your voice...'
    : isListening
    ? 'Listening — speak naturally...'
    : isThinking
    ? 'Thinking through your question...'
    : isSpeaking
    ? 'Speaking response...'
    : 'Ask a question or start the live video avatar';

  return (
    <section className="relative flex h-full flex-col overflow-hidden bg-background">
      {/* Subtle Studio Ambient Glow */}
      <div
        className={`pointer-events-none absolute inset-0 transition-opacity duration-700 ${
          isActiveState ? 'opacity-100' : 'opacity-65'
        } bg-[radial-gradient(ellipse_at_center,oklch(0.7686_0.1647_70.0804_/_0.08),transparent_62%)]`}
      />

      {/* Minimal Top Bar */}
      <header className="relative z-10 flex h-14 shrink-0 items-center justify-between px-4">
        <div className="flex items-center gap-2">
          {/* Mobile drawer trigger */}
          <button
            type="button"
            onClick={onOpenMobileHistory}
            className="lg:hidden rounded-lg p-2 text-muted-foreground hover:bg-muted hover:text-foreground transition-colors"
            title="Open chat history"
          >
            <PanelLeftOpen className="h-4 w-4" />
          </button>

          {/* Desktop sidebar reopen trigger when collapsed */}
          {sidebarCollapsed && (
            <button
              type="button"
              onClick={onExpandSidebar}
              className="hidden lg:inline-flex rounded-lg p-2 text-muted-foreground hover:bg-muted hover:text-foreground transition-colors"
              title="Open sidebar"
            >
              <PanelLeftOpen className="h-4 w-4" />
            </button>
          )}

          <div className="inline-flex items-center gap-2 rounded-full border border-border/70 bg-muted/40 px-3 py-1 text-xs font-medium text-foreground/90 backdrop-blur-xs">
            <span className={`h-2 w-2 rounded-full ${statusDotClass}`} />
            <span>{statusLabel}</span>
          </div>
        </div>

        <div className="flex items-center gap-1.5">
          <button
            type="button"
            onClick={onToggleAnamAvatar}
            disabled={isConnectingAnam}
            className={`inline-flex items-center gap-1.5 rounded-full border px-3 py-1.5 text-xs font-medium transition-all ${
              anamConnected
                ? 'border-emerald-500/30 bg-emerald-500/10 text-emerald-700 dark:text-emerald-300 hover:bg-emerald-500/15'
                : 'border-border/80 bg-background text-foreground hover:bg-muted/70'
            }`}
            title={
              anamConnected
                ? 'Disconnect live video avatar'
                : 'Start live video avatar'
            }
          >
            {isConnectingAnam ? (
              <Loader2 className="h-3.5 w-3.5 animate-spin" />
            ) : anamConnected ? (
              <Video className="h-3.5 w-3.5" />
            ) : (
              <VideoOff className="h-3.5 w-3.5 text-muted-foreground" />
            )}
            <span>
              {isConnectingAnam
                ? 'Connecting...'
                : anamConnected
                ? 'Avatar Live'
                : 'Start Avatar'}
            </span>
          </button>

          <button
            type="button"
            onClick={onToggleMute}
            className={`rounded-full border border-border/70 p-2 transition-colors ${
              isMuted
                ? 'bg-muted text-foreground'
                : 'bg-background text-muted-foreground hover:bg-muted/70 hover:text-foreground'
            }`}
            title={isMuted ? 'Unmute voice' : 'Mute voice'}
          >
            {isMuted ? (
              <VolumeX className="h-4 w-4" />
            ) : (
              <Volume2 className="h-4 w-4" />
            )}
          </button>

          <button
            type="button"
            onClick={onToggleTheme}
            className="rounded-full border border-border/70 bg-background p-2 text-muted-foreground hover:bg-muted/70 hover:text-foreground transition-colors"
            title={isDark ? 'Switch to light mode' : 'Switch to dark mode'}
          >
            {isDark ? <Sun className="h-4 w-4" /> : <Moon className="h-4 w-4" />}
          </button>
        </div>
      </header>

      {/* Main Centered Avatar Area */}
      <div className="relative z-10 flex min-h-0 flex-1 flex-col items-center justify-center px-6 py-4 lg:py-6">
        {anamError && (
          <div className="mb-4 max-w-sm rounded-xl border border-destructive/30 bg-destructive/10 px-3.5 py-2 text-center text-xs text-destructive">
            {anamError}
          </div>
        )}

        {anamConnected ? (
          <div className="flex h-full w-full max-w-xl items-center justify-center">
            <div
              className={`relative aspect-[4/3] max-h-full w-full overflow-hidden rounded-3xl bg-black shadow-2xl transition-all duration-300 ${
                isSpeaking
                  ? 'ring-2 ring-primary/60'
                  : 'ring-1 ring-border/60'
              }`}
            >
              <video
                id="anam-avatar-video"
                autoPlay
                playsInline
                muted={isMuted}
                className="h-full w-full object-cover"
              />
              <div className="pointer-events-none absolute bottom-3 left-3 inline-flex items-center gap-1.5 rounded-full bg-black/55 px-2.5 py-1 text-[11px] font-medium text-white backdrop-blur-md">
                <span className="h-1.5 w-1.5 rounded-full bg-emerald-400 animate-pulse" />
                IIITBH Live Avatar
              </div>
            </div>
          </div>
        ) : (
          <div className="flex flex-col items-center text-center">
            {/* Luminous Ambient Voice Orb */}
            <div className="relative flex h-36 w-36 items-center justify-center sm:h-48 sm:w-48 lg:h-64 lg:w-64">
              {/* Outer Halo */}
              <div
                className={`absolute inset-2 rounded-full transition-all duration-700 ${
                  isSpeaking
                    ? 'scale-110 bg-primary/20 blur-2xl'
                    : isListening
                    ? 'scale-110 bg-rose-500/15 blur-2xl'
                    : isThinking
                    ? 'scale-105 bg-primary/15 blur-2xl animate-pulse'
                    : 'bg-primary/10 blur-2xl animate-orb-breathe'
                }`}
              />

              {/* Subtle Orbital Ring */}
              <div
                className={`absolute inset-3 rounded-full border transition-all duration-500 lg:inset-4 ${
                  isSpeaking
                    ? 'scale-105 border-primary/35'
                    : isListening
                    ? 'scale-105 border-rose-500/30'
                    : 'border-border/60'
                }`}
              />

              {/* Core Sphere */}
              <div
                className={`relative flex h-28 w-28 flex-col items-center justify-center rounded-full border bg-gradient-to-b from-card via-card to-muted/70 shadow-xl transition-all duration-300 sm:h-36 sm:w-36 lg:h-44 lg:w-44 ${
                  isSpeaking
                    ? 'scale-[1.03] border-primary/50 shadow-primary/15'
                    : isListening
                    ? 'scale-[1.02] border-rose-500/40'
                    : isThinking
                    ? 'border-primary/40'
                    : 'border-border/80'
                }`}
              >
                {/* Crest */}
                <div className="flex h-9 w-9 items-center justify-center rounded-full bg-white p-1 shadow-xs ring-1 ring-border/70 sm:h-11 sm:w-11 lg:h-12 lg:w-12">
                  <Image
                    src="/images/iiitbh-logo.png"
                    alt="IIIT Bhagalpur"
                    width={40}
                    height={40}
                    className="h-full w-full rounded-full object-contain"
                  />
                </div>

                {/* Organic Voice Equalizer */}
                <div className="mt-2.5 flex h-4 items-center gap-1 lg:mt-3.5 lg:h-5">
                  {[0.45, 0.85, 1, 0.7, 0.5].map((ratio, idx) => (
                    <span
                      key={idx}
                      className={`w-1 rounded-full transition-all duration-200 ${
                        isSpeaking
                          ? 'bg-primary animate-wave-bar'
                          : isListening
                          ? 'bg-rose-500 animate-wave-bar'
                          : isThinking
                          ? 'bg-primary/70 animate-pulse'
                          : 'bg-muted-foreground/30'
                      }`}
                      style={{
                        height:
                          isSpeaking || isListening
                            ? `${Math.round(ratio * 18)}px`
                            : '4px',
                        animationDelay: `${idx * 110}ms`,
                      }}
                    />
                  ))}
                </div>
              </div>
            </div>

            <h2 className="mt-2 text-sm font-semibold tracking-tight text-foreground sm:mt-3 sm:text-base">
              IIIT Bhagalpur Campus Assistant
            </h2>
            <p className="mt-0.5 max-w-xs text-xs leading-relaxed text-muted-foreground">
              {stageCaption}
            </p>
          </div>
        )}
      </div>
    </section>
  );
}
