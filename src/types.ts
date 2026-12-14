export type EntrySource = 'local' | 'api' | 'pack' | 'manual';
export type EntryStatus = 'ready' | 'missing' | 'loading';
export type StudioTab = 'studio' | 'packs' | 'stats';

export interface SenseGroup {
  partOfSpeech: string;
  definitions: string[];
  example: string;
}

export interface VocabEntry {
  id: string;
  word: string;
  ipa: string;
  senses: SenseGroup[];
  tags: string[];
  source: EntrySource;
  status: EntryStatus;
  selected: boolean;
  errorMessage?: string;
}

export interface LookupProgress {
  completed: number;
  total: number;
  localHits: number;
  apiHits: number;
  missing: number;
  currentWord: string;
}

export interface CompactSense {
  p: string;
  d: string[];
  e: string;
}

export interface CompactDictEntry {
  w: string;
  ipa: string;
  s: CompactSense[];
}

export interface CompactDictFile {
  meta: {
    version: string;
    schema: string;
    count: number;
  };
  entries: Record<string, CompactDictEntry>;
}

export interface StarterPackMeta {
  id: string;
  title: string;
  category: 'author' | 'grade' | 'mini';
  size?: 'full' | 'mini';
  subtitle: string;
  description: string;
  deckName: string;
  accent: string;
  wordCount: number;
  sampleWords: string[];
  file: string;
}

export interface StarterPackRawEntry {
  word: string;
  ipa: string;
  senses: SenseGroup[];
  tags?: string[];
}

export interface StarterPackData {
  id: string;
  title: string;
  category: 'author' | 'grade' | 'mini';
  size?: 'full' | 'mini';
  subtitle: string;
  description: string;
  deckName: string;
  accent: string;
  entries: StarterPackRawEntry[];
}

export interface AuthorDistinctiveWord {
  word: string;
  count: number;
  per10k: number;
  distinctiveness: number;
  inLocalDict: boolean;
}

export interface AuthorThematicShare {
  domain: string;
  percent: number;
  hits: number;
}

export interface AuthorStatProfile {
  id: string;
  name: string;
  era: string;
  works: string;
  accent: string;
  packId: string | null;
  metrics: {
    sampleTokens: number;
    uniqueWords: number;
    lexicalDiversity: number;
    avgWordLength: number;
    polysyllabicRate: number;
    latinateRatio: number;
  };
  distinctiveWords: AuthorDistinctiveWord[];
  thematicShares: AuthorThematicShare[];
}

export interface AuthorStatsFile {
  meta: {
    version: string;
    authorCount: number;
    totalTokens: number;
    methodology: string;
  };
  authors: AuthorStatProfile[];
}
