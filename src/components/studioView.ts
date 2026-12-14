import type { LookupProgress, VocabEntry } from '../types';
import { downloadApkg, isExportableEntry } from '../lib/ankiExporter';
import { escapeHtml } from '../lib/cardTemplate';
import { createEntryId, lookupSingleWord, lookupWords } from '../lib/dictionary';
import { parseWordInput } from '../lib/wordParser';

type RowFilter = 'all' | 'local' | 'api' | 'missing';

const COMMON_POS = [
  'noun',
  'verb',
  'adjective',
  'adverb',
  'preposition',
  'conjunction',
  'interjection',
  'phrase',
];

const SAMPLE_LITERARY =
  'pecuniary, lugubrious, ephemeral, sardonic, equivocate, fastidious, ubiquitous, verisimilitude';
const SAMPLE_ACADEMIC =
  'corroborate, disparate, mitigate, pragmatic, nuance, scrutinize, vindicate, cogent';

export interface StudioController {
  setDeckAndEntries(deckName: string, entries: VocabEntry[], replace?: boolean): void;
  appendWordsAndLookup(words: string[], suggestedDeckName?: string): Promise<void>;
  refresh(): void;
}

export interface StudioCallbacks {
  onPreview(entries: VocabEntry[], index: number, deckName: string): void;
  onToast(message: string, variant?: 'info' | 'error'): void;
}

export function createStudioView(
  container: HTMLElement,
  callbacks: StudioCallbacks
): StudioController {
  let rawInput = '';
  let deckName = 'Vocab-to-Anki::Custom Deck';
  let entries: VocabEntry[] = [];
  let activeFilter: RowFilter = 'all';
  let isLookingUp = false;
  let isExporting = false;
  let progress: LookupProgress | null = null;
  let lookupAbort: AbortController | null = null;

  function getFilteredEntries(): VocabEntry[] {
    switch (activeFilter) {
      case 'local':
        return entries.filter((e) => e.source === 'local' && e.status === 'ready');
      case 'api':
        return entries.filter((e) => e.source === 'api' && e.status === 'ready');
      case 'missing':
        return entries.filter((e) => e.status === 'missing' || !isExportableEntry({ ...e, selected: true }));
      default:
        return entries;
    }
  }

  function renderPosOptions(currentPos: string): string {
    const normalized = currentPos.trim().toLowerCase() || 'noun';
    const options = COMMON_POS.includes(normalized)
      ? COMMON_POS
      : [normalized, ...COMMON_POS];
    return options
      .map(
        (pos) =>
          `<option value="${escapeHtml(pos)}" ${pos === normalized ? 'selected' : ''}>${escapeHtml(
            pos
          )}</option>`
      )
      .join('');
  }

  function renderSourceBadge(entry: VocabEntry): string {
    if (entry.status === 'missing') {
      return `<span class="source-badge source-badge--missing" title="${escapeHtml(
        entry.errorMessage ?? 'Needs edit'
      )}">Needs edit</span>`;
    }
    switch (entry.source) {
      case 'local':
        return `<span class="source-badge source-badge--local">Local Dict</span>`;
      case 'api':
        return `<span class="source-badge source-badge--api">FreeDict API</span>`;
      case 'pack':
        return `<span class="source-badge source-badge--pack">Starter Pack</span>`;
      default:
        return `<span class="source-badge source-badge--manual">Manual</span>`;
    }
  }

  function renderRow(entry: VocabEntry): string {
    const sensesHtml = entry.senses
      .map((sense, senseIdx) => {
        const defsHtml = sense.definitions
          .map(
            (def, defIdx) => `
            <div class="def-item-edit">
              <span class="def-num">${defIdx + 1}.</span>
              <input
                type="text"
                class="def-input"
                value="${escapeHtml(def)}"
                placeholder="Enter concise definition…"
                aria-label="Definition ${defIdx + 1}"
                data-edit="def"
                data-entry-id="${escapeHtml(entry.id)}"
                data-sense-idx="${senseIdx}"
                data-def-idx="${defIdx}"
              />
              <button
                type="button"
                class="btn btn-sm btn-danger-ghost"
                title="Prune this definition"
                aria-label="Prune definition ${defIdx + 1}"
                data-action="remove-def"
                data-entry-id="${escapeHtml(entry.id)}"
                data-sense-idx="${senseIdx}"
                data-def-idx="${defIdx}"
              >
                ×
              </button>
            </div>
          `
          )
          .join('');

        return `
          <div class="sense-editor">
            <div class="sense-header">
              <select
                class="pos-select"
                aria-label="Part of speech"
                data-edit="pos"
                data-entry-id="${escapeHtml(entry.id)}"
                data-sense-idx="${senseIdx}"
              >
                ${renderPosOptions(sense.partOfSpeech)}
              </select>
              <div class="toolbar-group">
                <button
                  type="button"
                  class="btn btn-sm btn-ghost"
                  data-action="add-def"
                  data-entry-id="${escapeHtml(entry.id)}"
                  data-sense-idx="${senseIdx}"
                >
                  + Definition
                </button>
                ${
                  entry.senses.length > 1
                    ? `<button
                        type="button"
                        class="btn btn-sm btn-danger-ghost"
                        data-action="remove-sense"
                        data-entry-id="${escapeHtml(entry.id)}"
                        data-sense-idx="${senseIdx}"
                      >
                        Remove POS
                      </button>`
                    : ''
                }
              </div>
            </div>
            <div class="def-list-edit">${defsHtml}</div>
            <div class="example-row">
              <span class="example-label">Example</span>
              <input
                type="text"
                class="example-input"
                value="${escapeHtml(sense.example)}"
                placeholder="Optional usage sentence…"
                aria-label="Usage example"
                data-edit="example"
                data-entry-id="${escapeHtml(entry.id)}"
                data-sense-idx="${senseIdx}"
              />
            </div>
          </div>
        `;
      })
      .join('');

    return `
      <tr class="vocab-row ${entry.status === 'missing' ? 'is-missing' : ''}" data-row-id="${escapeHtml(entry.id)}">
        <td class="col-check">
          <input
            type="checkbox"
            ${entry.selected ? 'checked' : ''}
            aria-label="Include ${escapeHtml(entry.word)} in export"
            data-edit="selected"
            data-entry-id="${escapeHtml(entry.id)}"
          />
        </td>
        <td class="col-word">
          <input
            type="text"
            class="word-input-inline"
            value="${escapeHtml(entry.word)}"
            placeholder="Headword"
            aria-label="Headword"
            data-edit="word"
            data-entry-id="${escapeHtml(entry.id)}"
          />
          <input
            type="text"
            class="ipa-input-inline"
            value="${escapeHtml(entry.ipa)}"
            placeholder="/IPA/"
            aria-label="IPA pronunciation"
            data-edit="ipa"
            data-entry-id="${escapeHtml(entry.id)}"
          />
          <div>${renderSourceBadge(entry)}</div>
          ${
            entry.status === 'missing' && entry.errorMessage
              ? `<div class="muted-meta" style="margin-top:4px">${escapeHtml(entry.errorMessage)}</div>`
              : ''
          }
        </td>
        <td class="col-senses">
          ${sensesHtml}
          <div class="sense-footer-actions">
            <button
              type="button"
              class="btn btn-sm btn-ghost"
              data-action="add-sense"
              data-entry-id="${escapeHtml(entry.id)}"
            >
              + Add Part of Speech
            </button>
          </div>
        </td>
        <td class="col-actions">
          <div style="display:flex;flex-direction:column;gap:6px;align-items:stretch">
            <button
              type="button"
              class="btn btn-sm"
              data-action="preview-row"
              data-entry-id="${escapeHtml(entry.id)}"
            >
              Preview
            </button>
            ${
              entry.status === 'missing'
                ? `<button
                    type="button"
                    class="btn btn-sm"
                    data-action="retry-row"
                    data-entry-id="${escapeHtml(entry.id)}"
                  >
                    Retry API
                  </button>`
                : ''
            }
            <button
              type="button"
              class="btn btn-sm btn-danger-ghost"
              data-action="delete-row"
              data-entry-id="${escapeHtml(entry.id)}"
            >
              Delete
            </button>
          </div>
        </td>
      </tr>
    `;
  }

  function render(): void {
    const parsedPreview = parseWordInput(rawInput);
    const filtered = getFilteredEntries();
    const readyExportCount = entries.filter(isExportableEntry).length;
    const localCount = entries.filter((e) => e.source === 'local' && e.status === 'ready').length;
    const apiCount = entries.filter((e) => e.source === 'api' && e.status === 'ready').length;
    const missingCount = entries.filter(
      (e) => e.status === 'missing' || !isExportableEntry({ ...e, selected: true })
    ).length;

    const progressPct =
      progress && progress.total > 0
        ? Math.round((progress.completed / progress.total) * 100)
        : 0;

    container.innerHTML = `
      <div class="panel-card">
        <h2 class="section-heading">1. Paste Vocabulary List</h2>
        <p class="section-lead">
          Enter comma- or newline-separated words. Local dictionary is checked instantaneously first;
          <code>freedictionaryapi.com</code> is queried only on cache misses.
        </p>

        <textarea
          id="studio-word-input"
          class="word-textarea"
          placeholder="Example: pecuniary, lugubrious, ephemeral, sardonic, equivocate..."
          aria-label="Vocabulary word list"
        >${escapeHtml(rawInput)}</textarea>

        <div class="input-toolbar">
          <div class="toolbar-group">
            <button
              type="button"
              class="btn btn-primary"
              data-action="lookup"
              ${isLookingUp || parsedPreview.length === 0 ? 'disabled' : ''}
            >
              ${isLookingUp ? 'Looking up…' : `Look Up Words (${parsedPreview.length})`}
            </button>
            <button type="button" class="btn" data-action="add-blank">
              + Add Custom Word
            </button>
            ${
              rawInput
                ? `<button type="button" class="btn btn-ghost" data-action="clear-input">Clear Input</button>`
                : ''
            }
          </div>

          <div class="toolbar-group">
            <span class="muted-meta">Try sample:</span>
            <button type="button" class="btn btn-sm" data-action="sample-literary">Literary 8</button>
            <button type="button" class="btn btn-sm" data-action="sample-academic">Academic 8</button>
          </div>
        </div>

        ${
          progress
            ? `
          <div class="progress-banner">
            <div style="flex:1 1 280px">
              <strong>${
                isLookingUp
                  ? `Resolving (${progress.completed}/${progress.total})…`
                  : `Lookup complete (${progress.completed}/${progress.total})`
              }</strong>
              <span class="muted-meta" style="margin-left:8px">
                Local hits: ${progress.localHits} · API fallback: ${progress.apiHits} · Needs edit: ${progress.missing}
              </span>
              <div class="progress-track">
                <div class="progress-fill" style="width:${progressPct}%"></div>
              </div>
            </div>
            ${
              isLookingUp
                ? `<button type="button" class="btn btn-sm" data-action="cancel-lookup">Cancel</button>`
                : ''
            }
          </div>
        `
            : ''
        }
      </div>

      <div class="panel-card">
        <div class="export-bar">
          <div class="deck-field">
            <label for="studio-deck-name" class="field-label">Anki Deck Name (supports Subdecks via ::)</label>
            <input
              id="studio-deck-name"
              type="text"
              class="text-input"
              value="${escapeHtml(deckName)}"
              placeholder="Vocab-to-Anki::Literary"
            />
          </div>

          <div class="toolbar-group">
            <button
              type="button"
              class="btn"
              data-action="preview-first"
              ${entries.length === 0 ? 'disabled' : ''}
            >
              Preview Anki Card
            </button>
            <button
              type="button"
              class="btn btn-primary"
              data-action="export-apkg"
              ${isExporting || readyExportCount === 0 ? 'disabled' : ''}
            >
              ${isExporting ? 'Compiling .apkg…' : `Export .apkg (${readyExportCount} cards)`}
            </button>
          </div>
        </div>

        <div class="filter-bar">
          <div class="pill-group" role="group" aria-label="Filter vocabulary rows">
            <button type="button" class="pill-btn ${activeFilter === 'all' ? 'is-active' : ''}" data-filter="all">
              All (${entries.length})
            </button>
            <button type="button" class="pill-btn ${activeFilter === 'local' ? 'is-active' : ''}" data-filter="local">
              Local (${localCount})
            </button>
            <button type="button" class="pill-btn ${activeFilter === 'api' ? 'is-active' : ''}" data-filter="api">
              API (${apiCount})
            </button>
            <button type="button" class="pill-btn ${activeFilter === 'missing' ? 'is-active' : ''}" data-filter="missing">
              Needs Edit (${missingCount})
            </button>
          </div>

          <div class="toolbar-group">
            <button type="button" class="btn btn-sm btn-ghost" data-action="select-all" ${entries.length === 0 ? 'disabled' : ''}>
              Select All
            </button>
            <button type="button" class="btn btn-sm btn-ghost" data-action="select-none" ${entries.length === 0 ? 'disabled' : ''}>
              Select None
            </button>
            ${
              missingCount > 0
                ? `<button type="button" class="btn btn-sm btn-danger-ghost" data-action="prune-missing">
                    Remove Incomplete (${missingCount})
                  </button>`
                : ''
            }
            ${
              entries.length > 0
                ? `<button type="button" class="btn btn-sm btn-danger-ghost" data-action="clear-rows">
                    Clear Table
                  </button>`
                : ''
            }
          </div>
        </div>

        ${
          filtered.length === 0
            ? `
          <div class="empty-state">
            <h3>${entries.length === 0 ? 'Your Studio Table Is Empty' : 'No Rows Match This Filter'}</h3>
            <p>
              ${
                entries.length === 0
                  ? 'Paste words above and click Look Up Words, or load a curated deck from the Starter Packs tab.'
                  : 'Switch filter pills above to inspect all entries.'
              }
            </p>
          </div>
        `
            : `
          <div class="table-wrap">
            <table class="vocab-table">
              <thead>
                <tr>
                  <th class="col-check">Use</th>
                  <th class="col-word">Word &amp; IPA</th>
                  <th class="col-senses">Editable Senses, Definitions &amp; Examples</th>
                  <th class="col-actions">Actions</th>
                </tr>
              </thead>
              <tbody>
                ${filtered.map(renderRow).join('')}
              </tbody>
            </table>
          </div>
        `
        }
      </div>
    `;
  }

  function findEntry(entryId: string | undefined): VocabEntry | undefined {
    if (!entryId) return undefined;
    return entries.find((e) => e.id === entryId);
  }

  async function runLookupForWords(words: string[], mergeExisting = true): Promise<void> {
    if (words.length === 0 || isLookingUp) return;

    lookupAbort?.abort();
    lookupAbort = new AbortController();
    isLookingUp = true;
    progress = {
      completed: 0,
      total: words.length,
      localHits: 0,
      apiHits: 0,
      missing: 0,
      currentWord: words[0],
    };
    render();

    try {
      const resolved = await lookupWords(
        words,
        (next) => {
          progress = next;
          render();
        },
        { signal: lookupAbort.signal }
      );

      if (mergeExisting) {
        const byWord = new Map<string, VocabEntry>();
        for (const existing of entries) {
          byWord.set(existing.word.toLowerCase(), existing);
        }
        for (const item of resolved) {
          const key = item.word.toLowerCase();
          if (!byWord.has(key) || byWord.get(key)?.status === 'missing') {
            byWord.set(key, item);
          }
        }
        entries = Array.from(byWord.values());
      } else {
        entries = resolved;
      }

      callbacks.onToast(
        `Resolved ${resolved.length} word${resolved.length === 1 ? '' : 's'} (${
          progress?.localHits ?? 0
        } local, ${progress?.apiHits ?? 0} API).`
      );
    } catch (err) {
      if (!(err instanceof DOMException && err.name === 'AbortError')) {
        callbacks.onToast('Lookup interrupted due to an unexpected error.', 'error');
      } else {
        callbacks.onToast('Lookup canceled.');
      }
    } finally {
      isLookingUp = false;
      lookupAbort = null;
      render();
    }
  }

  // Live input bindings without losing focus during typing
  container.addEventListener('input', (event) => {
    const target = event.target as HTMLElement;
    if (target.id === 'studio-word-input') {
      rawInput = (target as HTMLTextAreaElement).value;
      const lookupBtn = container.querySelector<HTMLButtonElement>('[data-action="lookup"]');
      const count = parseWordInput(rawInput).length;
      if (lookupBtn) {
        lookupBtn.textContent = isLookingUp ? 'Looking up…' : `Look Up Words (${count})`;
        lookupBtn.disabled = isLookingUp || count === 0;
      }
      return;
    }

    if (target.id === 'studio-deck-name') {
      deckName = (target as HTMLInputElement).value;
      return;
    }

    const editField = target.dataset.edit;
    if (!editField) return;

    const entry = findEntry(target.dataset.entryId);
    if (!entry) return;

    if (editField === 'word') {
      entry.word = (target as HTMLInputElement).value;
    } else if (editField === 'ipa') {
      entry.ipa = (target as HTMLInputElement).value;
    } else if (editField === 'example') {
      const sIdx = Number(target.dataset.senseIdx);
      if (entry.senses[sIdx]) {
        entry.senses[sIdx].example = (target as HTMLInputElement).value;
      }
    } else if (editField === 'def') {
      const sIdx = Number(target.dataset.senseIdx);
      const dIdx = Number(target.dataset.defIdx);
      if (entry.senses[sIdx]) {
        entry.senses[sIdx].definitions[dIdx] = (target as HTMLInputElement).value;
        if (entry.status === 'missing' && (target as HTMLInputElement).value.trim()) {
          entry.status = 'ready';
          entry.errorMessage = undefined;
        }
      }
    }
  });

  container.addEventListener('change', (event) => {
    const target = event.target as HTMLElement;
    const editField = target.dataset.edit;
    if (!editField) return;
    const entry = findEntry(target.dataset.entryId);
    if (!entry) return;

    if (editField === 'selected') {
      entry.selected = (target as HTMLInputElement).checked;
      render();
    } else if (editField === 'pos') {
      const sIdx = Number(target.dataset.senseIdx);
      if (entry.senses[sIdx]) {
        entry.senses[sIdx].partOfSpeech = (target as HTMLSelectElement).value;
      }
    }
  });

  container.addEventListener('click', async (event) => {
    const target = event.target as HTMLElement;

    const filterBtn = target.closest<HTMLElement>('[data-filter]');
    if (filterBtn?.dataset.filter) {
      activeFilter = filterBtn.dataset.filter as RowFilter;
      render();
      return;
    }

    const actionEl = target.closest<HTMLElement>('[data-action]');
    if (!actionEl) return;
    const action = actionEl.dataset.action;

    switch (action) {
      case 'sample-literary':
        rawInput = SAMPLE_LITERARY;
        render();
        break;
      case 'sample-academic':
        rawInput = SAMPLE_ACADEMIC;
        render();
        break;
      case 'clear-input':
        rawInput = '';
        render();
        break;
      case 'lookup':
        await runLookupForWords(parseWordInput(rawInput), true);
        break;
      case 'cancel-lookup':
        lookupAbort?.abort();
        break;
      case 'add-blank':
        entries.unshift({
          id: createEntryId('custom'),
          word: '',
          ipa: '',
          senses: [{ partOfSpeech: 'noun', definitions: [''], example: '' }],
          tags: ['custom'],
          source: 'manual',
          status: 'ready',
          selected: true,
        });
        activeFilter = 'all';
        render();
        break;
      case 'select-all':
        entries.forEach((e) => {
          e.selected = true;
        });
        render();
        break;
      case 'select-none':
        entries.forEach((e) => {
          e.selected = false;
        });
        render();
        break;
      case 'prune-missing':
        entries = entries.filter(
          (e) => e.status !== 'missing' && isExportableEntry({ ...e, selected: true })
        );
        render();
        break;
      case 'clear-rows':
        entries = [];
        progress = null;
        render();
        break;
      case 'delete-row': {
        const id = actionEl.dataset.entryId;
        entries = entries.filter((e) => e.id !== id);
        render();
        break;
      }
      case 'retry-row': {
        const entry = findEntry(actionEl.dataset.entryId);
        if (!entry || !entry.word.trim()) return;
        actionEl.textContent = 'Retrying…';
        (actionEl as HTMLButtonElement).disabled = true;
        const fresh = await lookupSingleWord(entry.word, { skipLocal: true });
        fresh.id = entry.id;
        entries = entries.map((e) => (e.id === entry.id ? fresh : e));
        render();
        break;
      }
      case 'add-def': {
        const entry = findEntry(actionEl.dataset.entryId);
        const sIdx = Number(actionEl.dataset.senseIdx);
        if (entry?.senses[sIdx]) {
          entry.senses[sIdx].definitions.push('');
          render();
        }
        break;
      }
      case 'remove-def': {
        const entry = findEntry(actionEl.dataset.entryId);
        const sIdx = Number(actionEl.dataset.senseIdx);
        const dIdx = Number(actionEl.dataset.defIdx);
        const sense = entry?.senses[sIdx];
        if (!sense) return;
        if (sense.definitions.length > 1) {
          sense.definitions.splice(dIdx, 1);
        } else {
          sense.definitions[0] = '';
        }
        render();
        break;
      }
      case 'add-sense': {
        const entry = findEntry(actionEl.dataset.entryId);
        if (entry) {
          entry.senses.push({ partOfSpeech: 'verb', definitions: [''], example: '' });
          render();
        }
        break;
      }
      case 'remove-sense': {
        const entry = findEntry(actionEl.dataset.entryId);
        const sIdx = Number(actionEl.dataset.senseIdx);
        if (entry && entry.senses.length > 1) {
          entry.senses.splice(sIdx, 1);
          render();
        }
        break;
      }
      case 'preview-row': {
        const id = actionEl.dataset.entryId;
        const idx = entries.findIndex((e) => e.id === id);
        if (idx >= 0) {
          callbacks.onPreview(entries, idx, deckName);
        }
        break;
      }
      case 'preview-first':
        if (entries.length > 0) {
          callbacks.onPreview(entries, 0, deckName);
        }
        break;
      case 'export-apkg': {
        if (isExporting) return;
        isExporting = true;
        render();
        try {
          const { count, filename } = await downloadApkg(entries, deckName);
          callbacks.onToast(`Exported ${count} cards to ${filename}`);
        } catch (err) {
          const msg = err instanceof Error ? err.message : 'Failed to compile .apkg deck';
          callbacks.onToast(msg, 'error');
        } finally {
          isExporting = false;
          render();
        }
        break;
      }
    }
  });

  render();

  return {
    setDeckAndEntries(newDeckName: string, nextEntries: VocabEntry[], replace = true): void {
      deckName = newDeckName;
      entries = replace ? nextEntries : [...entries, ...nextEntries];
      activeFilter = 'all';
      progress = null;
      render();
    },
    async appendWordsAndLookup(words: string[], suggestedDeckName?: string): Promise<void> {
      if (suggestedDeckName) {
        deckName = suggestedDeckName;
      }
      const existingRaw = parseWordInput(rawInput);
      const mergedWords = Array.from(new Set([...existingRaw, ...words]));
      rawInput = mergedWords.join(', ');
      render();
      await runLookupForWords(words, true);
    },
    refresh(): void {
      render();
    },
  };
}
