import React, { useState } from 'react';

const escapeXml = value => String(value).replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&apos;' }[c]));
export function diagramSvg(lines) {
  const labels = lines.split('\n').map(s => s.trim()).filter(Boolean).slice(0, 12).map(s => s.slice(0, 80));
  const height = Math.max(80, labels.length * 78);
  const blocks = labels.map((label, index) => {
    const y = 10 + index * 78;
    const arrow = index < labels.length - 1 ? `<path d="M 200 ${y + 46} v 25 m -5 -7 l 5 7 l 5 -7" stroke="#83b9b0" fill="none"/>` : '';
    return `<rect x="30" y="${y}" width="340" height="46" rx="8" fill="#102a32" stroke="#6aa69e"/><text x="200" y="${y + 28}" fill="#e6f6f3" text-anchor="middle" font-family="sans-serif" font-size="14">${escapeXml(label)}</text>${arrow}`;
  }).join('');
  return `<svg xmlns="http://www.w3.org/2000/svg" width="400" height="${height}" viewBox="0 0 400 ${height}"><rect width="100%" height="100%" fill="#09141b"/>${blocks}</svg>`;
}
function download(name, text, type) {
  const url = URL.createObjectURL(new Blob([text], { type }));
  const link = document.createElement('a'); link.href = url; link.download = name; document.body.appendChild(link); link.click(); link.remove();
  setTimeout(() => URL.revokeObjectURL(url), 1000);
}

function LocalDraftControls({ label, storageKey, value, onRestore }) {
  const [message, setMessage] = useState('');
  const save = () => {
    try {
      if (localStorage.getItem(storageKey) !== null && !window.confirm(`Replace the saved ${label.toLowerCase()} on this browser?`)) return;
      localStorage.setItem(storageKey, value);
      setMessage('Saved in this browser on this device.');
    } catch { setMessage('Browser storage unavailable or full. Your current draft is unchanged.'); }
  };
  const restore = () => {
    try {
      const saved = localStorage.getItem(storageKey);
      if (saved === null) { setMessage('No saved draft was found in this browser.'); return; }
      if (value && !window.confirm('Replace the current unsaved draft with the saved draft?')) return;
      onRestore(saved); setMessage('Saved browser draft restored.');
    } catch { setMessage('Browser storage is unavailable. Your current draft is unchanged.'); }
  };
  return <div><button type="button" className="workspace-action" disabled={!value.trim()} onClick={save}>Save {label} in browser</button><button type="button" className="workspace-action" onClick={restore}>Restore saved {label.toLowerCase()}</button><p className="workspace-hint">Browser storage is local to this browser profile and is not encrypted by Ultron. Do not save secrets. It is not a project file or backup.</p>{message && <p role="status">{message}</p>}</div>;
}

function OpenTextFile({ label, current, onOpen, limit = 1024 * 1024 }) {
  const [message, setMessage] = useState('');
  const open = async (event) => {
    const file = event.target.files?.[0];
    event.target.value = '';
    if (!file) return;
    if (file.size > limit) { setMessage('File is too large. The current draft is unchanged.'); return; }
    if (current && !window.confirm('Replace the current draft with the selected file?')) return;
    try {
      const text = await file.text();
      if (text.includes('\0')) { setMessage('This is not a supported plain text file.'); return; }
      onOpen(text); setMessage(`Opened ${file.name} in this editor; original file was not changed.`);
    } catch { setMessage('Could not read the selected file. The current draft is unchanged.'); }
  };
  return <div><label htmlFor={`open-${label}`}>Open {label.toLowerCase()} text file</label><input id={`open-${label}`} type="file" accept=".txt,.md,text/plain,text/markdown" onChange={open} />{message && <p role="status">{message}</p>}</div>;
}

export function DiagramDraft() {
  const [source, setSource] = useState('');
  const labels = source.split('\n').map(s => s.trim()).filter(Boolean).slice(0, 12).map(s => s.slice(0, 80));
  return <div className="draft-workspace">
    <p>Enter one step per line (up to 12). This creates a simple sequential diagram locally; it does not inspect or generate your project architecture.</p>
    <label htmlFor="diagram-steps">Diagram steps</label>
    <textarea id="diagram-steps" value={source} maxLength={1000} onChange={e => setSource(e.target.value)} placeholder={'Example: Request\nReview\nBuild'} />
    {labels.length > 0 && <svg role="img" aria-label="Sequential diagram preview" viewBox={`0 0 400 ${Math.max(80, labels.length * 78)}`} className="draft-diagram">{labels.map((label, i) => <g key={i}><rect x="30" y={10+i*78} width="340" height="46" rx="8" fill="#102a32" stroke="#6aa69e"/><text x="200" y={38+i*78} textAnchor="middle" fill="#e6f6f3" fontSize="14">{label}</text>{i < labels.length-1 && <path d={`M 200 ${56+i*78} v 25 m -5 -7 l 5 7 l 5 -7`} stroke="#83b9b0" fill="none"/>}</g>)}</svg>}
    <button className="workspace-action" disabled={!labels.length} onClick={() => download('ultron-diagram.svg', diagramSvg(source), 'image/svg+xml')}>Download SVG</button>
    <button className="workspace-action" disabled={!labels.length} onClick={() => download('ultron-diagram-steps.txt', source, 'text/plain;charset=utf-8')}>Download editable steps</button>
    <OpenTextFile label="Diagram" current={source} onOpen={text => setSource(text.slice(0, 1000))} limit={1000} />
    <LocalDraftControls label="Diagram" storageKey="ultron.v3.diagramDraft" value={source} onRestore={setSource} />
    <p className="workspace-hint">Unsaved drafts are cleared when you reload. The browser chooses where downloads are saved.</p>
  </div>;
}
export function WritingDraft() {
  const [text, setText] = useState('');
  return <div className="draft-workspace"><p>Write or paste a draft here. This editor does not automatically save to a project; choose an explicit download or browser save.</p>
    <label htmlFor="writing-draft">Writing draft</label><textarea id="writing-draft" value={text} onChange={e => setText(e.target.value)} placeholder="Start writing…" />
    <button className="workspace-action" disabled={!text.trim()} onClick={() => download('ultron-draft.txt', text, 'text/plain;charset=utf-8')}>Download text</button>
    <OpenTextFile label="Draft" current={text} onOpen={setText} />
    <LocalDraftControls label="Draft" storageKey="ultron.v3.writingDraft" value={text} onRestore={setText} />
    <p className="workspace-hint">The browser controls the download destination. Reloading clears a draft that was not saved in this browser.</p>
  </div>;
}
