export interface AvatarPreset {
  id: string;
  name: string;
  role: string;
  avatarId: string;
  voiceId: string;
  avatarModel: string;
  imageUrl: string;
}

export const DEFAULT_AVATAR_PRESETS: AvatarPreset[] = [
  {
    id: 'mitra-mia',
    name: 'Mia · Studio',
    role: 'Campus Concierge',
    avatarId: 'edf6fdcb-acab-44b8-b974-ded72665ee26',
    voiceId: '35379b19-0467-5cc3-b2c0-8bbce46ccad3',
    avatarModel: 'cara-4-latest',
    imageUrl:
      'https://lab.anam.ai/api/avatars/edf6fdcb-acab-44b8-b974-ded72665ee26/image/landscape?v=c974e95003a85dd3',
  },
  {
    id: 'mitra-layla',
    name: 'Layla · Office',
    role: 'Academic Advisor',
    avatarId: 'ae2ea8c1-db28-47e3-b6ea-493e4ed3c554',
    voiceId: '9010c2b2-4fc0-11f1-84b0-52bacf74fa75',
    avatarModel: 'cara-4-latest',
    imageUrl:
      'https://lab.anam.ai/api/avatars/ae2ea8c1-db28-47e3-b6ea-493e4ed3c554/image/landscape',
  },
  {
    id: 'mitra-cara',
    name: 'Cara · Campus',
    role: 'Student Guide',
    avatarId: '30fa96d0-26c4-4e55-94a0-517025942e18',
    voiceId: 'e76bbbfb-4db2-529c-b001-ae34c2b066bd',
    avatarModel: 'cara-4-latest',
    imageUrl:
      'https://lab.anam.ai/api/avatars/30fa96d0-26c4-4e55-94a0-517025942e18/image/landscape',
  },
  {
    id: 'mitra-simon',
    name: 'Prof. Simon',
    role: 'Technical Mentor',
    avatarId: '9ed85ab6-595b-4491-8f55-94379560e1cf',
    voiceId: '8fb06fa2-4fc0-11f1-84b0-52bacf74fa75',
    avatarModel: 'cara-4-latest',
    imageUrl:
      'https://lab.anam.ai/api/avatars/9ed85ab6-595b-4491-8f55-94379560e1cf/image/landscape',
  },
  {
    id: 'mitra-robert',
    name: 'Dr. Robert',
    role: 'Executive Advisor',
    avatarId: '8bbf1f70-c286-4da9-8bd7-e99fcf9834a6',
    voiceId: 'c48da1d3-5050-11f1-9076-5e955d484d11',
    avatarModel: 'cara-4-latest',
    imageUrl:
      'https://lab.anam.ai/api/avatars/8bbf1f70-c286-4da9-8bd7-e99fcf9834a6/image/landscape',
  },
];

export async function fetchAvatarPresets(): Promise<AvatarPreset[]> {
  try {
    const res = await fetch('/api/ai/anam-presets', { cache: 'no-store' });
    if (!res.ok) return DEFAULT_AVATAR_PRESETS;
    const data = (await res.json()) as AvatarPreset[];
    return Array.isArray(data) && data.length > 0
      ? data
      : DEFAULT_AVATAR_PRESETS;
  } catch {
    return DEFAULT_AVATAR_PRESETS;
  }
}

/**
 * Strip markdown syntax and raw URLs before sending text to TTS / Anam lip-sync
 * so spoken phrasing sounds natural and human.
 */
export function sanitizeTextForSpeech(text: string): string {
  return text
    .replace(/\[([^\]]+)\]\((?:https?:\/\/|\/)[^)]+\)/g, '$1')
    .replace(/https?:\/\/\S+/g, '')
    .replace(/```[\s\S]*?```/g, ' ')
    .replace(/[*#`|_>~]/g, '')
    .replace(/\s{2,}/g, ' ');
}

/**
 * Lightweight token sanitizer for streaming chunks (preserves leading/trailing spaces).
 */
export function sanitizeChunkForSpeech(token: string): string {
  return token.replace(/[*#`|_>~]/g, '');
}
