import type { SenseGroup, VocabEntry } from '../types';

export function escapeHtml(input: string): string {
  return input
    .replace(/&/g, '&amp;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;')
    .replace(/"/g, '&quot;')
    .replace(/'/g, '&#39;');
}

export function normalizePosClass(pos: string): string {
  const cleaned = pos.trim().toLowerCase();
  if (cleaned.startsWith('noun')) return 'noun';
  if (cleaned.startsWith('verb')) return 'verb';
  if (cleaned.startsWith('adj')) return 'adjective';
  if (cleaned.startsWith('adv')) return 'adverb';
  if (cleaned.startsWith('prep')) return 'preposition';
  if (cleaned.startsWith('conj')) return 'conjunction';
  if (cleaned.startsWith('interj')) return 'interjection';
  return 'other';
}

export function buildDefinitionsHtml(senses: SenseGroup[]): string {
  const blocks: string[] = [];

  for (const sense of senses) {
    const cleanDefs = sense.definitions.map((d) => d.trim()).filter(Boolean);
    const cleanExample = sense.example.trim();
    if (cleanDefs.length === 0 && !cleanExample) continue;

    const posLabel = sense.partOfSpeech.trim() || 'word';
    const posClass = normalizePosClass(posLabel);

    const defsHtml =
      cleanDefs.length > 0
        ? `<ol class="vta-defs">${cleanDefs
            .map((def) => `<li>${escapeHtml(def)}</li>`)
            .join('')}</ol>`
        : '';

    const exampleHtml = cleanExample
      ? `<blockquote class="vta-example">${escapeHtml(cleanExample)}</blockquote>`
      : '';

    blocks.push(
      `<section class="vta-sense">` +
        `<span class="vta-pos vta-pos--${posClass}">${escapeHtml(posLabel)}</span>` +
        defsHtml +
        exampleHtml +
        `</section>`
    );
  }

  return blocks.join('');
}

export const ANKI_FRONT_TEMPLATE = `<div class="vta-card vta-front">
  {{#SourceDeck}}<div class="vta-deck-kicker">{{SourceDeck}}</div>{{/SourceDeck}}
  <h1 class="vta-headword">{{Word}}</h1>
  {{#IPA}}<div class="vta-ipa">{{IPA}}</div>{{/IPA}}
</div>`;

export const ANKI_BACK_TEMPLATE = `<div class="vta-card vta-back">
  <div class="vta-header">
    {{#SourceDeck}}<div class="vta-deck-kicker">{{SourceDeck}}</div>{{/SourceDeck}}
    <h1 class="vta-headword">{{Word}}</h1>
    {{#IPA}}<div class="vta-ipa">{{IPA}}</div>{{/IPA}}
  </div>
  <hr id="answer" class="vta-divider" />
  <div class="vta-body">
    {{DefinitionsHTML}}
  </div>
</div>`;

export const ANKI_CARD_CSS = `
.card {
  font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", "Inter", Roboto, Helvetica, Arial, sans-serif;
  font-size: 16px;
  line-height: 1.6;
  color: #1c1917;
  background-color: #faf8f5;
  margin: 0;
  padding: 28px 20px;
  -webkit-font-smoothing: antialiased;
}

.vta-card {
  max-width: 560px;
  margin: 0 auto;
  background: #ffffff;
  border: 1px solid #e7e2da;
  border-radius: 14px;
  padding: 32px 28px;
  box-shadow: 0 6px 24px rgba(28, 25, 23, 0.05);
}

.vta-front {
  text-align: center;
  padding: 52px 28px;
}

.vta-header {
  text-align: center;
}

.vta-deck-kicker {
  font-size: 11px;
  font-weight: 600;
  letter-spacing: 0.1em;
  text-transform: uppercase;
  color: #78716c;
  margin-bottom: 10px;
}

.vta-headword {
  font-family: "Iowan Old Style", "Palatino Linotype", Palatino, Georgia, "Times New Roman", serif;
  font-size: 2.35rem;
  font-weight: 600;
  letter-spacing: -0.02em;
  line-height: 1.15;
  margin: 0;
  color: #1c1917;
}

.vta-ipa {
  margin-top: 8px;
  font-family: "SFMono-Regular", Consolas, "Liberation Mono", Menlo, monospace;
  font-size: 0.98rem;
  color: #57534e;
  letter-spacing: 0.01em;
}

.vta-divider {
  border: 0;
  height: 1px;
  background: linear-gradient(90deg, transparent, #d6d0c4 20%, #d6d0c4 80%, transparent);
  margin: 22px 0;
}

.vta-body {
  text-align: left;
}

.vta-sense + .vta-sense {
  margin-top: 20px;
  padding-top: 16px;
  border-top: 1px dashed #e7e2da;
}

.vta-pos {
  display: inline-block;
  padding: 2px 10px;
  border-radius: 999px;
  font-size: 11px;
  font-weight: 700;
  letter-spacing: 0.07em;
  text-transform: uppercase;
  margin-bottom: 10px;
  border: 1px solid transparent;
}

.vta-pos--noun { background: #e8effa; color: #1e4273; border-color: #c7d8f2; }
.vta-pos--verb { background: #e6f4ec; color: #1b5e3a; border-color: #bfe3ce; }
.vta-pos--adjective { background: #f3eaf8; color: #5b2d73; border-color: #dfc8eb; }
.vta-pos--adverb { background: #fdf1e3; color: #7c4414; border-color: #f4d6b5; }
.vta-pos--preposition,
.vta-pos--conjunction,
.vta-pos--interjection,
.vta-pos--other { background: #efede9; color: #44403c; border-color: #dcd7ce; }

.vta-defs {
  margin: 4px 0 0 0;
  padding-left: 20px;
  color: #292524;
}

.vta-defs li {
  margin-bottom: 6px;
  padding-left: 4px;
}

.vta-defs li::marker {
  color: #78716c;
  font-weight: 600;
}

.vta-example {
  margin: 12px 0 0 0;
  padding: 8px 14px;
  border-left: 3px solid #2c4a7c;
  background: #f6f4ef;
  border-radius: 0 8px 8px 0;
  font-family: "Iowan Old Style", Georgia, serif;
  font-style: italic;
  font-size: 0.96rem;
  color: #44403c;
}

/* Full Anki Night Mode Support */
.nightMode.card,
.nightMode .card,
.night_mode.card,
.night_mode .card,
.vta-anki-scope.nightMode {
  color: #e7e5e4;
  background-color: #141413;
}

.nightMode .vta-card,
.night_mode .vta-card {
  background: #1d1c1a;
  border-color: #302e2a;
  box-shadow: 0 10px 30px rgba(0, 0, 0, 0.45);
}

.nightMode .vta-deck-kicker,
.night_mode .vta-deck-kicker {
  color: #a8a29e;
}

.nightMode .vta-headword,
.night_mode .vta-headword {
  color: #f5f3ef;
}

.nightMode .vta-ipa,
.night_mode .vta-ipa {
  color: #b8b2a8;
}

.nightMode .vta-divider,
.night_mode .vta-divider {
  background: linear-gradient(90deg, transparent, #383530 20%, #383530 80%, transparent);
}

.nightMode .vta-sense + .vta-sense,
.night_mode .vta-sense + .vta-sense {
  border-top-color: #32302c;
}

.nightMode .vta-pos--noun,
.night_mode .vta-pos--noun { background: #1e2d44; color: #9ec0f5; border-color: #2f4669; }
.nightMode .vta-pos--verb,
.night_mode .vta-pos--verb { background: #183226; color: #8ad6ab; border-color: #26513c; }
.nightMode .vta-pos--adjective,
.night_mode .vta-pos--adjective { background: #2e2038; color: #d5aee8; border-color: #4a335c; }
.nightMode .vta-pos--adverb,
.night_mode .vta-pos--adverb { background: #382716; color: #f0be88; border-color: #593e22; }
.nightMode .vta-pos--preposition,
.nightMode .vta-pos--conjunction,
.nightMode .vta-pos--interjection,
.nightMode .vta-pos--other,
.night_mode .vta-pos--preposition,
.night_mode .vta-pos--conjunction,
.night_mode .vta-pos--interjection,
.night_mode .vta-pos--other { background: #292724; color: #d6d3cd; border-color: #403d38; }

.nightMode .vta-defs,
.night_mode .vta-defs {
  color: #e7e5e4;
}

.nightMode .vta-defs li::marker,
.night_mode .vta-defs li::marker {
  color: #a8a29e;
}

.nightMode .vta-example,
.night_mode .vta-example {
  border-left-color: #7ea6e0;
  background: #252320;
  color: #d6d3cd;
}
`.trim();

/**
 * Render an accurate preview of the Anki card front or back for the browser preview modal.
 */
export function renderCardPreviewHtml(
  entry: VocabEntry,
  side: 'front' | 'back',
  nightMode: boolean,
  deckLabel = ''
): string {
  const safeWord = escapeHtml(entry.word.trim() || 'Untitled');
  const safeIpa = entry.ipa.trim() ? `<div class="vta-ipa">${escapeHtml(entry.ipa.trim())}</div>` : '';
  const safeDeck = deckLabel.trim()
    ? `<div class="vta-deck-kicker">${escapeHtml(deckLabel.trim())}</div>`
    : '';
  const defsHtml =
    buildDefinitionsHtml(entry.senses) ||
    `<p class="vta-defs">No definitions added yet.</p>`;

  const inner =
    side === 'front'
      ? `<div class="vta-card vta-front">
          ${safeDeck}
          <h1 class="vta-headword">${safeWord}</h1>
          ${safeIpa}
        </div>`
      : `<div class="vta-card vta-back">
          <div class="vta-header">
            ${safeDeck}
            <h1 class="vta-headword">${safeWord}</h1>
            ${safeIpa}
          </div>
          <hr id="answer" class="vta-divider" />
          <div class="vta-body">${defsHtml}</div>
        </div>`;

  return `<div class="vta-anki-scope card ${nightMode ? 'nightMode' : ''}">${inner}</div>`;
}
