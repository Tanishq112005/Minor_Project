'use client';

import React from 'react';
import Image from 'next/image';
import Link from 'next/link';
import {
  Check,
  Loader2,
  LogIn,
  PanelLeftClose,
  Pencil,
  Search,
  Settings,
  SquarePen,
  Trash2,
  X,
} from 'lucide-react';
import type { AuthUser } from '@/lib/auth-client';
import type { UiChatMessage } from '@/lib/chat-api';

export interface ChatSession {
  id: string;
  title: string;
  messages: UiChatMessage[];
  messageCount?: number;
  updatedAt?: string;
  isPersisted: boolean;
  loaded?: boolean;
}

interface ChatSidebarProps {
  user: AuthUser | null;
  isAuthChecked: boolean;
  sessions: ChatSession[];
  activeSessionId: string;
  searchQuery: string;
  onSearchQueryChange: (value: string) => void;
  showSearch: boolean;
  onToggleSearch: () => void;
  isInitializingChats: boolean;
  isCreatingChat: boolean;
  isThinking: boolean;
  deletingSessionId: string | null;
  confirmClearAll: boolean;
  onConfirmClearAllChange: (value: boolean) => void;
  isClearingAll: boolean;
  editingSessionId: string | null;
  editingTitle: string;
  onEditingTitleChange: (value: string) => void;
  onCancelRename: () => void;
  onSaveRename: (sessionId: string) => void;
  onStartRename: (e: React.MouseEvent, session: ChatSession) => void;
  onDeleteChat: (e: React.MouseEvent, session: ChatSession) => void;
  onDeleteAllChats: () => void;
  onSelectSession: (sessionId: string) => void;
  onNewChat: () => void;
  onCollapseSidebar: () => void;
}

function getInitials(name?: string | null): string {
  if (!name) return 'U';
  const parts = name.trim().split(/\s+/);
  if (parts.length === 1) return parts[0].slice(0, 2).toUpperCase();
  return `${parts[0][0] ?? ''}${parts[parts.length - 1][0] ?? ''}`.toUpperCase();
}

export function ChatSidebar({
  user,
  isAuthChecked,
  sessions,
  activeSessionId,
  searchQuery,
  onSearchQueryChange,
  showSearch,
  onToggleSearch,
  isInitializingChats,
  isCreatingChat,
  isThinking,
  deletingSessionId,
  confirmClearAll,
  onConfirmClearAllChange,
  isClearingAll,
  editingSessionId,
  editingTitle,
  onEditingTitleChange,
  onCancelRename,
  onSaveRename,
  onStartRename,
  onDeleteChat,
  onDeleteAllChats,
  onSelectSession,
  onNewChat,
  onCollapseSidebar,
}: ChatSidebarProps) {
  const filteredSessions = sessions.filter((s) =>
    s.title.toLowerCase().includes(searchQuery.toLowerCase())
  );

  return (
    <div className="flex h-full flex-col bg-sidebar text-sidebar-foreground">
      {/* Brand & Collapse Header */}
      <div className="flex h-16 shrink-0 items-center justify-between border-b border-border/50 px-3">
        <Link
          href="/"
          className="flex min-w-0 items-center gap-2.5 rounded-xl px-1.5 py-1 hover:bg-muted/70 transition-colors"
          title="Back to IIIT Bhagalpur Home"
        >
          <span className="flex h-10 w-10 shrink-0 items-center justify-center rounded-full bg-white p-0.5 ring-1 ring-[#011844]/15 dark:ring-border shadow-sm">
            <Image
              src="/images/iiitbh-logo.png"
              alt="IIIT Bhagalpur"
              width={36}
              height={36}
              className="h-9 w-9 rounded-full object-contain"
            />
          </span>
          <div className="flex min-w-0 flex-col">
            <span className="truncate text-[15px] font-bold tracking-tight text-[#011844] dark:text-foreground leading-tight">
              IIIT Bhagalpur
            </span>
            <span className="truncate text-[10.5px] font-medium text-muted-foreground leading-tight">
              Mitra AI Assistant
            </span>
          </div>
        </Link>

        <div className="flex items-center gap-0.5">
          <button
            type="button"
            onClick={onToggleSearch}
            className={`rounded-lg p-1.5 transition-colors ${
              showSearch
                ? 'bg-muted text-foreground'
                : 'text-muted-foreground hover:bg-muted/80 hover:text-foreground'
            }`}
            title="Search conversations"
          >
            <Search className="h-4 w-4" />
          </button>
          <button
            type="button"
            onClick={onCollapseSidebar}
            className="rounded-lg p-1.5 text-muted-foreground hover:bg-muted/80 hover:text-foreground transition-colors"
            title="Close sidebar"
          >
            <PanelLeftClose className="h-4 w-4" />
          </button>
        </div>
      </div>

      {/* Primary New Chat Action */}
      <div className="px-2.5 pb-2">
        <button
          type="button"
          onClick={onNewChat}
          disabled={isCreatingChat || isThinking}
          className="flex w-full items-center gap-2.5 rounded-xl px-3 py-2 text-sm font-medium text-foreground hover:bg-muted/80 active:scale-[0.99] disabled:opacity-50 transition-all"
        >
          {isCreatingChat ? (
            <Loader2 className="h-4 w-4 animate-spin text-muted-foreground" />
          ) : (
            <SquarePen className="h-4 w-4 text-muted-foreground" />
          )}
          <span>New chat</span>
        </button>

        {showSearch && (
          <div className="relative mt-2">
            <Search className="pointer-events-none absolute left-2.5 top-1/2 h-3.5 w-3.5 -translate-y-1/2 text-muted-foreground" />
            <input
              type="text"
              value={searchQuery}
              onChange={(e) => onSearchQueryChange(e.target.value)}
              placeholder="Search chats..."
              autoFocus
              className="w-full rounded-xl border border-border bg-background py-1.5 pl-8 pr-7 text-xs text-foreground placeholder:text-muted-foreground focus:border-foreground/30 focus:outline-none transition-colors"
            />
            {searchQuery && (
              <button
                type="button"
                onClick={() => onSearchQueryChange('')}
                className="absolute right-2 top-1/2 -translate-y-1/2 text-muted-foreground hover:text-foreground"
                title="Clear search"
              >
                <X className="h-3 w-3" />
              </button>
            )}
          </div>
        )}
      </div>

      {/* Scrollable Recent Chats */}
      <div className="chat-scrollbar flex-1 overflow-y-auto px-2.5 py-2 space-y-1">
        {isAuthChecked && !user && (
          <Link
            href="/login"
            className="mb-3 flex items-center gap-2.5 rounded-xl border border-border/80 bg-background/80 px-3 py-2.5 text-xs font-medium text-foreground hover:bg-muted/80 transition-colors shadow-2xs"
          >
            <LogIn className="h-3.5 w-3.5 text-primary shrink-0" />
            <span>Sign in to save &amp; sync chats</span>
          </Link>
        )}

        <div className="flex items-center justify-between px-2.5 pb-1 pt-1">
          <p className="text-[11px] font-medium uppercase tracking-wider text-muted-foreground/80">
            Recent
          </p>
          {sessions.length > 0 &&
            (confirmClearAll ? (
              <div className="flex items-center gap-2">
                <button
                  type="button"
                  onClick={onDeleteAllChats}
                  disabled={isClearingAll}
                  className="text-[11px] font-medium text-destructive hover:underline"
                >
                  {isClearingAll ? 'Clearing...' : 'Confirm'}
                </button>
                <button
                  type="button"
                  onClick={() => onConfirmClearAllChange(false)}
                  className="text-[11px] text-muted-foreground hover:text-foreground"
                >
                  Cancel
                </button>
              </div>
            ) : (
              <button
                type="button"
                onClick={() => onConfirmClearAllChange(true)}
                className="text-[11px] text-muted-foreground/80 hover:text-destructive transition-colors"
                title="Clear all conversations"
              >
                Clear
              </button>
            ))}
        </div>

        {isInitializingChats ? (
          <div className="flex items-center gap-2 px-2.5 py-3 text-xs text-muted-foreground">
            <Loader2 className="h-3.5 w-3.5 animate-spin" />
            <span>Loading conversations...</span>
          </div>
        ) : filteredSessions.length === 0 ? (
          <p className="px-2.5 py-3 text-xs text-muted-foreground">
            {searchQuery ? 'No matching chats' : 'No conversations yet'}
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
                  className="flex items-center gap-1 rounded-xl bg-muted px-2 py-1.5"
                >
                  <input
                    type="text"
                    value={editingTitle}
                    onChange={(e) => onEditingTitleChange(e.target.value)}
                    onKeyDown={(e) => {
                      if (e.key === 'Enter') onSaveRename(session.id);
                      else if (e.key === 'Escape') onCancelRename();
                    }}
                    autoFocus
                    className="min-w-0 flex-1 rounded-md border border-border bg-background px-2 py-1 text-xs text-foreground focus:border-foreground/30 focus:outline-none"
                  />
                  <button
                    type="button"
                    onClick={() => onSaveRename(session.id)}
                    className="rounded p-1 text-foreground hover:bg-background"
                    title="Save"
                  >
                    <Check className="h-3.5 w-3.5" />
                  </button>
                  <button
                    type="button"
                    onClick={onCancelRename}
                    className="rounded p-1 text-muted-foreground hover:bg-background hover:text-foreground"
                    title="Cancel"
                  >
                    <X className="h-3.5 w-3.5" />
                  </button>
                </div>
              );
            }

            return (
              <div
                key={session.id}
                onClick={() => onSelectSession(session.id)}
                role="button"
                tabIndex={0}
                onKeyDown={(e) => {
                  if (e.key === 'Enter' || e.key === ' ') {
                    e.preventDefault();
                    onSelectSession(session.id);
                  }
                }}
                className={`group flex w-full cursor-pointer items-center justify-between gap-1.5 rounded-xl px-2.5 py-2 text-left text-[13.5px] leading-5 transition-colors ${
                  isActive
                    ? 'bg-muted font-medium text-foreground'
                    : 'text-foreground/75 hover:bg-muted/60 hover:text-foreground'
                }`}
              >
                <span className="truncate flex-1">{session.title}</span>
                <div
                  className={`flex items-center gap-0.5 shrink-0 transition-opacity ${
                    isActive
                      ? 'opacity-70 group-hover:opacity-100'
                      : 'opacity-0 group-hover:opacity-100 focus-within:opacity-100'
                  }`}
                >
                  <button
                    type="button"
                    onClick={(e) => onStartRename(e, session)}
                    className="rounded-md p-1 text-muted-foreground hover:bg-background hover:text-foreground"
                    title="Rename"
                  >
                    <Pencil className="h-3 w-3" />
                  </button>
                  <button
                    type="button"
                    onClick={(e) => onDeleteChat(e, session)}
                    disabled={isDeleting}
                    className="rounded-md p-1 text-muted-foreground hover:bg-background hover:text-destructive"
                    title="Delete"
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

      {/* Bottom User Profile / Account Link */}
      {user && (
        <div className="shrink-0 border-t border-border/60 p-2.5">
          <Link
            href="/account"
            className="flex items-center gap-2.5 rounded-xl px-2 py-2 hover:bg-muted/80 transition-colors"
            title="Manage account"
          >
            <div className="flex h-8 w-8 shrink-0 items-center justify-center rounded-full bg-foreground text-xs font-semibold text-background">
              {getInitials(user.name)}
            </div>
            <div className="min-w-0 flex-1">
              <p className="truncate text-xs font-medium text-foreground">
                {user.name}
              </p>
              <p className="truncate text-[11px] text-muted-foreground">
                {user.email}
              </p>
            </div>
            <Settings className="h-3.5 w-3.5 shrink-0 text-muted-foreground" />
          </Link>
        </div>
      )}
    </div>
  );
}
