import type {
  CompactDictEntry,
  CompactDictFile,
  LookupProgress,
  SenseGroup,
  VocabEntry,
} from '../types';

const FREE_DICT_BASE = 'https://freedictionaryapi.com/api/v1/entries/en';
const MAX_DEFS_PER_POS = 3;
const MAX_SENSES_PER_WORD = 4;
const CONCURRENCY_LIMIT = 3;
const API_PACE_MS = 140;

let localDictCache: Map<string, CompactDictEntry> | null = null;
let localDictPromise: Promise<Map<string, CompactDictEntry>> | null = null;
const apiResponseCache = new Map<string, VocabEntry>();

export function createEntryId(word: string): string {
  const slug = word.toLowerCase().replace(/[^a-z0-9]+/g, '-').replace(/^-|-$/g, '') || 'word';
  return `${slug}-${Math.random().toString(36).slice(2, 8)}`;
}

export async function loadLocalDictionary(forceReload = false): Promise<Map<string, CompactDictEntry>> {
  if (localDictCache && !forceReload) {
    return localDictCache;
  }
  if (localDictPromise && !forceReload) {
    return localDictPromise;
  }

  localDictPromise = (async () => {
    const base = typeof import.meta !== 'undefined' && import.meta.env?.BASE_URL
      ? import.meta.env.BASE_URL
      : './';
    const url = `${base}data/local-dict.json`;
    const response = await fetch(url);
    if (!response.ok) {
      throw new Error(`Failed to load local dictionary (${response.status})`);
    }
    const payload = (await response.json()) as CompactDictFile;
    const map = new Map<string, CompactDictEntry>();
    for (const [key, entry] of Object.entries(payload.entries ?? {})) {
      map.set(key.toLowerCase(), entry);
    }
    localDictCache = map;
    return map;
  })().catch((err) => {
    localDictPromise = null;
    throw err;
  });

  return localDictPromise;
}

export function setLocalDictionaryForTest(entries: Record<string, CompactDictEntry> | null): void {
  if (entries === null) {
    localDictCache = null;
    localDictPromise = null;
    apiResponseCache.clear();
    return;
  }
  const map = new Map<string, CompactDictEntry>();
  for (const [k, v] of Object.entries(entries)) {
    map.set(k.toLowerCase(), v);
  }
  localDictCache = map;
}

export function compactToVocabEntry(compact: CompactDictEntry): VocabEntry {
  return {
    id: createEntryId(compact.w),
    word: compact.w,
    ipa: compact.ipa ?? '',
    senses: (compact.s ?? []).map((sense) => ({
      partOfSpeech: sense.p || 'noun',
      definitions: [...(sense.d ?? [])],
      example: sense.e || '',
    })),
    tags: ['local-dict'],
    source: 'local',
    status: 'ready',
    selected: true,
  };
}

interface FreeDictPronunciation {
  type?: string;
  text?: string;
}

interface FreeDictQuote {
  text?: string;
}

interface FreeDictSense {
  definition?: string;
  examples?: string[];
  quotes?: FreeDictQuote[];
}

interface FreeDictLexicalEntry {
  language?: { code?: string };
  partOfSpeech?: string;
  pronunciations?: FreeDictPronunciation[];
  senses?: FreeDictSense[];
}

interface FreeDictPayload {
  word?: string;
  entries?: FreeDictLexicalEntry[];
}

/**
 * Normalize a freedictionaryapi.com v1 JSON response into a VocabEntry.
 * Pure helper exported for unit testing.
 */
export function parseFreeDictResponse(requestedWord: string, payload: unknown): VocabEntry | null {
  if (!payload || typeof payload !== 'object') return null;
  const data = payload as FreeDictPayload;
  const rawEntries = Array.isArray(data.entries) ? data.entries : [];
  if (rawEntries.length === 0) return null;

  const englishEntries = rawEntries.filter(
    (entry) => !entry.language?.code || entry.language.code === 'en'
  );
  const relevantEntries = englishEntries.length > 0 ? englishEntries : rawEntries;

  let ipa = '';
  const sensesByPos = new Map<string, { definitions: string[]; example: string }>();

  for (const lex of relevantEntries) {
    if (!ipa && Array.isArray(lex.pronunciations)) {
      const ipaItem =
        lex.pronunciations.find((p) => p?.type === 'ipa' && p?.text?.trim()) ??
        lex.pronunciations.find((p) => p?.text?.trim());
      if (ipaItem?.text) {
        ipa = ipaItem.text.trim();
      }
    }

    const pos = (lex.partOfSpeech ?? 'noun').trim().toLowerCase() || 'noun';
    const rawSenses = Array.isArray(lex.senses) ? lex.senses : [];
    if (rawSenses.length === 0) continue;

    let bucket = sensesByPos.get(pos);
    if (!bucket) {
      if (sensesByPos.size >= MAX_SENSES_PER_WORD) continue;
      bucket = { definitions: [], example: '' };
      sensesByPos.set(pos, bucket);
    }

    for (const s of rawSenses) {
      const def = s?.definition?.trim();
      if (def && !bucket.definitions.includes(def) && bucket.definitions.length < MAX_DEFS_PER_POS) {
        bucket.definitions.push(def);
      }
      if (!bucket.example) {
        const firstEx = Array.isArray(s?.examples)
          ? s.examples.find((ex) => typeof ex === 'string' && ex.trim())
          : undefined;
        const firstQuote = Array.isArray(s?.quotes)
          ? s.quotes.find((q) => typeof q?.text === 'string' && q.text.trim())?.text
          : undefined;
        const candidate = (firstEx ?? firstQuote ?? '').trim();
        if (candidate) {
          bucket.example = candidate;
        }
      }
    }
  }

  const senses: SenseGroup[] = [];
  for (const [pos, bucket] of sensesByPos.entries()) {
    if (bucket.definitions.length > 0) {
      senses.push({
        partOfSpeech: pos,
        definitions: bucket.definitions,
        example: bucket.example,
      });
    }
  }

  if (senses.length === 0) return null;

  const headword = (typeof data.word === 'string' && data.word.trim()) || requestedWord;
  return {
    id: createEntryId(headword),
    word: headword,
    ipa,
    senses,
    tags: ['freedictionaryapi'],
    source: 'api',
    status: 'ready',
    selected: true,
  };
}

function delay(ms: number, signal?: AbortSignal): Promise<void> {
  return new Promise((resolve, reject) => {
    if (signal?.aborted) {
      reject(new DOMException('Aborted', 'AbortError'));
      return;
    }
    const timer = setTimeout(() => {
      signal?.removeEventListener('abort', onAbort);
      resolve();
    }, ms);
    const onAbort = () => {
      clearTimeout(timer);
      reject(new DOMException('Aborted', 'AbortError'));
    };
    signal?.addEventListener('abort', onAbort, { once: true });
  });
}

async function fetchFromFreeDictApi(
  word: string,
  fetchFn: typeof fetch,
  signal?: AbortSignal
): Promise<{ entry: VocabEntry | null; error?: string }> {
  const key = word.toLowerCase();
  const cached = apiResponseCache.get(key);
  if (cached) {
    return {
      entry: {
        ...cached,
        id: createEntryId(cached.word),
        senses: cached.senses.map((s) => ({ ...s, definitions: [...s.definitions] })),
      },
    };
  }

  const url = `${FREE_DICT_BASE}/${encodeURIComponent(key)}`;
  let attempt = 0;

  while (attempt < 2) {
    attempt += 1;
    const response = await fetchFn(url, { signal });
    if (response.status === 429 && attempt < 2) {
      await delay(900, signal);
      continue;
    }
    if (response.status === 404) {
      return { entry: null, error: 'Not found in dictionary' };
    }
    if (!response.ok) {
      return { entry: null, error: `Lookup error (${response.status})` };
    }
    const json: unknown = await response.json();
    const parsed = parseFreeDictResponse(word, json);
    if (!parsed) {
      return { entry: null, error: 'No English definitions returned' };
    }
    apiResponseCache.set(key, parsed);
    return { entry: parsed };
  }

  return { entry: null, error: 'Rate limited by Free Dictionary API' };
}

export function createMissingEntry(word: string, errorMessage = 'Not found — click to edit'): VocabEntry {
  return {
    id: createEntryId(word),
    word,
    ipa: '',
    senses: [
      {
        partOfSpeech: 'noun',
        definitions: [''],
        example: '',
      },
    ],
    tags: ['custom'],
    source: 'manual',
    status: 'missing',
    selected: true,
    errorMessage,
  };
}

export async function lookupSingleWord(
  word: string,
  options?: { fetchFn?: typeof fetch; signal?: AbortSignal; skipLocal?: boolean }
): Promise<VocabEntry> {
  const fetchFn = options?.fetchFn ?? fetch;
  const key = word.trim().toLowerCase();

  if (!options?.skipLocal) {
    try {
      const localMap = await loadLocalDictionary();
      const localMatch = localMap.get(key);
      if (localMatch) {
        return compactToVocabEntry(localMatch);
      }
    } catch {
      // If local dictionary fails to load, proceed cleanly to API fallback
    }
  }

  try {
    const { entry, error } = await fetchFromFreeDictApi(word.trim(), fetchFn, options?.signal);
    if (entry) return entry;
    return createMissingEntry(word.trim(), error ?? 'Not found');
  } catch (err) {
    if (err instanceof DOMException && err.name === 'AbortError') {
      throw err;
    }
    return createMissingEntry(word.trim(), 'Network request failed');
  }
}

export async function lookupWords(
  words: string[],
  onProgress?: (progress: LookupProgress) => void,
  options?: { signal?: AbortSignal; fetchFn?: typeof fetch }
): Promise<VocabEntry[]> {
  const total = words.length;
  if (total === 0) return [];

  const fetchFn = options?.fetchFn ?? fetch;
  const signal = options?.signal;

  let localMap: Map<string, CompactDictEntry> = new Map();
  try {
    localMap = await loadLocalDictionary();
  } catch {
    localMap = new Map();
  }

  const results: Array<VocabEntry | undefined> = new Array(total);
  const missIndices: number[] = [];

  let completed = 0;
  let localHits = 0;
  let apiHits = 0;
  let missing = 0;

  // Phase 1: Instant local-first resolution
  for (let i = 0; i < total; i += 1) {
    const rawWord = words[i];
    const localHit = localMap.get(rawWord.toLowerCase());
    if (localHit) {
      results[i] = compactToVocabEntry(localHit);
      localHits += 1;
      completed += 1;
    } else {
      missIndices.push(i);
    }
  }

  onProgress?.({
    completed,
    total,
    localHits,
    apiHits,
    missing,
    currentWord: missIndices.length > 0 ? words[missIndices[0]] : '',
  });

  // Phase 2: Polite bounded-concurrency API fallback ONLY on cache misses
  let cursor = 0;
  const workers = Array.from({ length: Math.min(CONCURRENCY_LIMIT, missIndices.length) }, async () => {
    while (cursor < missIndices.length) {
      if (signal?.aborted) {
        throw new DOMException('Aborted', 'AbortError');
      }
      const idx = missIndices[cursor];
      cursor += 1;
      const word = words[idx];

      let resolved: VocabEntry;
      try {
        const { entry, error } = await fetchFromFreeDictApi(word, fetchFn, signal);
        if (entry) {
          resolved = entry;
          apiHits += 1;
        } else {
          resolved = createMissingEntry(word, error ?? 'Not found');
          missing += 1;
        }
      } catch (err) {
        if (err instanceof DOMException && err.name === 'AbortError') {
          throw err;
        }
        resolved = createMissingEntry(word, 'Network error — edit manually');
        missing += 1;
      }

      results[idx] = resolved;
      completed += 1;
      onProgress?.({
        completed,
        total,
        localHits,
        apiHits,
        missing,
        currentWord: word,
      });

      if (cursor < missIndices.length) {
        await delay(API_PACE_MS, signal);
      }
    }
  });

  await Promise.all(workers);

  return results.filter((item): item is VocabEntry => item !== undefined);
}
