import { afterEach, describe, expect, it, vi } from 'vitest';
import {
  lookupWords,
  parseFreeDictResponse,
  setLocalDictionaryForTest,
} from '../src/lib/dictionary';

describe('parseFreeDictResponse', () => {
  it('extracts IPA, grouped POS senses, max 3 definitions, and examples', () => {
    const payload = {
      word: 'lucid',
      entries: [
        {
          language: { code: 'en', name: 'English' },
          partOfSpeech: 'adjective',
          pronunciations: [{ type: 'ipa', text: '/ˈluː.sɪd/' }],
          senses: [
            {
              definition: 'Expressed clearly; easy to understand.',
              examples: ['She wrote a lucid overview of the findings.'],
            },
            { definition: 'Showing ability to think clearly.' },
            { definition: 'Bright or luminous.' },
            { definition: 'Fourth definition that should be pruned.' },
          ],
        },
        {
          language: { code: 'fr', name: 'French' },
          partOfSpeech: 'noun',
          senses: [{ definition: 'Should be ignored because non-English.' }],
        },
      ],
    };

    const entry = parseFreeDictResponse('lucid', payload);
    expect(entry).not.toBeNull();
    expect(entry?.word).toBe('lucid');
    expect(entry?.ipa).toBe('/ˈluː.sɪd/');
    expect(entry?.senses).toHaveLength(1);
    expect(entry?.senses[0].partOfSpeech).toBe('adjective');
    expect(entry?.senses[0].definitions).toHaveLength(3);
    expect(entry?.senses[0].example).toBe('She wrote a lucid overview of the findings.');
    expect(entry?.source).toBe('api');
  });

  it('returns null when payload has no valid English senses', () => {
    expect(parseFreeDictResponse('nope', { word: 'nope', entries: [] })).toBeNull();
    expect(parseFreeDictResponse('nope', null)).toBeNull();
  });
});

describe('lookupWords local-first behavior', () => {
  afterEach(() => {
    setLocalDictionaryForTest(null);
  });

  it('uses local dictionary first and only calls API on cache misses', async () => {
    setLocalDictionaryForTest({
      ephemeral: {
        w: 'ephemeral',
        ipa: '/ɪˈfɛm.ər.əl/',
        s: [
          {
            p: 'adjective',
            d: ['Lasting for a very short time.'],
            e: 'Morning dew is ephemeral.',
          },
        ],
      },
    });

    const mockFetch = vi.fn(async () => {
      return new Response(
        JSON.stringify({
          word: 'quixotic',
          entries: [
            {
              language: { code: 'en' },
              partOfSpeech: 'adjective',
              pronunciations: [{ type: 'ipa', text: '/kwɪkˈsɒt.ɪk/' }],
              senses: [
                {
                  definition: 'Exceedingly idealistic; unrealistic and impractical.',
                  examples: ['A quixotic quest.'],
                },
              ],
            },
          ],
        }),
        { status: 200, headers: { 'Content-Type': 'application/json' } }
      );
    }) as unknown as typeof fetch;

    const results = await lookupWords(['ephemeral', 'quixotic'], undefined, {
      fetchFn: mockFetch,
    });

    expect(mockFetch).toHaveBeenCalledTimes(1);
    expect(String((mockFetch as unknown as ReturnType<typeof vi.fn>).mock.calls[0][0])).toContain(
      'quixotic'
    );
    expect(results).toHaveLength(2);
    expect(results[0].source).toBe('local');
    expect(results[0].word).toBe('ephemeral');
    expect(results[1].source).toBe('api');
    expect(results[1].word).toBe('quixotic');
  });

  it('returns a graceful missing entry when API returns 404', async () => {
    setLocalDictionaryForTest({});
    const mockFetch = vi.fn(async () => new Response('Not Found', { status: 404 })) as unknown as typeof fetch;

    const results = await lookupWords(['nonexistentwordxyz'], undefined, {
      fetchFn: mockFetch,
    });

    expect(results).toHaveLength(1);
    expect(results[0].status).toBe('missing');
    expect(results[0].word).toBe('nonexistentwordxyz');
  });
});
