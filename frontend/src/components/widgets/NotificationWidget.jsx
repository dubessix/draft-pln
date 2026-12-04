import React, { useEffect, useState } from 'react';
import { executeTool } from '../../api';

/** Shows persisted reminder/alarm records; no sample notifications are inserted. */
export default function NotificationWidget() {
  const [alerts, setAlerts] = useState([]);
  const [status, setStatus] = useState('loading');
  const [error, setError] = useState('');

  const load = async () => {
    setStatus('loading');
    setError('');
    try {
      const result = await executeTool('manage_reminder', { action: 'list' });
      if (!result.success) throw new Error(result.error || 'Reminder notifications unavailable.');
      setAlerts(result.data.reminders || []);
      setStatus('ready');
    } catch (err) {
      setAlerts([]);
      setStatus('unavailable');
      setError(err.message || 'Reminder notifications unavailable.');
    }
  };

  useEffect(() => { load(); }, []);

  return (
    <div className="flex flex-col gap-2.5">
      <div className="uw-section-title">
        <span>Persisted reminders & alarms</span>
        <button type="button" onClick={load} className="uw-btn uw-btn-ghost uw-btn-sm">Refresh</button>
      </div>
      {status === 'loading' && <p className="uw-loading" role="status">Loading local records…</p>}
      {status === 'unavailable' && <p className="uw-error" role="alert">Unavailable: {error}</p>}
      {status === 'ready' && alerts.length === 0 && (
        <p className="uw-empty">No reminder or alarm records are currently stored.</p>
      )}
      <div className="uw-list" style={{ maxHeight: 190, overflowY: 'auto' }}>
        {alerts.map((alert) => (
          <div key={alert.id} className="uw-item" style={{ flexDirection: 'column', alignItems: 'stretch' }}>
            <div className="flex justify-between items-center">
              <span className="uw-item-title">{alert.title}</span>
              <span className="uw-pill">{alert.type}</span>
            </div>
            {alert.description && <p className="uw-item-sub">{alert.description}</p>}
            <span className="uw-meta">Target: {formatTime(alert.target_time)}</span>
            <span className={`text-[6px] uppercase tracking-widest font-bold mt-1 inline-block px-1 rounded-sm w-fit ${
              alert.status === 'triggered' ? 'bg-rose-500/10 text-rose-400' : 'bg-sky-500/10 text-sky-300'
            }`}>{alert.status}</span>
          </div>
        ))}
      </div>
    </div>
  );
}

function formatTime(value) {
  if (!value) return 'Not reported';
  const parsed = new Date(value);
  return Number.isNaN(parsed.getTime()) ? value : parsed.toLocaleString();
}
