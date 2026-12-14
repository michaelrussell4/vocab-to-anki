import type { AuthorStatProfile, AuthorStatsFile } from '../types';
import { escapeHtml } from '../lib/cardTemplate';
import { fetchAuthorStats } from '../lib/dataLoader';

type ComparisonMetric = 'lexicalDiversity' | 'polysyllabicRate' | 'avgWordLength' | 'latinateRatio';

const METRIC_META: Record<
  ComparisonMetric,
  { label: string; unit: string; description: string }
> = {
  lexicalDiversity: {
    label: 'Lexical Diversity',
    unit: '%',
    description: 'Unique words as a percentage of total tokens in the canonical excerpt corpus.',
  },
  polysyllabicRate: {
    label: 'Polysyllabic Rate',
    unit: '%',
    description: 'Percentage of words containing three or more syllables.',
  },
  avgWordLength: {
    label: 'Avg Word Length',
    unit: ' chars',
    description: 'Mean character length across analyzed literary tokens.',
  },
  latinateRatio: {
    label: 'Latinate Ratio',
    unit: '%',
    description: 'Share of content words bearing Romance/Latinate derivational suffixes.',
  },
};

const REGISTER_COLORS: Record<string, string> = {
  'Social & Moral': '#2c4a7c',
  'Sensory & Nature': '#2d6a4f',
  'Psychological & Mood': '#6b3a5b',
  'Aesthetic & Wit': '#b5651d',
  'Power & Fate': '#7c3f2c',
};

export interface StatsCallbacks {
  onSendWordsToStudio(words: string[], suggestedDeckName: string): void;
  onOpenPackTab(): void;
}

export function createStatsView(container: HTMLElement, callbacks: StatsCallbacks): void {
  let statsData: AuthorStatsFile | null = null;
  let selectedAuthorId = '';
  let activeMetric: ComparisonMetric = 'polysyllabicRate';
  let loading = true;
  let errorMsg = '';

  function getSelectedAuthor(): AuthorStatProfile | undefined {
    if (!statsData) return undefined;
    return (
      statsData.authors.find((a) => a.id === selectedAuthorId) ?? statsData.authors[0]
    );
  }

  function render(): void {
    if (loading) {
      container.innerHTML = `<div class="panel-card"><p class="muted-meta">Loading author lexicon statistics…</p></div>`;
      return;
    }

    if (errorMsg || !statsData) {
      container.innerHTML = `<div class="panel-card"><p>${escapeHtml(errorMsg || 'No stats available.')}</p></div>`;
      return;
    }

    const authors = statsData.authors;
    const selected = getSelectedAuthor();
    if (!selected) return;

    const topPoly = [...authors].sort(
      (a, b) => b.metrics.polysyllabicRate - a.metrics.polysyllabicRate
    )[0];
    const topDiverse = [...authors].sort(
      (a, b) => b.metrics.lexicalDiversity - a.metrics.lexicalDiversity
    )[0];

    const metricInfo = METRIC_META[activeMetric];
    const maxMetricVal = Math.max(
      1,
      ...authors.map((a) => a.metrics[activeMetric])
    );

    const maxDistinctive = Math.max(
      1,
      ...selected.distinctiveWords.map((w) => w.distinctiveness)
    );

    container.innerHTML = `
      <div class="kpi-grid">
        <div class="kpi-card">
          <div class="kpi-label">Authors Analyzed</div>
          <div class="kpi-value">${statsData.meta.authorCount}</div>
          <div class="kpi-sub">${statsData.meta.totalTokens.toLocaleString()} canonical tokens</div>
        </div>
        <div class="kpi-card">
          <div class="kpi-label">Highest Lexical Diversity</div>
          <div class="kpi-value">${topDiverse.metrics.lexicalDiversity}%</div>
          <div class="kpi-sub">${escapeHtml(topDiverse.name)}</div>
        </div>
        <div class="kpi-card">
          <div class="kpi-label">Highest Polysyllabic Rate</div>
          <div class="kpi-value">${topPoly.metrics.polysyllabicRate}%</div>
          <div class="kpi-sub">${escapeHtml(topPoly.name)}</div>
        </div>
        <div class="kpi-card">
          <div class="kpi-label">Selected Author</div>
          <div class="kpi-value">${selected.metrics.avgWordLength} <span style="font-size:0.85rem;font-weight:400">chars/word</span></div>
          <div class="kpi-sub">${escapeHtml(selected.name)} · ${selected.metrics.uniqueWords} unique</div>
        </div>
      </div>

      <div class="panel-card">
        <div class="filter-bar">
          <div>
            <h2 class="section-heading">Cross-Author Stylometric Comparison</h2>
            <p class="section-lead" style="margin-bottom:0">${escapeHtml(metricInfo.description)}</p>
          </div>
          <div class="pill-group" role="group" aria-label="Stylometric metric selector">
            ${(Object.keys(METRIC_META) as ComparisonMetric[])
              .map(
                (key) => `
                <button
                  type="button"
                  class="pill-btn ${activeMetric === key ? 'is-active' : ''}"
                  data-stats-metric="${key}"
                >
                  ${escapeHtml(METRIC_META[key].label)}
                </button>
              `
              )
              .join('')}
          </div>
        </div>

        <div style="margin-top:14px">
          ${[...authors]
            .sort((a, b) => b.metrics[activeMetric] - a.metrics[activeMetric])
            .map((author) => {
              const val = author.metrics[activeMetric];
              const pct = Math.round((val / maxMetricVal) * 100);
              return `
                <div class="bar-row">
                  <div class="bar-label" title="${escapeHtml(author.name)}">${escapeHtml(author.name)}</div>
                  <div class="bar-track" role="img" aria-label="${escapeHtml(author.name)}: ${val}${metricInfo.unit}">
                    <div class="bar-fill" style="width:${pct}%;background:${escapeHtml(author.accent)}"></div>
                  </div>
                  <div class="bar-val">${val}${escapeHtml(metricInfo.unit)}</div>
                </div>
              `;
            })
            .join('')}
        </div>
      </div>

      <div class="panel-card">
        <div class="filter-bar">
          <div>
            <h2 class="section-heading">Author Deep-Dive &amp; Distinctive Lexicon</h2>
            <p class="section-lead" style="margin-bottom:0">
              Smoothed log-odds distinctive vocabulary compared across the six-author corpus.
            </p>
          </div>
          <div class="pill-group" role="group" aria-label="Select author">
            ${authors
              .map(
                (author) => `
                <button
                  type="button"
                  class="pill-btn ${author.id === selected.id ? 'is-active' : ''}"
                  data-stats-author="${escapeHtml(author.id)}"
                >
                  ${escapeHtml(author.name)}
                </button>
              `
              )
              .join('')}
          </div>
        </div>

        <div class="stats-split" style="margin-top:18px">
          <div>
            <h3 style="font-family:var(--font-serif);margin:0 0 4px 0">${escapeHtml(selected.name)}</h3>
            <p class="muted-meta" style="margin:0 0 14px 0">
              ${escapeHtml(selected.era)} · <em>${escapeHtml(selected.works)}</em>
            </p>

            <div>
              ${selected.distinctiveWords
                .map((item) => {
                  const widthPct = Math.max(
                    12,
                    Math.round((item.distinctiveness / maxDistinctive) * 100)
                  );
                  return `
                    <div class="bar-row">
                      <div class="bar-label">${escapeHtml(item.word)}</div>
                      <div class="bar-track">
                        <div class="bar-fill" style="width:${widthPct}%;background:${escapeHtml(selected.accent)}"></div>
                      </div>
                      <div class="bar-val">${item.per10k}/10k</div>
                    </div>
                  `;
                })
                .join('')}
            </div>
          </div>

          <div>
            <h3 style="font-family:var(--font-serif);margin:0 0 4px 0">Thematic Lexicon Register</h3>
            <p class="muted-meta" style="margin:0 0 10px 0">
              Distribution across five literary domains in ${escapeHtml(selected.name)}'s sampled passages.
            </p>

            <div class="register-bar" aria-label="Thematic register breakdown">
              ${selected.thematicShares
                .map(
                  (share) => `
                  <div
                    style="width:${share.percent}%;background:${
                      REGISTER_COLORS[share.domain] ?? '#57534e'
                    }"
                    title="${escapeHtml(share.domain)}: ${share.percent}% (${share.hits} hits)"
                  ></div>
                `
                )
                .join('')}
            </div>

            <div class="register-legend">
              ${selected.thematicShares
                .map(
                  (share) => `
                  <span>
                    <span class="legend-dot" style="background:${
                      REGISTER_COLORS[share.domain] ?? '#57534e'
                    }"></span>
                    ${escapeHtml(share.domain)} <strong>${share.percent}%</strong>
                  </span>
                `
                )
                .join('')}
            </div>

            <div style="margin-top:20px;padding-top:16px;border-top:1px solid var(--border)">
              <h4 style="margin:0 0 8px 0;font-size:0.9rem">Send Distinctive Words to Studio</h4>
              <div class="pack-samples" style="margin-bottom:14px">
                ${selected.distinctiveWords
                  .map(
                    (item) => `
                    <button
                      type="button"
                      class="word-chip word-chip-btn"
                      data-add-word="${escapeHtml(item.word)}"
                      title="Look up '${escapeHtml(item.word)}' in Studio"
                    >
                      + ${escapeHtml(item.word)}
                    </button>
                  `
                  )
                  .join('')}
              </div>

              <div class="toolbar-group">
                <button
                  type="button"
                  class="btn btn-primary"
                  data-stats-action="load-distinctive"
                >
                  Look Up All ${selected.distinctiveWords.length} Words in Studio
                </button>
                ${
                  selected.packId
                    ? `<button type="button" class="btn" data-stats-action="open-packs">
                        View Starter Pack
                      </button>`
                    : ''
                }
              </div>
            </div>
          </div>
        </div>

        <p class="muted-meta" style="margin:18px 0 0 0;padding-top:12px;border-top:1px solid var(--border)">
          Methodology: ${escapeHtml(statsData.meta.methodology)}
        </p>
      </div>
    `;

    // Clean accidental stray template line if any — wait, let's check line above!
  }

  container.addEventListener('click', (event) => {
    const target = event.target as HTMLElement;

    const metricBtn = target.closest<HTMLElement>('[data-stats-metric]');
    if (metricBtn?.dataset.statsMetric) {
      activeMetric = metricBtn.dataset.statsMetric as ComparisonMetric;
      render();
      return;
    }

    const authorBtn = target.closest<HTMLElement>('[data-stats-author]');
    if (authorBtn?.dataset.statsAuthor) {
      selectedAuthorId = authorBtn.dataset.statsAuthor;
      render();
      return;
    }

    const addWordBtn = target.closest<HTMLElement>('[data-add-word]');
    if (addWordBtn?.dataset.addWord) {
      const selected = getSelectedAuthor();
      callbacks.onSendWordsToStudio(
        [addWordBtn.dataset.addWord],
        selected ? `Vocab-to-Anki::${selected.name}` : 'Vocab-to-Anki::Literary'
      );
      return;
    }

    const actionEl = target.closest<HTMLElement>('[data-stats-action]');
    if (!actionEl) return;

    if (actionEl.dataset.statsAction === 'load-distinctive') {
      const selected = getSelectedAuthor();
      if (selected) {
        callbacks.onSendWordsToStudio(
          selected.distinctiveWords.map((w) => w.word),
          `Vocab-to-Anki::${selected.name}`
        );
      }
    } else if (actionEl.dataset.statsAction === 'open-packs') {
      callbacks.onOpenPackTab();
    }
  });

  render();

  fetchAuthorStats()
    .then((data) => {
      statsData = data;
      selectedAuthorId = data.authors[0]?.id ?? '';
      loading = false;
      render();
    })
    .catch((err) => {
      loading = false;
      errorMsg = err instanceof Error ? err.message : 'Failed to load author lexicon stats.';
      render();
    });
}
