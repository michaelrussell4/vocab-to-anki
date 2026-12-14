import './styles/main.css';
import type { StudioTab, VocabEntry } from './types';
import { createCardPreviewModal } from './components/cardPreviewModal';
import { createPacksView } from './components/packsView';
import { createStatsView } from './components/statsView';
import { createStudioView } from './components/studioView';
import { loadLocalDictionary } from './lib/dictionary';

const THEME_STORAGE_KEY = 'vta-theme';

function initTheme(): void {
  const saved = localStorage.getItem(THEME_STORAGE_KEY);
  const prefersDark = window.matchMedia?.('(prefers-color-scheme: dark)').matches;
  const theme = saved === 'dark' || (!saved && prefersDark) ? 'dark' : 'light';
  applyTheme(theme);
}

function applyTheme(theme: 'light' | 'dark'): void {
  document.documentElement.setAttribute('data-theme', theme);
  const icon = document.getElementById('theme-icon');
  if (icon) {
    icon.textContent = theme === 'dark' ? '☀' : '☾';
  }
}

function showToast(message: string, variant: 'info' | 'error' = 'info'): void {
  const region = document.getElementById('toast-region');
  if (!region) return;
  const toast = document.createElement('div');
  toast.className = `toast ${variant === 'error' ? 'toast--error' : ''}`;
  toast.textContent = message;
  region.appendChild(toast);
  setTimeout(() => {
    toast.remove();
  }, 3600);
}

function resolveInitialTab(): StudioTab {
  const hash = window.location.hash.replace('#', '');
  if (hash === 'packs' || hash === 'stats' || hash === 'studio') {
    return hash;
  }
  return 'studio';
}

function bootstrap(): void {
  initTheme();

  // Warm local dictionary in the background so first lookup is instantaneous
  void loadLocalDictionary().catch(() => {
    // Fallback gracefully to freedictionaryapi.com if local dict unavailable
  });

  const studioEl = document.getElementById('panel-studio');
  const packsEl = document.getElementById('panel-packs');
  const statsEl = document.getElementById('panel-stats');
  const modalRoot = document.getElementById('modal-root');

  if (!studioEl || !packsEl || !statsEl || !modalRoot) {
    return;
  }

  const modal = createCardPreviewModal(modalRoot);

  const tabButtons = Array.from(document.querySelectorAll<HTMLButtonElement>('[data-tab]'));
  const panels: Record<StudioTab, HTMLElement> = {
    studio: studioEl,
    packs: packsEl,
    stats: statsEl,
  };

  function switchTab(tab: StudioTab): void {
    for (const btn of tabButtons) {
      const active = btn.dataset.tab === tab;
      btn.classList.toggle('is-active', active);
      btn.setAttribute('aria-selected', String(active));
    }
    (Object.keys(panels) as StudioTab[]).forEach((key) => {
      panels[key].hidden = key !== tab;
    });
    if (window.location.hash !== `#${tab}`) {
      history.replaceState(null, '', `#${tab}`);
    }
  }

  const studio = createStudioView(studioEl, {
    onPreview(entries: VocabEntry[], index: number, deckName: string) {
      modal.open(entries, index, deckName);
    },
    onToast: showToast,
  });

  createPacksView(packsEl, {
    onLoadIntoStudio(deckName: string, entries: VocabEntry[]) {
      studio.setDeckAndEntries(deckName, entries, true);
      switchTab('studio');
      showToast(`Loaded "${deckName}" (${entries.length} cards) into Word Studio.`);
    },
    onToast: showToast,
  });

  createStatsView(statsEl, {
    onSendWordsToStudio(words: string[], suggestedDeckName: string) {
      switchTab('studio');
      void studio.appendWordsAndLookup(words, suggestedDeckName);
    },
    onOpenPackTab() {
      switchTab('packs');
    },
  });

  for (const btn of tabButtons) {
    btn.addEventListener('click', () => {
      const targetTab = btn.dataset.tab as StudioTab | undefined;
      if (targetTab) switchTab(targetTab);
    });
  }

  window.addEventListener('hashchange', () => {
    switchTab(resolveInitialTab());
  });

  document.getElementById('theme-toggle')?.addEventListener('click', () => {
    const current = document.documentElement.getAttribute('data-theme') === 'dark' ? 'dark' : 'light';
    const next = current === 'dark' ? 'light' : 'dark';
    localStorage.setItem(THEME_STORAGE_KEY, next);
    applyTheme(next);
  });

  switchTab(resolveInitialTab());
}

bootstrap();
