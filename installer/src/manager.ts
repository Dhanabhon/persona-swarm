import { invoke } from '@tauri-apps/api/core';

export type Language = 'th' | 'en';
export type View = 'install' | 'manage' | 'diagnostics';
export type Action = 'install' | 'uninstall' | 'rollback';

export interface Agent {
  id: string;
  name: string;
  path: string;
  detected: boolean;
  state: 'available' | 'managed' | 'conflict' | 'modified';
  version: string | null;
  python: string | null;
  bundled: boolean;
  canRollback: boolean;
}

export interface Status {
  recovered: boolean;
  version: string;
  platform: string;
  payloadReady: boolean;
  runtimePath: string;
  runtimeBytes: number;
  skillBytes: number;
  agents: Agent[];
}

export interface LanguagePreference {
  language: Language;
  session: number;
}

export async function initialLanguage(): Promise<LanguagePreference> {
  try {
    const { language, session } = await invoke<{ language: Language | null; session: number }>('load_language');
    return { language: language ?? legacyLanguage(), session };
  } catch {
    // The UI remains usable even if this profile cannot access the preferences directory.
    return { language: legacyLanguage(), session: 0 };
  }
}

export function saveLanguage(language: Language, session: number, revision: number) {
  return invoke<void>('save_language', { language, session, revision });
}

// Only read the earlier webview preference when there is no valid native selection.
function legacyLanguage(): Language {
  try {
    const lang = localStorage.getItem('persona-swarm:manager-language');
    if (lang === 'th' || lang === 'en') return lang;
  } catch { /* Continue without persistence. */ }
  return navigator.language.startsWith('th') ? 'th' : 'en';
}

export function formatBytes(bytes: number) {
  if (bytes < 1024) return bytes + ' B';
  if (bytes < 1024 ** 2) return Math.ceil(bytes / 1024) + ' KiB';
  return (bytes / 1024 ** 2).toFixed(1) + ' MiB';
}

export function platformName(target: string) {
  const os = target.includes('darwin') ? 'macOS'
    : target.includes('windows') ? 'Windows'
    : target.includes('linux') ? 'Linux' : null;
  const arch = target.split('-')[0];
  if (!os) return target;
  return os + ' · ' + (arch === 'aarch64' ? 'ARM64' : arch === 'x86_64' ? 'x64' : arch);
}

export function status() {
  return invoke<Status>('status');
}

export function apply(action: Action, agents: Agent[], python: string | null) {
  return invoke<Status>(action, {
    agents: agents.map(agent => agent.id),
    ...(action === 'install' ? { python } : {})
  });
}

export async function diagnose(agent: string) {
  const raw = await invoke<string>('diagnose', { agent });
  const data = JSON.parse(raw);
  return {
    ok: data.ok === true,
    python: String(data.python ?? '—'),
    raw: JSON.stringify(data, null, 2)
  };
}

export function openLink(target: 'guide-en' | 'guide-th' | 'releases') {
  return invoke<void>('open_link', { target });
}

export interface PythonFailure {
  kind: 'python';
  packages: string[];
  detail: string;
}

export function isPythonFailure(value: unknown): value is PythonFailure {
  return typeof value === 'object' && value !== null &&
    'kind' in value && value.kind === 'python' &&
    'packages' in value && Array.isArray(value.packages) &&
    value.packages.every(pin => typeof pin === 'string') &&
    'detail' in value && typeof value.detail === 'string';
}
