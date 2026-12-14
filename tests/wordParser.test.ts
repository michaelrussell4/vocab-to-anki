import { describe, expect, it } from 'vitest';
import { parseWordInput } from '../src/lib/wordParser';

describe('parseWordInput', () => {
  it('parses comma-, semicolon-, and newline-separated words', () => {
    const raw = 'ephemeral, sardonic; pecuniary\nlugubrious\r\nfastidious';
    expect(parseWordInput(raw)).toEqual([
      'ephemeral',
      'sardonic',
      'pecuniary',
      'lugubrious',
      'fastidious',
    ]);
  });

  it('strips numbering, bullets, and surrounding quotes', () => {
    const raw = `
      1. "equivocate"
      2) 'usurp'
      - soliloquy
      * visage
      • hubris
    `;
    expect(parseWordInput(raw)).toEqual([
      'equivocate',
      'usurp',
      'soliloquy',
      'visage',
      'hubris',
    ]);
  });

  it('deduplicates case-insensitively while preserving first-seen order', () => {
    const raw = 'Melancholy, avarice, melancholy, AVARICE, penury';
    expect(parseWordInput(raw)).toEqual(['Melancholy', 'avarice', 'penury']);
  });

  it('returns empty array on whitespace-only input', () => {
    expect(parseWordInput('   \n , ;  ')).toEqual([]);
  });
});
