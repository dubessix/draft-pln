import React, { useState } from 'react';
import { executeTool } from '../../api';

/** Searches real approved filenames and local assistant records. */
export default function UniversalSearchWidget() {
  const [query, setQuery] = useState('');
  const [result, setResult] = useState(null);
  const [status, setStatus] = useState('idle');
  const [error, setError] = useState('');

  const search = async (event) => {
    event.preventDefault();
    const cleaned = query.trim();
    if (cleaned.length < 2) return;
    setStatus('loading');
    setError('');
    try {
      const response = await executeTool('universal_search', {
        query: cleaned,
        project_id: 'personal',
        limit: 20,
      });
      if (!response.success) throw new Error(response.error || 'Local search unavailable.');
      setResult(response.data);
      setStatus('ready');
    } catch (err) {
      setResult(null);
      setStatus('unavailable');
      setError(err.message || 'Local search unavailable.');
    }
  };

  const records = result?.results || [];
  return (
    <div className="flex flex-col gap-2.5">
      <form onSubmit={search} className="flex gap-2">
        <input
          type="text"
          value={query}
          onChange={(event) => setQuery(event.target.value)}
          placeholder="Search approved files, tasks, reminders, memories..."
          className="flex-1 bg-white/[0.02] border border-white/5 rounded-sm px-3 py-2 text-[10px] text-[#F5F5F7] placeholder-white/20 focus:outline-none focus:border-[#7DD3FC]/30"
        />
        <button disabled={status === 'loading' || query.trim().length < 2} className="uw-btn uw-btn-primary uw-btn-sm">
          {status === 'loading' ? 'Searching…' : 'Search'}
        </button>
      </form>

      {status === 'idle' && <p className="uw-empty">Enter at least two characters. Nothing is pre-populated.</p>}
      {status === 'unavailable' && <p className="uw-error">Unavailable: {error}</p>}
      {status === 'ready' && records.length === 0 && (
        <p className="uw-empty">No matching records were found in the searched local sources.</p>
      )}
      {result && (
        <p className="uw-meta">
          {result.count} result(s) · {result.files_scanned} filenames checked{result.truncated ? ' · bounded scan stopped early' : ''}
        </p>
      )}
      <div className="uw-list" style={{ maxHeight: 190, overflowY: "auto" }}>
        {records.map((item) => (
          <div key={`${item.category}:${item.id}`} className="uw-item" style={{ flexDirection: "column", alignItems: "stretch" }}>
            <div className="flex justify-between items-center">
              <span className="font-bold text-[#F5F5F7] break-all">{item.name}</span>
              <span className="uw-pill uw-pill-info">{item.category}</span>
            </div>
            <span className="uw-item-sub">{item.detail}</span>
          </div>
        ))}
      </div>
    </div>
  );
}
