import React, { useState } from 'react';
import { executeTool } from '../api';

const escapeXml = value => String(value).replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&apos;' }[c]));

/** Only explicit http(s) web links without embedded credentials become clickable. */
export function safePageUrl(url) {
  try {
    const parsed = new URL(url);
    if (parsed.protocol !== 'https:' && parsed.protocol !== 'http:') return null;
    if (parsed.username || parsed.password) return null;
    return parsed.toString();
  } catch {
    return null;
  }
}

function downloadText(name, text) {
  const url = URL.createObjectURL(new Blob([text], { type: 'text/plain;charset=utf-8' }));
  const link = document.createElement('a'); link.href = url; link.download = name;
  document.body.appendChild(link); link.click(); link.remove();
  setTimeout(() => URL.revokeObjectURL(url), 1000);
}

/**
 * FetchPageCard — the working core of the Sources workspace.
 * Fetches a page through the backend fetch_page tool (SSRF-guarded), shows the
 * real extracted text, and can save it as a local note (page-to-notes).
 * Honest states only: no fake summaries, no fabricated sources.
 */
export default function FetchPageCard() {
  const [url, setUrl] = useState('');
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');
  const [status, setStatus] = useState('');
  const [page, setPage] = useState(null);
  const [showAll, setShowAll] = useState(false);

  const run = async (event) => {
    event.preventDefault();
    const target = url.trim();
    if (!target || loading) return;
    setLoading(true); setError(''); setStatus(''); setPage(null); setShowAll(false);
    try {
      const data = await executeTool('fetch_page', { url: target, max_chars: 20000 }, { sessionId: 'sources_workspace' });
      if (!data.success) throw new Error(data.error || 'The page could not be fetched.');
      setPage(data.data);
    } catch (err) {
      setError(err.message || 'The page could not be fetched.');
    } finally {
      setLoading(false);
    }
  };

  const saveAsNote = async () => {
    if (!page) return;
    setStatus('');
    try {
      const data = await executeTool('manage_note', {
        action: 'create',
        title: page.title || 'Saved page',
        content: `${page.text}\n\nSource: ${page.url}`,
        tags: 'web, source',
      }, { sessionId: 'sources_workspace' });
      setStatus(data.success ? (data.data.message || 'Saved as a note, Sir.') : 'The note was not saved.');
    } catch (err) {
      setStatus(err.message || 'The note was not saved.');
    }
  };

  const shown = page ? (showAll ? page.text : page.text.slice(0, 1200)) : '';
  const isTruncatedShown = page && !showAll && page.text.length > 1200;
  const safeLink = page ? safePageUrl(page.url) : null;

  return (
    <div className="draft-workspace" aria-label="Fetch a page">
      <p>Fetch a web page and read its real text here — no summary, no invented sources. Works without any paid key.</p>
      <form onSubmit={run} className="fetch-page-form" style={{ display: 'flex', gap: '8px' }}>
        <input
          id="fetch-page-url"
          type="url"
          value={url}
          onChange={event => setUrl(event.target.value)}
          placeholder="https://example.com/article"
          aria-label="Page URL"
          style={{ flex: 1, minWidth: 0 }}
        />
        <button type="submit" className="workspace-action" disabled={loading || !url.trim()}>
          {loading ? 'Fetching…' : 'Fetch page'}
        </button>
      </form>

      {error && <p role="alert" style={{ color: '#fbbf24' }}>{error}</p>}
      {status && <p role="status">{status}</p>}

      {page && (
        <div className="fetch-page-result" aria-live="polite">
          <div className="deck-title" style={{ marginTop: '8px' }}>
            <h2>{page.title || 'Fetched page'}</h2>
            <span>{page.word_count} words</span>
          </div>
          {safeLink
            ? <a href={safeLink} target="_blank" rel="noreferrer noopener" style={{ wordBreak: 'break-all' }}>{page.url}</a>
            : <span className="workspace-hint">{page.url}</span>}
          <pre className="fetch-page-text" style={{ whiteSpace: 'pre-wrap', maxHeight: '320px', overflow: 'auto', marginTop: '8px' }}>{shown}</pre>
          {isTruncatedShown && (
            <button type="button" className="workspace-action" onClick={() => setShowAll(true)}>Show the rest</button>
          )}
          {page.text_truncated && <p className="workspace-hint">The backend returned only the first {page.text.length} characters of this page.</p>}
          <div style={{ display: 'flex', gap: '8px', flexWrap: 'wrap' }}>
            <button type="button" className="workspace-action" onClick={saveAsNote}>Save as local note</button>
            <button type="button" className="workspace-action" onClick={() => downloadText('ultron-page.txt', `${page.title}\n${page.url}\n\n${page.text}`)}>Download text</button>
          </div>
        </div>
      )}
    </div>
  );
}
