'use client';

import React from 'react';

interface ChatProseProps {
  text: string;
  isStreaming?: boolean;
  className?: string;
}

function renderInline(line: string, keyPrefix: string): React.ReactNode[] {
  const tokenRegex = /(`[^`]+`|\*\*[^*]+\*\*|\*[^*]+\*)/g;
  const parts: React.ReactNode[] = [];
  let lastIndex = 0;
  let match: RegExpExecArray | null;
  let idx = 0;

  while ((match = tokenRegex.exec(line)) !== null) {
    if (match.index > lastIndex) {
      parts.push(line.slice(lastIndex, match.index));
    }
    const token = match[0];
    const key = `${keyPrefix}-${idx++}`;

    if (token.startsWith('`') && token.endsWith('`')) {
      parts.push(
        <code
          key={key}
          className="rounded-md bg-muted px-1.5 py-0.5 font-mono text-[13px] font-normal"
        >
          {token.slice(1, -1)}
        </code>
      );
    } else if (token.startsWith('**') && token.endsWith('**')) {
      parts.push(
        <strong key={key} className="font-semibold">
          {token.slice(2, -2)}
        </strong>
      );
    } else if (token.startsWith('*') && token.endsWith('*')) {
      parts.push(
        <em key={key} className="italic">
          {token.slice(1, -1)}
        </em>
      );
    }
    lastIndex = tokenRegex.lastIndex;
  }

  if (lastIndex < line.length) {
    parts.push(line.slice(lastIndex));
  }

  return parts;
}

export function ChatProse({ text, isStreaming, className = '' }: ChatProseProps) {
  const lines = text.split('\n');
  const blocks: React.ReactNode[] = [];
  let i = 0;
  let blockKey = 0;

  while (i < lines.length) {
    const line = lines[i];

    // Fenced code block
    if (line.trimStart().startsWith('```')) {
      const codeLines: string[] = [];
      i++;
      while (i < lines.length && !lines[i].trimStart().startsWith('```')) {
        codeLines.push(lines[i]);
        i++;
      }
      if (i < lines.length) i++;
      blocks.push(
        <pre
          key={`b-${blockKey++}`}
          className="my-3 overflow-x-auto rounded-xl border border-border bg-muted/70 px-3.5 py-3 font-mono text-[13px] leading-relaxed"
        >
          <code>{codeLines.join('\n')}</code>
        </pre>
      );
      continue;
    }

    // Blank line
    if (!line.trim()) {
      i++;
      continue;
    }

    // Headings (#, ##, ###)
    const headingMatch = line.match(/^(#{1,3})\s+(.+)$/);
    if (headingMatch) {
      const level = headingMatch[1].length;
      const content = renderInline(headingMatch[2], `h-${blockKey}`);
      const headingClasses =
        level === 1
          ? 'mt-4 mb-2 first:mt-0 text-xl font-semibold tracking-[-0.015em] leading-snug'
          : level === 2
          ? 'mt-4 mb-1.5 first:mt-0 text-lg font-semibold tracking-[-0.015em] leading-snug'
          : 'mt-3.5 mb-1 first:mt-0 text-base font-semibold tracking-[-0.01em] leading-snug';

      blocks.push(
        <div key={`b-${blockKey++}`} className={headingClasses}>
          {content}
        </div>
      );
      i++;
      continue;
    }

    // Unordered list
    if (/^\s*[-*]\s+/.test(line)) {
      const items: React.ReactNode[] = [];
      while (i < lines.length && /^\s*[-*]\s+/.test(lines[i])) {
        const itemText = lines[i].replace(/^\s*[-*]\s+/, '');
        items.push(
          <li key={`li-${blockKey}-${items.length}`} className="leading-[1.65]">
            {renderInline(itemText, `ul-${blockKey}-${items.length}`)}
          </li>
        );
        i++;
      }
      blocks.push(
        <ul
          key={`b-${blockKey++}`}
          className="my-2.5 list-disc space-y-1.5 pl-5 text-[15px] tracking-[-0.003em]"
        >
          {items}
        </ul>
      );
      continue;
    }

    // Ordered list
    if (/^\s*\d+\.\s+/.test(line)) {
      const items: React.ReactNode[] = [];
      while (i < lines.length && /^\s*\d+\.\s+/.test(lines[i])) {
        const itemText = lines[i].replace(/^\s*\d+\.\s+/, '');
        items.push(
          <li key={`oli-${blockKey}-${items.length}`} className="leading-[1.65]">
            {renderInline(itemText, `ol-${blockKey}-${items.length}`)}
          </li>
        );
        i++;
      }
      blocks.push(
        <ol
          key={`b-${blockKey++}`}
          className="my-2.5 list-decimal space-y-1.5 pl-5 text-[15px] tracking-[-0.003em]"
        >
          {items}
        </ol>
      );
      continue;
    }

    // Paragraph (group consecutive plain lines)
    const paraLines: string[] = [];
    while (
      i < lines.length &&
      lines[i].trim() !== '' &&
      !lines[i].trimStart().startsWith('```') &&
      !/^#{1,3}\s+/.test(lines[i]) &&
      !/^\s*[-*]\s+/.test(lines[i]) &&
      !/^\s*\d+\.\s+/.test(lines[i])
    ) {
      paraLines.push(lines[i]);
      i++;
    }

    blocks.push(
      <p
        key={`b-${blockKey++}`}
        className="text-[15px] leading-[1.65] tracking-[-0.003em] [&:not(:last-child)]:mb-3"
      >
        {paraLines.map((pLine, idx) => (
          <React.Fragment key={`pl-${idx}`}>
            {idx > 0 && <br />}
            {renderInline(pLine, `p-${blockKey}-${idx}`)}
          </React.Fragment>
        ))}
      </p>
    );
  }

  return (
    <div className={className}>
      {blocks}
      {isStreaming && (
        <span className="inline-block h-4 w-1.5 translate-y-0.5 animate-pulse bg-primary align-middle" />
      )}
    </div>
  );
}
