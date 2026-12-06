'use client';

import React, { useState } from 'react';
import {
  Check,
  Copy,
  ExternalLink,
  Plug,
  Terminal,
  Wrench,
} from 'lucide-react';
import { Button } from '@/components/ui/button';

export const MCP_SERVER_URL = 'https://minor-project-aqrd.onrender.com/mcp';

const MCP_JSON_SNIPPET = `{
  "mcpServers": {
    "iiit-bhagalpur": {
      "url": "${MCP_SERVER_URL}"
    }
  }
}`;

export function McpConnectCard() {
  const [copiedUrl, setCopiedUrl] = useState(false);
  const [copiedJson, setCopiedJson] = useState(false);
  const [activeTab, setActiveTab] = useState<'connect' | 'json'>('connect');

  const handleCopy = async (text: string, type: 'url' | 'json') => {
    try {
      await navigator.clipboard.writeText(text);
      if (type === 'url') {
        setCopiedUrl(true);
        setTimeout(() => setCopiedUrl(false), 1800);
      } else {
        setCopiedJson(true);
        setTimeout(() => setCopiedJson(false), 1800);
      }
    } catch {
      // Clipboard API unavailable
    }
  };

  return (
    <div className="rounded-2xl border border-white/20 bg-white/8 p-5 text-white shadow-lg backdrop-blur-md sm:p-7">
      <div className="flex flex-wrap items-center justify-between gap-3 border-b border-white/15 pb-4">
        <div className="flex items-center gap-2.5">
          <div className="flex h-9 w-9 items-center justify-center rounded-lg bg-white/15 text-amber-300 ring-1 ring-white/20">
            <Plug className="h-4 w-4" />
          </div>
          <div>
            <p className="text-sm font-semibold text-white">
              IIIT Bhagalpur MCP Server
            </p>
            <p className="text-xs text-slate-300">
              Streamable HTTP · Model Context Protocol
            </p>
          </div>
        </div>
        <span className="inline-flex items-center gap-1.5 rounded-full bg-emerald-400/15 px-3 py-1 text-xs font-medium text-emerald-200 ring-1 ring-emerald-400/30">
          <span className="h-2 w-2 rounded-full bg-emerald-400 animate-pulse" />
          Available Now
        </span>
      </div>

      {/* Endpoint URL Bar */}
      <div className="mt-5">
        <label className="text-xs font-medium text-slate-300">
          Server Endpoint URL
        </label>
        <div className="mt-1.5 flex flex-col gap-2 sm:flex-row sm:items-center">
          <div className="flex flex-1 items-center justify-between gap-2 overflow-hidden rounded-xl border border-white/20 bg-white/10 px-3.5 py-2.5 backdrop-blur-xs">
            <code className="truncate font-mono text-xs text-amber-100 sm:text-sm">
              {MCP_SERVER_URL}
            </code>
          </div>
          <div className="flex items-center gap-2 shrink-0">
            <Button
              type="button"
              size="sm"
              onClick={() => handleCopy(MCP_SERVER_URL, 'url')}
              className="gap-1.5 rounded-xl px-3.5 shadow-sm"
            >
              {copiedUrl ? (
                <>
                  <Check className="h-3.5 w-3.5" />
                  Copied
                </>
              ) : (
                <>
                  <Copy className="h-3.5 w-3.5" />
                  Copy URL
                </>
              )}
            </Button>
            <Button
              type="button"
              size="sm"
              variant="outline"
              nativeButton={false}
              render={
                <a
                  href={MCP_SERVER_URL}
                  target="_blank"
                  rel="noreferrer"
                  className="gap-1.5 rounded-xl border-white/25 bg-white/10 px-3.5 text-white hover:bg-white/20 hover:text-white"
                />
              }
            >
              Open
              <ExternalLink className="h-3.5 w-3.5" />
            </Button>
          </div>
        </div>
      </div>

      {/* Tabs: Quick Guide vs JSON Config */}
      <div className="mt-6">
        <div className="inline-flex rounded-lg border border-white/15 bg-white/10 p-1 text-xs">
          <button
            type="button"
            onClick={() => setActiveTab('connect')}
            className={`rounded-md px-3 py-1.5 font-medium transition-colors ${
              activeTab === 'connect'
                ? 'bg-white text-[#011844] shadow-2xs'
                : 'text-slate-200 hover:text-white'
            }`}
          >
            How to Connect
          </button>
          <button
            type="button"
            onClick={() => setActiveTab('json')}
            className={`rounded-md px-3 py-1.5 font-medium transition-colors ${
              activeTab === 'json'
                ? 'bg-white text-[#011844] shadow-2xs'
                : 'text-slate-200 hover:text-white'
            }`}
          >
            Client JSON Config
          </button>
        </div>

        {activeTab === 'connect' ? (
          <div className="mt-4 grid gap-3 sm:grid-cols-2">
            <div className="rounded-xl border border-white/15 bg-white/8 p-4">
              <div className="flex items-center gap-2 text-xs font-semibold text-white">
                <Wrench className="h-3.5 w-3.5 text-amber-300" />
                <span>Exposed Tools &amp; Resources</span>
              </div>
              <ul className="mt-2.5 space-y-2 text-xs text-slate-200/90">
                <li>
                  <code className="rounded bg-white/10 px-1.5 py-0.5 font-mono text-amber-200">
                    ask_mitra
                  </code>{' '}
                  — Query admissions, B.Tech branches, placements &amp; campus
                  info
                </li>
                <li>
                  <code className="rounded bg-white/10 px-1.5 py-0.5 font-mono text-amber-200">
                    mitra://about
                  </code>{' '}
                  &amp;{' '}
                  <code className="rounded bg-white/10 px-1.5 py-0.5 font-mono text-amber-200">
                    mitra://topics
                  </code>
                </li>
              </ul>
            </div>

            <div className="rounded-xl border border-white/15 bg-white/8 p-4">
              <div className="flex items-center gap-2 text-xs font-semibold text-white">
                <Terminal className="h-3.5 w-3.5 text-amber-300" />
                <span>Compatible Clients</span>
              </div>
              <p className="mt-2.5 text-xs leading-relaxed text-slate-200/90">
                Add the server URL directly in{' '}
                <span className="font-medium text-white">
                  Claude Connectors
                </span>
                ,{' '}
                <span className="font-medium text-white">
                  ChatGPT MCP / Developer Mode
                </span>
                , <span className="font-medium text-white">Cursor</span>, or{' '}
                <span className="font-medium text-white">VS Code</span>.
              </p>
            </div>
          </div>
        ) : (
          <div className="relative mt-4 overflow-hidden rounded-xl border border-white/15 bg-[#010e2b]/90 p-4 text-slate-100">
            <button
              type="button"
              onClick={() => handleCopy(MCP_JSON_SNIPPET, 'json')}
              className="absolute top-3 right-3 inline-flex items-center gap-1 rounded-md border border-white/20 bg-white/10 px-2.5 py-1 text-[11px] font-medium text-white hover:bg-white/20 transition-colors"
            >
              {copiedJson ? (
                <>
                  <Check className="h-3 w-3" />
                  Copied
                </>
              ) : (
                <>
                  <Copy className="h-3 w-3" />
                  Copy JSON
                </>
              )}
            </button>
            <pre className="overflow-x-auto font-mono text-xs leading-relaxed text-amber-100">
              <code>{MCP_JSON_SNIPPET}</code>
            </pre>
          </div>
        )}
      </div>
    </div>
  );
}
