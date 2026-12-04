import React, { useState } from 'react';

/**
 * GithubSearchWidget — real GitHub code/repo search via github_search tool.
 */
export default function GithubSearchWidget() {
  const [q, setQ] = useState("");
  const [result, setResult] = useState(null);
  const [msg, setMsg] = useState("");

  const search = async (e) => {
    e.preventDefault();
    if (!q.trim()) return;
    try {
      const apiUrl = import.meta.env.VITE_API_URL || "http://127.0.0.1:8000";
      const res = await fetch(`${apiUrl}/api/tools/execute`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ tool_id: "github_search", arguments: { query: q.trim() } })
      });
      const data = await res.json();
      if (data.success) {
        setResult(data.data);
        setMsg("");
      } else { setResult(null); setMsg(data.error || "failed"); }
    } catch (err) { setMsg("offline"); }
  };

  return (
    <div className="flex flex-col gap-2.5">
      <form onSubmit={search} className="flex gap-2">
        <input value={q} onChange={e=>setQ(e.target.value)} placeholder="search github (e.g. fastapi)"
          className="uw-input" style={{ flex: 1, minWidth: 0 }} />
        <button type="submit" className="uw-btn uw-btn-primary uw-btn-sm">Search</button>
      </form>
      {msg && <p className="uw-error">{msg}</p>}
      {result && (
        <div className="uw-list" style={{ maxHeight: 176, overflowY: "auto" }}>
          <p className="uw-status">{result.title || "Result"}</p>
          {result.url && (
            <a href={result.url} target="_blank" rel="noreferrer"
              className="uw-item-sub" style={{ color: "#7dd3fc" }}>{result.url}</a>
          )}
          {result.snippet && <p className="uw-item-sub">{result.snippet}</p>}
          {result.items && result.items.map((it,i)=>(
            <div key={i} className="uw-item">
              <a href={it.url} target="_blank" rel="noreferrer" className="uw-item-title" style={{ color: "#7dd3fc" }}>{it.name}</a>
              <p className="uw-meta">{it.path}</p>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
