import React from 'react';

// Render only backend-provided safe metadata. Never expose the token or raw arguments.
export default function ApprovalCard({ action, busy, onApprove, onCancel }) {
  if (!action?.confirmation_token) return null;
  const fields = ['command', 'cwd', 'directory', 'filepath', 'folderpath', 'source_path', 'destination_path', 'action', 'task_id', 'project_name', 'url'];
  const summary = action.summary || {};
  return <section className="approval-card" aria-label="Action approval" aria-live="polite" aria-busy={Boolean(busy)}>
    <div className="approval-heading"><strong>{busy ? 'Action in progress' : 'Your approval is required'}</strong><span>{action.tool_id || 'Pending action'}</span></div>
    <p>{action.message || 'Review this exact action before continuing.'}</p>
    <dl>{fields.filter(key => typeof summary[key] === 'string').map(key => <React.Fragment key={key}><dt>{key.replaceAll('_', ' ')}</dt><dd>{summary[key]}</dd></React.Fragment>)}</dl>
    <p className="approval-hint">Approve this stored action once. You can say “yes” or “no” with the microphone enabled. Stop cannot undo completed changes.</p>
    <div className="approval-buttons"><button type="button" onClick={() => onApprove?.()} disabled={busy} aria-label="Yes, do it">{busy ? 'Waiting for outcome…' : 'Yes, do it'}</button><button type="button" onClick={() => onCancel?.()} disabled={busy} aria-label="No, cancel">No, cancel</button></div>
  </section>;
}
