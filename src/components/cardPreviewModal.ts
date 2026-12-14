import type { VocabEntry } from '../types';
import { ANKI_CARD_CSS, escapeHtml, renderCardPreviewHtml } from '../lib/cardTemplate';

export interface CardPreviewModalController {
  open(entries: VocabEntry[], startIndex: number, deckName: string): void;
  close(): void;
}

function ensureCardStylesInjected(): void {
  if (document.getElementById('vta-anki-card-css')) return;
  const style = document.createElement('style');
  style.id = 'vta-anki-card-css';
  // Scope `.card` to `.vta-anki-scope` so it doesn't collide with outer studio styles
  style.textContent = ANKI_CARD_CSS.replace(/^\.card\b/m, '.vta-anki-scope.card');
  document.head.appendChild(style);
}

export function createCardPreviewModal(root: HTMLElement): CardPreviewModalController {
  ensureCardStylesInjected();

  let entries: VocabEntry[] = [];
  let currentIndex = 0;
  let side: 'front' | 'back' = 'back';
  let nightMode = document.documentElement.getAttribute('data-theme') === 'dark';
  let deckLabel = '';

  const handleKeyDown = (e: KeyboardEvent) => {
    if (!root.innerHTML) return;
    if (e.key === 'Escape') {
      close();
    } else if (e.key === 'ArrowRight' && entries.length > 1) {
      currentIndex = (currentIndex + 1) % entries.length;
      render();
    } else if (e.key === 'ArrowLeft' && entries.length > 1) {
      currentIndex = (currentIndex - 1 + entries.length) % entries.length;
      render();
    } else if (e.key === ' ') {
      const activeTag = document.activeElement?.tagName;
      if (activeTag !== 'BUTTON' && activeTag !== 'INPUT') {
        e.preventDefault();
        side = side === 'front' ? 'back' : 'front';
        render();
      }
    }
  };

  function close(): void {
    root.innerHTML = '';
    document.removeEventListener('keydown', handleKeyDown);
  }

  function render(): void {
    const entry = entries[currentIndex];
    if (!entry) {
      close();
      return;
    }

    const leafDeck = deckLabel.split('::').pop()?.trim() || deckLabel;
    const cardMarkup = renderCardPreviewHtml(entry, side, nightMode, leafDeck);

    root.innerHTML = `
      <div class="modal-backdrop" role="dialog" aria-modal="true" aria-label="Anki Card Preview">
        <div class="modal-dialog">
          <div class="modal-header">
            <div>
              <h2 class="section-heading" style="margin:0">Anki Card Preview</h2>
              <p class="muted-meta" style="margin:2px 0 0 0">
                Card ${currentIndex + 1} of ${entries.length} · ${escapeHtml(entry.word || 'Untitled')}
              </p>
            </div>
            <button type="button" class="btn btn-sm" data-modal-action="close" aria-label="Close preview">
              Close ✕
            </button>
          </div>

          <div class="modal-controls">
            <div class="pill-group" role="group" aria-label="Card side">
              <button
                type="button"
                class="pill-btn ${side === 'front' ? 'is-active' : ''}"
                data-modal-action="side-front"
              >
                Front
              </button>
              <button
                type="button"
                class="pill-btn ${side === 'back' ? 'is-active' : ''}"
                data-modal-action="side-back"
              >
                Back
              </button>
            </div>

            <div class="toolbar-group">
              <button
                type="button"
                class="pill-btn ${nightMode ? 'is-active' : ''}"
                data-modal-action="toggle-night"
              >
                Anki .nightMode: ${nightMode ? 'On' : 'Off'}
              </button>

              ${
                entries.length > 1
                  ? `<button type="button" class="btn btn-sm" data-modal-action="prev">← Prev</button>
                     <button type="button" class="btn btn-sm" data-modal-action="next">Next →</button>`
                  : ''
              }
            </div>
          </div>

          <div class="preview-stage" data-modal-action="flip" title="Click card to flip Front / Back">
            ${cardMarkup}
          </div>

          <p class="muted-meta" style="margin:10px 0 0 0;text-align:center">
            Click card to flip · Use ← / → arrows to step through deck · Esc to close
          </p>
        </div>
      </div>
    `;
  }

  root.addEventListener('click', (event) => {
    const target = event.target as HTMLElement;
    if (target.classList.contains('modal-backdrop')) {
      close();
      return;
    }

    const actionEl = target.closest<HTMLElement>('[data-modal-action]');
    if (!actionEl) return;
    const action = actionEl.dataset.modalAction;

    switch (action) {
      case 'close':
        close();
        break;
      case 'side-front':
        side = 'front';
        render();
        break;
      case 'side-back':
        side = 'back';
        render();
        break;
      case 'flip':
        side = side === 'front' ? 'back' : 'front';
        render();
        break;
      case 'toggle-night':
        nightMode = !nightMode;
        render();
        break;
      case 'prev':
        currentIndex = (currentIndex - 1 + entries.length) % entries.length;
        render();
        break;
      case 'next':
        currentIndex = (currentIndex + 1) % entries.length;
        render();
        break;
    }
  });

  return {
    open(list: VocabEntry[], startIndex: number, deckName: string): void {
      if (list.length === 0) return;
      entries = list;
      currentIndex = Math.max(0, Math.min(startIndex, list.length - 1));
      side = 'back';
      nightMode = document.documentElement.getAttribute('data-theme') === 'dark';
      deckLabel = deckName;
      document.addEventListener('keydown', handleKeyDown);
      render();
    },
    close,
  };
}
