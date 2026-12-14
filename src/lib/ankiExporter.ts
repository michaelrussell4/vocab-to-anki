import initSqlJs, { type SqlJsStatic } from 'sql.js';
import sqlWasmUrl from 'sql.js/dist/sql-wasm.wasm?url';
import { Deck, Note, Notetype, Package } from 'ankipack';
import type { VocabEntry } from '../types';
import {
  ANKI_BACK_TEMPLATE,
  ANKI_CARD_CSS,
  ANKI_FRONT_TEMPLATE,
  buildDefinitionsHtml,
} from './cardTemplate';

let sqlInstancePromise: Promise<SqlJsStatic> | null = null;

async function getSqlJs(): Promise<SqlJsStatic> {
  if (!sqlInstancePromise) {
    sqlInstancePromise = initSqlJs({
      locateFile: () => sqlWasmUrl,
    }).catch((err) => {
      sqlInstancePromise = null;
      throw err;
    });
  }
  return sqlInstancePromise;
}

export function isExportableEntry(entry: VocabEntry): boolean {
  if (!entry.selected) return false;
  if (!entry.word.trim()) return false;
  return entry.senses.some(
    (s) => s.definitions.some((d) => d.trim().length > 0) || s.example.trim().length > 0
  );
}

export function sanitizeDeckFilename(deckName: string): string {
  const leaf = deckName.split('::').pop() || deckName;
  const slug = leaf
    .trim()
    .toLowerCase()
    .replace(/[^a-z0-9]+/g, '-')
    .replace(/^-+|-+$/g, '');
  return `${slug || 'vocab-deck'}.apkg`;
}

export async function compileApkgBytes(
  entries: VocabEntry[],
  deckName: string,
  sqlOverride?: SqlJsStatic
): Promise<Uint8Array> {
  const exportable = entries.filter(isExportableEntry);
  if (exportable.length === 0) {
    throw new Error('Select at least one word with a definition before exporting.');
  }

  const SQL = sqlOverride ?? (await getSqlJs());
  const cleanDeckName = deckName.trim() || 'Vocab-to-Anki Studio';

  const notetype = new Notetype({
    name: 'Vocab-to-Anki Studio',
    css: ANKI_CARD_CSS,
    fields: [
      { name: 'Word' },
      { name: 'IPA' },
      { name: 'DefinitionsHTML' },
      { name: 'SourceDeck' },
    ],
    templates: [
      {
        name: 'Vocabulary Card',
        questionFormat: ANKI_FRONT_TEMPLATE,
        answerFormat: ANKI_BACK_TEMPLATE,
      },
    ],
  });

  const deck = new Deck({
    name: cleanDeckName,
    description: 'Compiled locally by Vocab-to-Anki Studio (zero-backend, offline-first).',
    config: null,
  });

  const deckLeafLabel = cleanDeckName.split('::').pop()?.trim() || cleanDeckName;

  for (const entry of exportable) {
    const definitionsHtml = buildDefinitionsHtml(entry.senses);
    const cleanTags = Array.from(
      new Set(
        [...entry.tags, 'vocab-to-anki']
          .map((t) => t.trim().replace(/\s+/g, '-'))
          .filter(Boolean)
      )
    );

    deck.addNote(
      new Note({
        notetype,
        fields: [
          entry.word.trim(),
          entry.ipa.trim(),
          definitionsHtml,
          deckLeafLabel,
        ],
        tags: cleanTags,
      })
    );
  }

  const pkg = new Package();
  pkg.addDeck(deck);
  return pkg.toUint8Array(SQL);
}

export async function downloadApkg(
  entries: VocabEntry[],
  deckName: string
): Promise<{ count: number; filename: string }> {
  const exportable = entries.filter(isExportableEntry);
  const bytes = await compileApkgBytes(exportable, deckName);
  const filename = sanitizeDeckFilename(deckName);

  const arrayBuffer = new ArrayBuffer(bytes.byteLength);
  new Uint8Array(arrayBuffer).set(bytes);
  const blob = new Blob([arrayBuffer], { type: 'application/octet-stream' });
  const url = URL.createObjectURL(blob);

  const anchor = document.createElement('a');
  anchor.href = url;
  anchor.download = filename;
  anchor.style.display = 'none';
  document.body.appendChild(anchor);
  anchor.click();

  setTimeout(() => {
    document.body.removeChild(anchor);
    URL.revokeObjectURL(url);
  }, 1000);

  return { count: exportable.length, filename };
}
