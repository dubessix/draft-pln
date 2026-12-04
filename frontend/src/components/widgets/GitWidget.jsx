import React, { useEffect, useState } from 'react';
import { executeTool, executeToolWithConfirmation } from '../../api';

/** Displays verified local Git status or an explicit unavailable state. */
export default function GitWidget() {
  const [data, setData] = useState(null);
  const [repositoryPath, setRepositoryPath] = useState('.');
  const [status, setStatus] = useState('loading');
  const [error, setError] = useState('');

  const load = async () => {
    setStatus('loading');
    setError('');
    try {
      const result = await executeTool('git_status', { directory: repositoryPath.trim() || '.' });
      if (!result.success) throw new Error(result.error || 'Git status unavailable.');
      setData(result.data);
      setStatus('ready');
    } catch (err) {
      setData(null);
      setStatus('unavailable');
      setError(err.message || 'Git status unavailable.');
    }
  };

  useEffect(() => { load(); }, []);

  if (status === 'loading') {
    return <div className="text-[9px] text-[#8B8B96] uppercase animate-pulse">Querying local Git tree...</div>;
  }
  if (!data) {
    return (
      <div className="space-y-2 font-mono text-[9px]">
        <RepositoryInput value={repositoryPath} onChange={setRepositoryPath} onSubmit={load} />
        <p className="uw-error" role="alert">Unavailable: {error}</p>
        <p className="text-white/30">No branch, file, or commit values were substituted.</p>
      </div>
    );
  }

  const files = data.uncommitted_files || [];
  return (
    <div className="space-y-4 font-mono text-[10px]">
      <DevPowerSection status={data} />
      <_GitStatusView data={data} repositoryPath={repositoryPath} setRepositoryPath={setRepositoryPath} load={load} />
    </div>
  );
}

/**
 * Dev Power (batch D) — the owner's two GitHub accounts, a REAL commit-message
 * draft from the working tree, and commit&push with the chosen account.
 * commit_push stays a level-2 action: the confirmation flow still gates it.
 */
export function DevPowerSection({ status }) {
  const [dev, setDev] = useState(null);
  const [draft, setDraft] = useState('');
  const [account, setAccount] = useState(1);
  const [busy, setBusy] = useState(false);
  const [result, setResult] = useState(null);

  const loadStatus = async () => {
    try {
      const data = await executeTool('github_integration', { action: 'status' }, { sessionId: 'dev_power' });
      setDev(data?.data || { configured: false, accounts: {}, message: data?.error || 'Status unavailable.' });
    } catch (err) {
      setDev({ configured: false, accounts: {}, message: err.message || 'Status unavailable.' });
    }
  };

  useEffect(() => { loadStatus(); }, []);

  const handleDraft = async () => {
    setBusy(true); setResult(null);
    try {
      const data = await executeTool('github_integration', { action: 'draft_commit' }, { sessionId: 'dev_power' });
      if (data?.data?.draft) setDraft(data.data.draft);
      setResult({ ok: true, text: data?.data?.message || 'No draft — clean tree.' });
    } catch (err) {
      setResult({ ok: false, text: err.message || 'Draft unavailable.' });
    } finally { setBusy(false); }
  };

  const handleCommitPush = async () => {
    if (!draft.trim()) { setResult({ ok: false, text: 'Draft or write a commit message first.' }); return; }
    setBusy(true);
    try {
      const data = await executeToolWithConfirmation('github_integration',
        { action: 'commit_push', commit_message: draft.trim(), account }, 'dev_power');
      const text = data?.data?.message || data?.message || data?.error || 'Push result unknown.';
      setResult({ ok: Boolean(data?.success), text });
      if (data?.success) loadStatus();
    } catch (err) {
      setResult({ ok: false, text: err.message || 'Push failed.' });
    } finally { setBusy(false); }
  };

  const accounts = dev?.accounts || {};
  return (
    <div className="uw-section" data-testid="dev-power">
      <div className="uw-section-title"><span>Dev power — GitHub</span>
        <button type="button" onClick={loadStatus} className="uw-btn uw-btn-ghost uw-btn-sm">Refresh</button>
      </div>
      <div className="uw-btn-row" role="group" aria-label="GitHub accounts">
        {[1, 2].map((index) => {
          const info = accounts[`account_${index}`] || {};
          return (
            <button key={index} type="button"
              onClick={() => setAccount(index)}
              aria-pressed={account === index}
              className={account === index ? 'uw-pill uw-pill-ok' : 'uw-pill uw-pill-muted'}
              style={{ opacity: info.configured ? 1 : 0.45 }}
              title={info.configured ? `Account ${index}: ${info.username || 'configured'}` : `Account ${index}: no GITHUB_TOKEN_${index} in .env`}>
              {index} · {info.username || (info.configured ? 'configured' : 'not set')}
            </button>
          );
        })}
      </div>
      <p className="uw-meta">{dev ? dev.message : 'Reading real account state…'}</p>
      <div className="uw-btn-row">
        <button type="button" onClick={handleDraft} disabled={busy} className="uw-btn uw-btn-ghost uw-btn-sm">Draft message</button>
      </div>
      <textarea value={draft} onChange={(event) => setDraft(event.target.value)} rows={3}
        placeholder="Draft a commit message from the real working tree, then edit it."
        aria-label="Commit message" className="uw-input" style={{ width: '100%' }} />
      <div className="uw-btn-row">
        <button type="button" onClick={handleCommitPush} disabled={busy || !draft.trim()}
          className="uw-btn uw-btn-sm" title="Level-2 action — confirmation required, pushes to GitHub with the chosen account">
          Commit &amp; push (account {account})
        </button>
      </div>
      {result && <p role="status" style={{ color: result.ok ? '#6ee7b7' : '#fda4af', overflowWrap: 'anywhere' }}>{result.text}</p>}
      <p className="uw-meta">status: {status?.branch || 'unavailable'} · nothing is pushed without your confirmation</p>
    </div>
  );
}

function _GitStatusView({ data, repositoryPath, setRepositoryPath, load }) {
  const files = data.uncommitted_files || [];
  return (
    <div className="space-y-4 font-mono text-[10px]">
      <RepositoryInput value={repositoryPath} onChange={setRepositoryPath} onSubmit={load} />
      <div className="uw-section">
        <div className="uw-section-title"><span>Active branch</span>
          <button type="button" onClick={load} className="uw-btn uw-btn-ghost uw-btn-sm">Refresh</button>
        </div>
        <p className="uw-value" style={{ fontSize: 16, color: '#7dd3fc' }}>⎇ {data.branch || 'Not reported'}</p>
      </div>
      <div className="uw-section">
        <div className="uw-section-title"><span>Uncommitted changes</span><span className="uw-muted">{files.length || ''}</span></div>
        {files.length === 0 ? (
          <p className="uw-empty">Git reported no uncommitted files. Clean tree.</p>
        ) : (
          <div className="uw-list">
            {files.map((file) => (
              <div key={file} className="uw-item">
                <span className="uw-item-title" style={{ color: '#fbbf24', fontSize: 10, overflowWrap: 'anywhere' }}>{file}</span>
                <span className="uw-pill uw-pill-warn">changed</span>
              </div>
            ))}
          </div>
        )}
      </div>
      <p className="uw-meta" style={{ marginTop: 6, overflowWrap: 'anywhere' }}>HEAD: {data.last_commit || 'Not reported'}</p>
    </div>
  );
}

function RepositoryInput({ value, onChange, onSubmit }) {
  return (
    <form onSubmit={(event) => { event.preventDefault(); onSubmit(); }} className="uw-btn-row">
      <input value={value} onChange={(event) => onChange(event.target.value)} placeholder="approved repository path"
        aria-label="Repository path" className="uw-input" style={{ flex: 1, minWidth: 0 }} />
      <button type="submit" className="uw-btn uw-btn-primary">Load</button>
    </form>
  );
}
