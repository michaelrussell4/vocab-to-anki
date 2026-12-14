import type { StarterPackMeta, VocabEntry } from '../types';
import { downloadApkg } from '../lib/ankiExporter';
import { escapeHtml } from '../lib/cardTemplate';
import { fetchStarterPack, fetchStarterPackIndex, packToVocabEntries } from '../lib/dataLoader';

export interface PacksCallbacks {
  onLoadIntoStudio(deckName: string, entries: VocabEntry[]): void;
  onToast(message: string, variant?: 'info' | 'error'): void;
}

export function createPacksView(container: HTMLElement, callbacks: PacksCallbacks): void {
  let packs: StarterPackMeta[] = [];
  let filter: 'all' | 'author' | 'grade' | 'mini' = 'all';
  let loading = true;
  let errorMsg = '';
  let busyPackId: string | null = null;

  function render(): void {
    if (loading) {
      container.innerHTML = `<div class="panel-card"><p class="muted-meta">Loading curated starter packs…</p></div>`;
      return;
    }

    if (errorMsg) {
      container.innerHTML = `<div class="panel-card"><p>${escapeHtml(errorMsg)}</p></div>`;
      return;
    }

    const visiblePacks =
      filter === 'all'
        ? packs
        : filter === 'mini'
          ? packs.filter((pack) => pack.size === 'mini' || pack.category === 'mini')
          : packs.filter((pack) => pack.category === filter);

    const quickCount = packs.filter((p) => p.size === 'mini' || p.category === 'mini').length;

    container.innerHTML = `
      <div class="panel-card">
        <div class="filter-bar" style="margin-bottom:4px">
          <div>
            <h2 class="section-heading">Literary &amp; Grade-Level Starter Packs</h2>
            <p class="section-lead" style="margin-bottom:0">
              Download any curated deck directly as an Anki <code>.apkg</code> file or load it into the Studio editor to customize definitions.
            </p>
          </div>
          <div class="pill-group" role="group" aria-label="Filter starter packs">
            <button type="button" class="pill-btn ${filter === 'all' ? 'is-active' : ''}" data-pack-filter="all">
              All (${packs.length})
            </button>
            <button type="button" class="pill-btn ${filter === 'author' ? 'is-active' : ''}" data-pack-filter="author">
              Classic Authors
            </button>
            <button type="button" class="pill-btn ${filter === 'grade' ? 'is-active' : ''}" data-pack-filter="grade">
              Grades 5–12
            </button>
            <button type="button" class="pill-btn ${filter === 'mini' ? 'is-active' : ''}" data-pack-filter="mini">
              Quick Packs (${quickCount})
            </button>
          </div>
        </div>
      </div>

      <div class="packs-grid">
        ${visiblePacks
          .map((pack) => {
            const isBusy = busyPackId === pack.id;
            const categoryLabel =
              pack.category === 'author'
                ? 'Literary Author'
                : pack.category === 'grade'
                  ? 'Grade Level'
                  : 'Thematic Sprint';
            const sizeBadge = pack.size === 'mini' ? ' · Quick Pack' : '';
            return `
              <article class="pack-card" style="--pack-accent:${escapeHtml(pack.accent)}">
                <div>
                  <div class="pack-meta-row">
                    <span class="pack-tag">${categoryLabel}</span>
                    <span class="pack-count">${pack.wordCount} cards${sizeBadge}</span>
                  </div>
                  <h3 class="pack-title">${escapeHtml(pack.title)}</h3>
                  <p class="pack-subtitle">${escapeHtml(pack.subtitle)}</p>
                  <p class="pack-desc">${escapeHtml(pack.description)}</p>
                  <div class="pack-samples" aria-label="Sample words">
                    ${pack.sampleWords
                      .map((w) => `<span class="word-chip">${escapeHtml(w)}</span>`)
                      .join('')}
                  </div>
                </div>

                <div class="pack-actions">
                  <button
                    type="button"
                    class="btn btn-primary"
                    data-pack-action="download"
                    data-pack-id="${escapeHtml(pack.id)}"
                    ${isBusy ? 'disabled' : ''}
                  >
                    ${isBusy ? 'Compiling…' : 'Download .apkg'}
                  </button>
                  <button
                    type="button"
                    class="btn"
                    data-pack-action="load"
                    data-pack-id="${escapeHtml(pack.id)}"
                    ${isBusy ? 'disabled' : ''}
                  >
                    Load in Editor
                  </button>
                </div>
              </article>
            `;
          })
          .join('')}
      </div>
    `;
  }

  container.addEventListener('click', async (event) => {
    const target = event.target as HTMLElement;

    const filterBtn = target.closest<HTMLElement>('[data-pack-filter]');
    if (filterBtn?.dataset.packFilter) {
      filter = filterBtn.dataset.packFilter as 'all' | 'author' | 'grade' | 'mini';
      render();
      return;
    }

    const actionEl = target.closest<HTMLElement>('[data-pack-action]');
    if (!actionEl) return;

    const action = actionEl.dataset.packAction;
    const packId = actionEl.dataset.packId;
    const meta = packs.find((p) => p.id === packId);
    if (!meta || busyPackId) return;

    busyPackId = meta.id;
    render();

    try {
      const fullPack = await fetchStarterPack(meta.file);
      const vocabEntries = packToVocabEntries(fullPack);

      if (action === 'download') {
        const { count, filename } = await downloadApkg(vocabEntries, fullPack.deckName);
        callbacks.onToast(`Downloaded ${count} cards as ${filename}`);
      } else if (action === 'load') {
        callbacks.onLoadIntoStudio(fullPack.deckName, vocabEntries);
      }
    } catch (err) {
      const msg = err instanceof Error ? err.message : 'Failed to process starter pack';
      callbacks.onToast(msg, 'error');
    } finally {
      busyPackId = null;
      render();
    }
  });

  render();

  fetchStarterPackIndex()
    .then((data) => {
      packs = data;
      loading = false;
      render();
    })
    .catch((err) => {
      loading = false;
      errorMsg = err instanceof Error ? err.message : 'Failed to load starter packs.';
      render();
    });
}
