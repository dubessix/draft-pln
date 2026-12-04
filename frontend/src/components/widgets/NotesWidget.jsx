import React, { useState, useEffect, useCallback } from 'react';
import { Search, StickyNote, Trash2 } from 'lucide-react';
import { executeTool } from '../../api';

/**
 * NotesWidget — local quick notes backed by the manage_note tool (SQLite).
 * Everything stays on this PC. Honest empty/loading/error states only.
 */
export default function NotesWidget() {
  const [notes, setNotes] = useState([]);
  const [loaded, setLoaded] = useState(false);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');
  const [status, setStatus] = useState('');
  const [query, setQuery] = useState('');
  const [title, setTitle] = useState('');
  const [content, setContent] = useState('');

  const runTool = useCallback(async (argumentsPayload) => {
    const data = await executeTool('manage_note', argumentsPayload, { sessionId: 'notes_widget' });
    if (!data.success) throw new Error(data.error || 'The notes tool did not answer.');
    return data.data;
  }, []);

  const loadNotes = useCallback(async (searchText = '') => {
    setLoading(true);
    setError('');
    try {
      const data = await runTool(searchText.trim() ? { action: 'search', query: searchText.trim() } : { action: 'list' });
      setNotes(data.notes || []);
      setLoaded(true);
    } catch (err) {
      setNotes([]);
      setError(err.message || 'Notes are unavailable.');
    } finally {
      setLoading(false);
    }
  }, [runTool]);

  useEffect(() => {
    loadNotes();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  const handleCreate = async (event) => {
    event.preventDefault();
    if (!title.trim() && !content.trim()) return;
    setLoading(true);
    try {
      const data = await runTool({ action: 'create', title: title.trim(), content: content.trim() });
      setStatus(data.message || 'Noted, Sir.');
      setTitle('');
      setContent('');
      loadNotes(query);
    } catch (err) {
      setError(err.message || 'The note was not saved.');
    } finally {
      setLoading(false);
    }
  };

  const handleDelete = async (note) => {
    if (!window.confirm(`Delete the note "${note.title}"? This cannot be undone.`)) return;
    try {
      await runTool({ action: 'delete', note_id: note.id });
      setStatus('Deleted, Sir.');
      loadNotes(query);
    } catch (err) {
      setError(err.message || 'The note was not deleted.');
    }
  };

  const handleSearch = (event) => {
    event.preventDefault();
    loadNotes(query);
  };

  return (
    <div className="flex h-full flex-col gap-2.5" aria-label="Local notes">
      <div className="flex items-center justify-between">
        <span className="uw-section-title" style={{ marginBottom: 0 }}>
          <StickyNote size={13} strokeWidth={1.8} aria-hidden="true" /> Local notes
        </span>
        <span className="uw-pill">on this pc</span>
      </div>

      <form onSubmit={handleSearch} className="flex gap-1.5">
        <input
          type="search"
          value={query}
          onChange={(event) => setQuery(event.target.value)}
          placeholder="Search notes…"
          aria-label="Search notes"
          className="uw-input" style={{ flex: 1, minWidth: 0 }}
        />
        <button type="submit" className="uw-btn uw-btn-ghost uw-btn-sm" aria-label="Search">
          <Search size={12} aria-hidden="true" />
        </button>
      </form>

      <form onSubmit={handleCreate} className="flex flex-col gap-1.5">
        <input
          type="text"
          value={title}
          onChange={(event) => setTitle(event.target.value)}
          placeholder="Note title"
          aria-label="Note title"
          maxLength={120}
          className="uw-input"
        />
        <textarea
          value={content}
          onChange={(event) => setContent(event.target.value)}
          placeholder="Write it down… (optional)"
          aria-label="Note content"
          rows={2}
          maxLength={4000}
          className="uw-textarea"
        />
        <button
          type="submit"
          disabled={loading || (!title.trim() && !content.trim())}
          className="uw-btn uw-btn-primary"
        >
          Save note
        </button>
      </form>

      {status && <p role="status" className="uw-status">{status}</p>}
      {error && <p role="alert" className="uw-error">{error}</p>}
      {loading && <p className="uw-loading" role="status">Loading notes…</p>}

      <ul className="min-h-0 flex-1 space-y-1.5 overflow-y-auto pr-0.5" aria-label="Saved notes">
        {loaded && !loading && notes.length === 0 && !error && (
          <li className="uw-empty">
            {query.trim() ? 'No note matches your search, Sir.' : 'No notes yet. Write the first one above.'}
          </li>
        )}
        {notes.map((note) => (
          <li key={note.id} className="uw-item">
            <div className="flex items-start justify-between gap-1.5">
              <div className="min-w-0">
                <p className="uw-item-title" title={note.title}>{note.title}</p>
                {note.preview && <p className="uw-item-sub" style={{ display: "-webkit-box", WebkitLineClamp: 2, WebkitBoxOrient: "vertical", overflow: "hidden" }}>{note.preview}</p>}
                <p className="uw-meta">{note.updated_at || ''}</p>
              </div>
              <button
                type="button"
                onClick={() => handleDelete(note)}
                className="uw-btn uw-btn-danger uw-btn-sm"
                aria-label={`Delete note ${note.title}`}
              >
                <Trash2 size={12} aria-hidden="true" />
              </button>
            </div>
          </li>
        ))}
      </ul>
    </div>
  );
}
