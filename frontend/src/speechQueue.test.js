// @vitest-environment jsdom
// Cycle 3 (PH 3.2): the reply becomes sound sentence by sentence. Pure tests —
// speakOne is injected, no audio hardware involved.
import { describe, expect, it, vi } from 'vitest';
import { CHAIN_END_STATUS, speakReplyInParts, splitReplySentences } from './speechQueue';

describe('splitReplySentences', () => {
  it('splits on sentence punctuation, keeping it', () => {
    expect(splitReplySentences('Done, Sir. The build passed! Anything else?'))
      .toEqual(['Done, Sir.', 'The build passed!', 'Anything else?']);
  });

  it('collapses whitespace and newlines first', () => {
    expect(splitReplySentences('One.\n\nTwo.   Three.')).toEqual(['One.', 'Two.', 'Three.']);
  });

  it('keeps abbreviations readable but still splits cleanly after them', () => {
    const parts = splitReplySentences('Running system check. CPU is at 34 percent.');
    expect(parts).toEqual(['Running system check.', 'CPU is at 34 percent.']);
  });

  it('returns empty for empty text', () => {
    expect(splitReplySentences('')).toEqual([]);
    expect(splitReplySentences(null)).toEqual([]);
  });

  it('keeps punctuation-less text as one part', () => {
    expect(splitReplySentences('still working on it')).toEqual(['still working on it']);
  });
});

describe('speakReplyInParts', () => {
  it('single sentence is the fast path (one speakOne call)', async () => {
    const speakOne = vi.fn().mockResolvedValue({ status: CHAIN_END_STATUS });
    const result = await speakReplyInParts('Done, Sir.', 'ultron', speakOne);
    expect(speakOne).toHaveBeenCalledTimes(1);
    expect(speakOne).toHaveBeenCalledWith('Done, Sir.', 'ultron');
    expect(result).toEqual({ status: CHAIN_END_STATUS, spoken: 1, total: 1 });
  });

  it('speaks sentences in order, continuing only after a natural end', async () => {
    const calls = [];
    const speakOne = vi.fn(async (text) => {
      calls.push(text);
      return { status: CHAIN_END_STATUS };
    });
    const result = await speakReplyInParts('First one. Second one. Third one.', 'zora', speakOne);
    expect(calls).toEqual(['First one.', 'Second one.', 'Third one.']);
    expect(result).toEqual({ status: CHAIN_END_STATUS, spoken: 3, total: 3 });
  });

  it('stop mid-way flushes the rest (chain breaks, mic stays truthful)', async () => {
    const speakOne = vi.fn()
      .mockResolvedValueOnce({ status: CHAIN_END_STATUS })
      .mockResolvedValueOnce({ status: 'interrupted' });
    const result = await speakReplyInParts('First. Second. Third.', 'ultron', speakOne);
    expect(speakOne).toHaveBeenCalledTimes(2); // third never starts
    expect(result).toEqual({ status: 'interrupted', spoken: 1, total: 3 });
  });

  it('an offline skip ends the chain without speaking further', async () => {
    const speakOne = vi.fn().mockResolvedValue({ status: 'skipped' });
    const result = await speakReplyInParts('[Offline] I am here, Sir. Tell me anything.', 'zora', speakOne);
    expect(speakOne).toHaveBeenCalledTimes(1); // the [Offline] guard inside speakResponse handles it
    expect(result.status).toBe('skipped');
  });

  it('empty reply speaks nothing', async () => {
    const speakOne = vi.fn();
    const result = await speakReplyInParts('', 'ultron', speakOne);
    expect(speakOne).not.toHaveBeenCalled();
    expect(result).toEqual({ status: 'skipped', spoken: 0, total: 0 });
  });
});
