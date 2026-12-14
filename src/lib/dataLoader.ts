import type {
  AuthorStatsFile,
  StarterPackData,
  StarterPackMeta,
  VocabEntry,
} from '../types';
import { createEntryId } from './dictionary';

let packIndexCache: StarterPackMeta[] | null = null;
const packDataCache = new Map<string, StarterPackData>();
let authorStatsCache: AuthorStatsFile | null = null;

function getBaseUrl(): string {
  return typeof import.meta !== 'undefined' && import.meta.env?.BASE_URL
    ? import.meta.env.BASE_URL
    : './';
}

export async function fetchStarterPackIndex(): Promise<StarterPackMeta[]> {
  if (packIndexCache) return packIndexCache;
  const response = await fetch(`${getBaseUrl()}data/packs/index.json`);
  if (!response.ok) {
    throw new Error(`Could not load starter pack index (${response.status})`);
  }
  packIndexCache = (await response.json()) as StarterPackMeta[];
  return packIndexCache;
}

export async function fetchStarterPack(fileOrId: string): Promise<StarterPackData> {
  const fileName = fileOrId.endsWith('.json') ? fileOrId : `${fileOrId}.json`;
  const cached = packDataCache.get(fileName);
  if (cached) return cached;

  const response = await fetch(`${getBaseUrl()}data/packs/${fileName}`);
  if (!response.ok) {
    throw new Error(`Could not load starter pack "${fileName}" (${response.status})`);
  }
  const data = (await response.json()) as StarterPackData;
  packDataCache.set(fileName, data);
  return data;
}

export function packToVocabEntries(pack: StarterPackData): VocabEntry[] {
  return pack.entries.map((item) => ({
    id: createEntryId(item.word),
    word: item.word,
    ipa: item.ipa ?? '',
    senses: item.senses.map((s) => ({
      partOfSpeech: s.partOfSpeech,
      definitions: [...s.definitions],
      example: s.example ?? '',
    })),
    tags: item.tags ? [...item.tags] : [pack.id],
    source: 'pack',
    status: 'ready',
    selected: true,
  }));
}

export async function fetchAuthorStats(): Promise<AuthorStatsFile> {
  if (authorStatsCache) return authorStatsCache;
  const response = await fetch(`${getBaseUrl()}data/author-stats.json`);
  if (!response.ok) {
    throw new Error(`Could not load author lexicon stats (${response.status})`);
  }
  authorStatsCache = (await response.json()) as AuthorStatsFile;
  return authorStatsCache;
}
