'use client';

import React, { useEffect, useRef, useState } from 'react';
import Image from 'next/image';
import {
  Check,
  ChevronDown,
  Loader2,
  Moon,
  PanelLeftOpen,
  Pause,
  Play,
  Sparkles,
  Square,
  Sun,
  Video,
  VideoOff,
  Volume2,
  VolumeX,
} from 'lucide-react';
import type { AvatarPreset } from '@/lib/avatar-presets';

interface AvatarStageProps {
  statusLabel: string;
  isListening: boolean;
  isThinking: boolean;
  isSpeaking: boolean;
  isTranscribing: boolean;
  isMuted: boolean;
  onToggleMute: () => void;
  isAvatarPaused: boolean;
  onTogglePause: () => void;
  onStopSpeaking: () => void;
  anamConnected: boolean;
  isConnectingAnam: boolean;
  isVideoReady: boolean;
  audioLevel: number;
  anamError: string | null;
  onToggleAnamAvatar: () => void;
  avatarPresets: AvatarPreset[];
  selectedPreset: AvatarPreset;
  onSelectPreset: (presetId: string) => void;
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
  isAvatarPaused,
  onTogglePause,
  onStopSpeaking,
  anamConnected,
  isConnectingAnam,
  isVideoReady,
  audioLevel,
  anamError,
  onToggleAnamAvatar,
  avatarPresets,
  selectedPreset,
  onSelectPreset,
  sidebarCollapsed,
  onExpandSidebar,
  onOpenMobileHistory,
  isDark,
  onToggleTheme,
}: AvatarStageProps) {
  const [presetMenuOpen, setPresetMenuOpen] = useState(false);
  const [failedImageUrl, setFailedImageUrl] = useState<string | null>(null);
  const menuRef = useRef<HTMLDivElement>(null);

  const imgFailed = failedImageUrl === selectedPreset.imageUrl;

  useEffect(() => {
    if (!presetMenuOpen) return;
    const handleOutside = (e: MouseEvent) => {
      if (menuRef.current && !menuRef.current.contains(e.target as Node)) {
        setPresetMenuOpen(false);
      }
    };
    document.addEventListener('mousedown', handleOutside);
    return () => document.removeEventListener('mousedown', handleOutside);
  }, [presetMenuOpen]);

  const isActiveState =
    !isAvatarPaused && (isSpeaking || isThinking || isListening || isTranscribing);
  const canStopSpeech = isSpeaking || isThinking;

  const statusDotClass = isAvatarPaused
    ? 'bg-amber-400'
    : isListening
    ? 'bg-rose-500 animate-pulse'
    : isSpeaking
    ? 'bg-emerald-500 animate-pulse'
    : isThinking || isTranscribing || isConnectingAnam
    ? 'bg-amber-500 animate-pulse'
    : anamConnected
    ? 'bg-emerald-500'
    : 'bg-muted-foreground/50';

  const stageCaption = isAvatarPaused
    ? 'Avatar paused — press Resume to continue'
    : isConnectingAnam
    ? 'Establishing photorealistic HD studio stream...'
    : isTranscribing
    ? 'Transcribing your voice...'
    : isListening
    ? 'Listening — speak naturally...'
    : isThinking
    ? 'Thinking through your question...'
    : isSpeaking
    ? 'Speaking — press Stop or Pause anytime'
    : anamConnected
    ? 'Live HD avatar ready — ask anything'
    : 'Start live video or ask a question below';

  const reactiveGlowOpacity =
    isSpeaking && !isAvatarPaused ? Math.min(0.85, 0.28 + audioLevel * 0.65) : 0;

  return (
    <section className="relative flex h-full flex-col overflow-hidden bg-[#011844] text-white">
      {/* Website-Matched IIIT Bhagalpur Campus Backdrop */}
      <div className="pointer-events-none absolute inset-0 overflow-hidden">
        <Image
          src="/images/iiitbh-twilight-campus.jpg"
          alt="IIIT Bhagalpur Campus Backdrop"
          fill
          priority
          sizes="(max-width: 1024px) 100vw, 60vw"
          className="object-cover object-center scale-105 blur-[3px] brightness-[0.72] saturate-110"
        />
        <div className="absolute inset-0 bg-gradient-to-br from-[#011844]/85 via-[#011844]/68 to-[#011844]/90" />
        <div
          className={`absolute inset-0 transition-opacity duration-700 ${
            isActiveState ? 'opacity-100' : 'opacity-65'
          } bg-[radial-gradient(ellipse_at_center,rgba(245,158,11,0.16),transparent_64%)]`}
        />
      </div>

      {/* Studio Top Bar */}
      <header className="relative z-20 flex h-14 shrink-0 items-center justify-between gap-2 px-4">
        <div className="flex items-center gap-2 min-w-0">
          {/* Mobile drawer trigger */}
          <button
            type="button"
            onClick={onOpenMobileHistory}
            className="lg:hidden rounded-lg border border-white/15 bg-[#011844]/55 p-2 text-slate-200 backdrop-blur-md hover:bg-white/15 hover:text-white transition-colors"
            title="Open chat history"
          >
            <PanelLeftOpen className="h-4 w-4" />
          </button>

          {/* Desktop sidebar reopen trigger when collapsed */}
          {sidebarCollapsed && (
            <button
              type="button"
              onClick={onExpandSidebar}
              className="hidden lg:inline-flex rounded-lg border border-white/15 bg-[#011844]/55 p-2 text-slate-200 backdrop-blur-md hover:bg-white/15 hover:text-white transition-colors"
              title="Open sidebar"
            >
              <PanelLeftOpen className="h-4 w-4" />
            </button>
          )}

          {/* Live Status Badge */}
          <div className="inline-flex items-center gap-2 rounded-full border border-white/20 bg-[#011844]/65 px-3 py-1 text-xs font-medium text-white shadow-sm backdrop-blur-md">
            <span className={`h-2 w-2 rounded-full ${statusDotClass}`} />
            <span>{statusLabel}</span>
            {anamConnected && !isAvatarPaused && (
              <span className="hidden sm:inline-block rounded bg-emerald-400/20 px-1.5 py-0.5 text-[10px] font-semibold tracking-wide text-emerald-300">
                HD
              </span>
            )}
          </div>
        </div>

        <div className="flex items-center gap-1.5 shrink-0">
          {/* Presenter Selector */}
          <div ref={menuRef} className="relative">
            <button
              type="button"
              onClick={() => setPresetMenuOpen((prev) => !prev)}
              disabled={isConnectingAnam}
              className="inline-flex items-center gap-1.5 rounded-full border border-white/20 bg-[#011844]/65 px-2.5 py-1 text-xs font-medium text-white shadow-sm backdrop-blur-md transition-colors hover:bg-white/15 disabled:opacity-50"
              title="Switch AI Avatar Presenter"
            >
              {!imgFailed ? (
                <Image
                  src={selectedPreset.imageUrl}
                  alt={selectedPreset.name}
                  width={20}
                  height={20}
                  unoptimized
                  referrerPolicy="no-referrer"
                  onError={() => setFailedImageUrl(selectedPreset.imageUrl)}
                  className="h-5 w-5 rounded-full object-cover object-top ring-1 ring-amber-300/60"
                />
              ) : (
                <Sparkles className="h-3.5 w-3.5 text-amber-300" />
              )}
              <span className="hidden md:inline max-w-[100px] truncate">
                {selectedPreset.name}
              </span>
              <ChevronDown className="h-3 w-3 text-slate-300" />
            </button>

            {presetMenuOpen && (
              <div className="absolute right-0 mt-2 w-64 rounded-2xl border border-border bg-popover/98 p-1.5 text-popover-foreground shadow-2xl backdrop-blur-xl">
                <div className="px-2.5 py-1.5 text-[11px] font-semibold uppercase tracking-wider text-muted-foreground">
                  Select AI Presenter
                </div>
                <div className="space-y-0.5">
                  {avatarPresets.map((preset) => {
                    const isSelected = preset.id === selectedPreset.id;
                    return (
                      <button
                        key={preset.id}
                        type="button"
                        onClick={() => {
                          setPresetMenuOpen(false);
                          onSelectPreset(preset.id);
                        }}
                        className={`flex w-full items-center gap-2.5 rounded-xl px-2.5 py-2 text-left transition-colors ${
                          isSelected
                            ? 'bg-primary/15 text-foreground'
                            : 'hover:bg-muted/80 text-foreground/90'
                        }`}
                      >
                        <Image
                          src={preset.imageUrl}
                          alt={preset.name}
                          width={36}
                          height={36}
                          unoptimized
                          referrerPolicy="no-referrer"
                          className="h-9 w-9 shrink-0 rounded-full object-cover object-top ring-1 ring-border"
                        />
                        <div className="min-w-0 flex-1">
                          <div className="truncate text-xs font-semibold">
                            {preset.name}
                          </div>
                          <div className="truncate text-[11px] text-muted-foreground">
                            {preset.role}
                          </div>
                        </div>
                        {isSelected && (
                          <Check className="h-3.5 w-3.5 shrink-0 text-primary" />
                        )}
                      </button>
                    );
                  })}
                </div>
              </div>
            )}
          </div>

          {/* Start / Disconnect Live Video Avatar */}
          <button
            type="button"
            onClick={onToggleAnamAvatar}
            disabled={isConnectingAnam}
            className={`inline-flex items-center gap-1.5 rounded-full border px-3 py-1.5 text-xs font-medium backdrop-blur-md transition-all ${
              anamConnected
                ? 'border-emerald-400/40 bg-emerald-500/20 text-emerald-200 hover:bg-emerald-500/30'
                : 'border-white/20 bg-[#011844]/65 text-white hover:bg-white/15'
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
              <VideoOff className="h-3.5 w-3.5 text-slate-300" />
            )}
            <span className="hidden sm:inline">
              {isConnectingAnam
                ? 'Connecting...'
                : anamConnected
                ? 'Live'
                : 'Start Video'}
            </span>
          </button>

          {/* Mute / Unmute */}
          <button
            type="button"
            onClick={onToggleMute}
            className={`rounded-full border p-2 backdrop-blur-md transition-colors ${
              isMuted
                ? 'border-rose-400/50 bg-rose-500/25 text-rose-200'
                : 'border-white/20 bg-[#011844]/65 text-slate-200 hover:bg-white/15 hover:text-white'
            }`}
            title={isMuted ? 'Unmute avatar audio' : 'Mute avatar audio'}
          >
            {isMuted ? (
              <VolumeX className="h-4 w-4" />
            ) : (
              <Volume2 className="h-4 w-4" />
            )}
          </button>

          {/* Theme Toggle */}
          <button
            type="button"
            onClick={onToggleTheme}
            className="rounded-full border border-white/20 bg-[#011844]/65 p-2 text-slate-200 backdrop-blur-md hover:bg-white/15 hover:text-white transition-colors"
            title={isDark ? 'Switch to light mode' : 'Switch to dark mode'}
          >
            {isDark ? <Sun className="h-4 w-4" /> : <Moon className="h-4 w-4" />}
          </button>
        </div>
      </header>

      {/* Main Studio Stage */}
      <div className="relative z-10 flex min-h-0 flex-1 flex-col items-center justify-center px-4 pb-4 pt-1 lg:px-6 lg:pb-6">
        {anamError && (
          <div className="mb-3 max-w-md rounded-xl border border-rose-400/40 bg-rose-950/75 px-3.5 py-2 text-center text-xs text-rose-100 backdrop-blur-md">
            {anamError}
          </div>
        )}

        {/* Photorealistic Studio Frame */}
        <div className="relative flex h-full w-full max-w-2xl items-center justify-center">
          <div
            className={`relative aspect-[4/3] max-h-full w-full overflow-hidden rounded-[26px] border bg-[#011844] shadow-2xl transition-all duration-300 ${
              isAvatarPaused
                ? 'border-amber-400/60 ring-2 ring-amber-400/25'
                : isSpeaking
                ? 'border-amber-300/75 ring-2 ring-amber-400/40'
                : isListening
                ? 'border-rose-400/65 ring-2 ring-rose-400/30'
                : 'border-white/20 ring-1 ring-white/15'
            }`}
            style={
              reactiveGlowOpacity > 0
                ? {
                    boxShadow: `0 24px 64px -12px rgba(245, 158, 11, ${reactiveGlowOpacity * 0.48})`,
                  }
                : undefined
            }
          >
            {/* Photorealistic Poster / Standby Portrait Layer */}
            {!imgFailed ? (
              <Image
                src={selectedPreset.imageUrl}
                alt={selectedPreset.name}
                fill
                unoptimized
                sizes="(max-width: 1024px) 100vw, 672px"
                referrerPolicy="no-referrer"
                onError={() => setFailedImageUrl(selectedPreset.imageUrl)}
                className={`object-cover object-top transition-all duration-700 ${
                  anamConnected && isVideoReady
                    ? 'opacity-0 scale-100'
                    : isSpeaking && !isAvatarPaused
                    ? 'opacity-100 scale-[1.015]'
                    : 'opacity-100 scale-100'
                }`}
              />
            ) : (
              <div className="absolute inset-0 flex items-center justify-center bg-gradient-to-b from-[#011844] to-[#010e29]">
                <div className="flex h-20 w-20 items-center justify-center rounded-full bg-white p-2 shadow-xl ring-2 ring-amber-300/60">
                  <Image
                    src="/images/iiitbh-logo.png"
                    alt="IIIT Bhagalpur"
                    width={64}
                    height={64}
                    className="h-full w-full rounded-full object-contain"
                  />
                </div>
              </div>
            )}

            {/* Live Anam WebRTC Video Layer */}
            {anamConnected && (
              <video
                id="anam-avatar-video"
                autoPlay
                playsInline
                muted={isMuted || isAvatarPaused}
                className={`relative z-10 h-full w-full object-cover object-top transition-opacity duration-500 ${
                  isVideoReady ? 'opacity-100' : 'opacity-0'
                } ${isAvatarPaused ? 'brightness-75 saturate-75' : ''}`}
              />
            )}

            {/* Subtle IIITBH Navy Vignette & Contrast Polish */}
            <div className="pointer-events-none absolute inset-0 z-20 bg-[radial-gradient(circle_at_center,transparent_58%,rgba(1,24,68,0.45)_100%)]" />
            <div className="pointer-events-none absolute inset-x-0 bottom-0 z-20 h-28 bg-gradient-to-t from-[#011844]/85 via-[#011844]/30 to-transparent" />

            {/* Top-Left Institute / Studio Badge */}
            <div className="pointer-events-none absolute left-3.5 top-3.5 z-30 flex items-center gap-2 rounded-full border border-white/20 bg-[#011844]/75 px-2.5 py-1 text-[11px] font-medium text-white backdrop-blur-md shadow-sm">
              <span className="flex h-4 w-4 items-center justify-center rounded-full bg-white p-0.5 ring-1 ring-amber-300/60">
                <Image
                  src="/images/iiitbh-logo.png"
                  alt="IIITBH"
                  width={14}
                  height={14}
                  className="h-full w-full rounded-full object-contain"
                />
              </span>
              <span>Mitra · IIIT Bhagalpur</span>
            </div>

            {/* Connecting Indicator Overlay */}
            {isConnectingAnam && (
              <div className="pointer-events-none absolute inset-0 z-30 flex items-center justify-center bg-[#011844]/30 backdrop-blur-[1px]">
                <div className="inline-flex items-center gap-2 rounded-full border border-white/20 bg-[#011844]/85 px-4 py-2 text-xs font-medium text-white shadow-lg backdrop-blur-md">
                  <Loader2 className="h-3.5 w-3.5 animate-spin text-amber-300" />
                  <span>Connecting photorealistic avatar...</span>
                </div>
              </div>
            )}

            {/* Paused Overlay */}
            {isAvatarPaused && (
              <div className="absolute inset-0 z-30 flex flex-col items-center justify-center gap-3 bg-[#011844]/40 backdrop-blur-[2px]">
                <div className="inline-flex items-center gap-2 rounded-full border border-amber-300/45 bg-[#011844]/85 px-3.5 py-1.5 text-xs font-medium text-amber-200 shadow-lg backdrop-blur-md">
                  <Pause className="h-3.5 w-3.5 text-amber-300" />
                  <span>Avatar Paused</span>
                </div>
                <button
                  type="button"
                  onClick={onTogglePause}
                  className="inline-flex items-center gap-2 rounded-full bg-amber-400 px-4 py-2 text-xs font-semibold text-[#011844] shadow-xl transition-transform hover:scale-[1.03] hover:bg-amber-300 active:scale-[0.98]"
                >
                  <Play className="h-3.5 w-3.5 fill-current" />
                  <span>Resume Avatar</span>
                </button>
              </div>
            )}

            {/* Standby CTA when Video Avatar is disconnected */}
            {!anamConnected && !isConnectingAnam && !isAvatarPaused && (
              <div className="absolute right-3.5 top-3.5 z-30">
                <button
                  type="button"
                  onClick={onToggleAnamAvatar}
                  className="inline-flex items-center gap-1.5 rounded-full border border-white/20 bg-[#011844]/75 px-3 py-1.5 text-[11px] font-medium text-white shadow-md backdrop-blur-md transition-all hover:bg-[#011844]/95"
                >
                  <Video className="h-3.5 w-3.5 text-emerald-400" />
                  <span>Start Live Video</span>
                </button>
              </div>
            )}

            {/* Bottom Floating Studio Control Dock */}
            <div className="absolute inset-x-3 bottom-3 z-30 flex items-center justify-between gap-2 rounded-2xl border border-white/20 bg-[#011844]/80 px-3.5 py-2 text-white shadow-xl backdrop-blur-xl">
              {/* Left: Presenter Info + Live Equalizer */}
              <div className="flex min-w-0 items-center gap-2.5">
                <div className="flex h-6 items-center gap-0.5 px-1">
                  {[0.4, 0.75, 1, 0.7, 0.45].map((ratio, idx) => {
                    const dynamicHeight =
                      isSpeaking && !isAvatarPaused
                        ? Math.max(
                            5,
                            Math.round((0.35 + audioLevel * 0.85) * ratio * 20)
                          )
                        : isListening
                        ? Math.round(ratio * 14)
                        : 4;
                    return (
                      <span
                        key={idx}
                        className={`w-1 rounded-full transition-all duration-100 ${
                          isAvatarPaused
                            ? 'bg-amber-400/70'
                            : isSpeaking
                            ? 'bg-emerald-400'
                            : isListening
                            ? 'bg-rose-400 animate-wave-bar'
                            : isThinking
                            ? 'bg-amber-400 animate-pulse'
                            : 'bg-white/40'
                        }`}
                        style={{
                          height: `${dynamicHeight}px`,
                          animationDelay: `${idx * 90}ms`,
                        }}
                      />
                    );
                  })}
                </div>

                <div className="min-w-0">
                  <div className="truncate text-xs font-semibold leading-tight text-white">
                    {selectedPreset.name}
                  </div>
                  <div className="truncate text-[10.5px] text-white/75">
                    {stageCaption}
                  </div>
                </div>
              </div>

              {/* Right: Pause / Stop / Mute Controls */}
              <div className="flex shrink-0 items-center gap-1.5">
                {canStopSpeech && (
                  <button
                    type="button"
                    onClick={onStopSpeaking}
                    className="inline-flex items-center gap-1.5 rounded-full bg-rose-500 px-3 py-1.5 text-xs font-semibold text-white shadow-md transition-all hover:bg-rose-600 active:scale-95"
                    title="Stop avatar speaking right now"
                  >
                    <Square className="h-3 w-3 fill-current" />
                    <span>Stop</span>
                  </button>
                )}

                <button
                  type="button"
                  onClick={onTogglePause}
                  className={`inline-flex items-center gap-1.5 rounded-full border px-3 py-1.5 text-xs font-medium transition-all active:scale-95 ${
                    isAvatarPaused
                      ? 'border-emerald-400/40 bg-emerald-500 text-white hover:bg-emerald-600'
                      : 'border-white/20 bg-white/15 text-white hover:bg-white/25'
                  }`}
                  title={
                    isAvatarPaused
                      ? 'Resume avatar'
                      : 'Pause and stop avatar right here'
                  }
                >
                  {isAvatarPaused ? (
                    <>
                      <Play className="h-3.5 w-3.5 fill-current" />
                      <span>Resume</span>
                    </>
                  ) : (
                    <>
                      <Pause className="h-3.5 w-3.5" />
                      <span>Pause</span>
                    </>
                  )}
                </button>

                <button
                  type="button"
                  onClick={onToggleMute}
                  className={`rounded-full border p-1.5 transition-colors ${
                    isMuted
                      ? 'border-rose-400/40 bg-rose-500/25 text-rose-200'
                      : 'border-white/15 bg-white/10 text-white/85 hover:bg-white/20'
                  }`}
                  title={isMuted ? 'Unmute audio' : 'Mute audio'}
                >
                  {isMuted ? (
                    <VolumeX className="h-3.5 w-3.5" />
                  ) : (
                    <Volume2 className="h-3.5 w-3.5" />
                  )}
                </button>
              </div>
            </div>
          </div>
        </div>
      </div>
    </section>
  );
}
