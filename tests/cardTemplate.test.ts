import { describe, expect, it } from 'vitest';
import {
  ANKI_CARD_CSS,
  buildDefinitionsHtml,
  escapeHtml,
  renderCardPreviewHtml,
} from '../src/lib/cardTemplate';
import type { VocabEntry } from '../src/types';

describe('cardTemplate', () => {
  it('escapes HTML special characters to prevent XSS in card fields', () => {
    const escaped = escapeHtml('<script>alert("xss")</script> & \'quotes\'');
    expect(escaped).toBe('&lt;script&gt;alert(&quot;xss&quot;)&lt;/script&gt; &amp; &#39;quotes&#39;');
  });

  it('builds POS pill badges, numbered definitions, and usage examples', () => {
    const html = buildDefinitionsHtml([
      {
        partOfSpeech: 'adjective',
        definitions: ['Relating to money.', 'Involving financial matters.'],
        example: 'Pecuniary concerns weighed on the household.',
      },
    ]);

    expect(html).toContain('class="vta-pos vta-pos--adjective"');
    expect(html).toContain('<ol class="vta-defs">');
    expect(html).toContain('<li>Relating to money.</li>');
    expect(html).toContain('<blockquote class="vta-example">');
  });

  it('includes full .nightMode CSS support', () => {
    expect(ANKI_CARD_CSS).toContain('.nightMode');
    expect(ANKI_CARD_CSS).toContain('.vta-headword');
    expect(ANKI_CARD_CSS).toContain('.vta-ipa');
  });

  it('renders front and back card previews with nightMode toggle', () => {
    const sample: VocabEntry = {
      id: '1',
      word: 'sardonic',
      ipa: '/sɑːrˈdɒn.ɪk/',
      senses: [
        {
          partOfSpeech: 'adjective',
          definitions: ['Grimly mocking or cynical.'],
          example: 'A sardonic smile.',
        },
      ],
      tags: [],
      source: 'local',
      status: 'ready',
      selected: true,
    };

    const frontHtml = renderCardPreviewHtml(sample, 'front', false, 'Oscar Wilde');
    expect(frontHtml).toContain('sardonic');
    expect(frontHtml).toContain('/sɑːrˈdɒn.ɪk/');
    expect(frontHtml).not.toContain('Grimly mocking or cynical.');

    const backNightHtml = renderCardPreviewHtml(sample, 'back', true, 'Oscar Wilde');
    expect(backNightHtml).toContain('nightMode');
    expect(backNightHtml).toContain('Grimly mocking or cynical.');
    expect(backNightHtml).toContain('Oscar Wilde');
  });
});
