import initSqlJs from 'sql.js';
import { describe, expect, it } from 'vitest';
import { compileApkgBytes, sanitizeDeckFilename } from '../src/lib/ankiExporter';
import type { VocabEntry } from '../src/types';

describe('ankiExporter', () => {
  it('sanitizes hierarchical deck names into clean .apkg filenames', () => {
    expect(sanitizeDeckFilename('Vocab-to-Anki::Charles Dickens')).toBe('charles-dickens.apkg');
    expect(sanitizeDeckFilename('   ')).toBe('vocab-deck.apkg');
  });

  it('compiles a valid .apkg ZIP archive client-side with sql.js + ankipack', async () => {
    const SQL = await initSqlJs();
    const entries: VocabEntry[] = [
      {
        id: 'w1',
        word: 'pecuniary',
        ipa: '/pɪˈkjuː.ni.ɛr.i/',
        senses: [
          {
            partOfSpeech: 'adjective',
            definitions: ['Relating to or consisting of money.'],
            example: 'Mr. Micawber endured pecuniary embarrassments.',
          },
        ],
        tags: ['dickens'],
        source: 'local',
        status: 'ready',
        selected: true,
      },
      {
        id: 'w2',
        word: 'skipped-word',
        ipa: '',
        senses: [{ partOfSpeech: 'noun', definitions: ['Ignored because unselected'], example: '' }],
        tags: [],
        source: 'manual',
        status: 'ready',
        selected: false,
      },
    ];

    const bytes = await compileApkgBytes(entries, 'Vocab-to-Anki::Test Deck', SQL);
    expect(bytes).toBeInstanceOf(Uint8Array);
    expect(bytes.byteLength).toBeGreaterThan(500);
    // ZIP local file header signature: PK\x03\x04
    expect(bytes[0]).toBe(0x50);
    expect(bytes[1]).toBe(0x4b);
    expect(bytes[2]).toBe(0x03);
    expect(bytes[3]).toBe(0x04);

    // Verify Anki collection entry name exists inside the zip bytes
    const textSlice = new TextDecoder('latin1').decode(bytes);
    expect(textSlice).toContain('collection.anki2');
  });

  it('throws when no selected entries have definitions', async () => {
    const SQL = await initSqlJs();
    await expect(compileApkgBytes([], 'Empty Deck', SQL)).rejects.toThrow();
  });
});
