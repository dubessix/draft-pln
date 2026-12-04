// Cycle 3 (PH 3.2): the reply becomes sound sentence by sentence.
//
// Sentence 1 starts synthesizing the moment the reply arrives, so the first
// word is heard in roughly 1-2 seconds while the later sentences are still
// being fetched. The chain continues only after a clean natural end — any
// stop/replacement/error flushes the rest immediately, so the mic state and
// the Stop button stay truthful. Same pipeline, same voice, same events:
// only the timing changes. Pure module: speakOne is injected (App.jsx passes
// speakResponse), so tests run without audio hardware.

// A reply becomes speakable sentences. Plain words only, like the backend's
// spoken path: whitespace collapsed, split after . ! ? keeping punctuation.
export function splitReplySentences(text) {
  const clean = String(text || '').replace(/\s+/g, ' ').trim();
  if (!clean) return [];
  const parts = clean.split(/(?<=[.!?])\s+/).map((part) => part.trim()).filter(Boolean);
  return parts.length ? parts : [clean];
}

// speakResponse resolves { status: 'ended' } after natural playback only.
export const CHAIN_END_STATUS = 'ended';

export async function speakReplyInParts(text, personality, speakOne) {
  const sentences = splitReplySentences(text);
  if (!sentences.length) return { status: 'skipped', spoken: 0, total: 0 };
  if (sentences.length === 1) {
    const outcome = await speakOne(sentences[0], personality);
    const status = outcome?.status || CHAIN_END_STATUS;
    return { status, spoken: status === CHAIN_END_STATUS ? 1 : 0, total: 1 };
  }
  let spoken = 0;
  let lastStatus = CHAIN_END_STATUS;
  for (const sentence of sentences) {
    const outcome = await speakOne(sentence, personality);
    lastStatus = outcome?.status || CHAIN_END_STATUS;
    if (lastStatus === CHAIN_END_STATUS) {
      spoken += 1;
    } else {
      break; // stopped / replaced / failed: the rest of the queue is flushed
    }
  }
  return { status: lastStatus, spoken, total: sentences.length };
}
