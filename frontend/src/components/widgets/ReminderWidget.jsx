import React, { useState, useEffect, useCallback } from 'react';
import { AlarmClock, BellOff, Clock3, Pause, Trash2 } from 'lucide-react';
import { executeTool } from '../../api';

const STATUS_PILLS = {
  pending: 'uw-pill uw-pill-ok',
  snoozed: 'uw-pill uw-pill-warn',
  triggered: 'uw-pill uw-pill-err',
};

/**
 * ReminderWidget — alarms & reminders backed by manage_reminder (SQLite).
 * Fully workable: create reminders/alarms with natural times ("10m", "6 pm"),
 * snooze, dismiss, delete. Auto-refreshes every 5 seconds.
 */
export default function ReminderWidget() {
  const [reminders, setReminders] = useState([]);
  const [title, setTitle] = useState('');
  const [type, setType] = useState('reminder');
  const [targetTime, setTargetTime] = useState('10m');
  const [recurrence, setRecurrence] = useState('one_time');
  const [loading, setLoading] = useState(false);
  const [listAvailable, setListAvailable] = useState(null);
  const [message, setMessage] = useState(null);

  const fetchReminders = useCallback(async () => {
    try {
      const data = await executeTool('manage_reminder', { action: 'list' }, { sessionId: 'reminder_widget' });
      if (!data.success) throw new Error(data.error || 'Scheduler unavailable.');
      setReminders(data.data.reminders || data.data.items || []);
      setListAvailable(true);
    } catch {
      setReminders([]);
      setListAvailable(false);
    }
  }, []);

  useEffect(() => {
    fetchReminders();
    const interval = setInterval(fetchReminders, 5000);
    return () => clearInterval(interval);
  }, [fetchReminders]);

  const handleCreate = async (event) => {
    event.preventDefault();
    if (!title.trim() || !targetTime.trim()) return;
    setLoading(true);
    setMessage(null);
    try {
      const data = await executeTool('manage_reminder', {
        action: 'create',
        type,
        title: title.trim(),
        target_time: targetTime.trim(),
        recurrence,
      }, { sessionId: 'reminder_widget' });
      if (!data.success) throw new Error(data.error || 'Failed to create alert.');
      setTitle('');
      setMessage({ text: data.data?.message || 'Alert scheduled successfully!', kind: 'ok' });
      fetchReminders();
    } catch (err) {
      setMessage({ text: err.message || 'Failed to create alert.', kind: 'error' });
    } finally {
      setLoading(false);
    }
  };

  const handleAction = async (action, id) => {
    try {
      const data = await executeTool('manage_reminder', { action, reminder_id: id }, { sessionId: 'reminder_widget' });
      if (!data.success) throw new Error(data.error || `${action} failed.`);
      setMessage(null);
      fetchReminders();
    } catch (err) {
      setMessage({ text: err.message || `${action} failed.`, kind: 'error' });
    }
  };

  const formatTime = (isoString) => {
    try {
      const dt = new Date(isoString);
      return dt.toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' });
    } catch {
      return isoString;
    }
  };

  const pending = reminders.filter((item) => item.status === 'pending' || item.status === 'snoozed').length;

  return (
    <div className="flex flex-col gap-2.5">
      <div className="uw-section" style={{ padding: '8px 10px' }}>
        <div className="uw-section-title">
          <span className="flex items-center gap-1.5"><Clock3 size={12} aria-hidden="true" /> Scheduler</span>
          <span className={`uw-pill ${listAvailable === true ? 'uw-pill-ok' : listAvailable === false ? 'uw-pill-err' : ''}`}>
            {listAvailable === true ? `${pending} pending` : listAvailable === false ? 'unavailable' : 'loading'}
          </span>
        </div>

        <form onSubmit={handleCreate}>
          <label className="uw-label" htmlFor="reminder-title">What should I remind you about?</label>
          <input
            id="reminder-title"
            className="uw-input"
            value={title}
            onChange={(event) => setTitle(event.target.value)}
            placeholder="e.g. Commit code"
            maxLength={160}
          />
          <div className="grid grid-cols-3 gap-2" style={{ marginTop: 6 }}>
            <div>
              <label className="uw-label" htmlFor="reminder-when">When</label>
              <input id="reminder-when" className="uw-input" value={targetTime} onChange={(event) => setTargetTime(event.target.value)} placeholder="10m · 6pm" maxLength={40} />
            </div>
            <div>
              <label className="uw-label" htmlFor="reminder-type">Type</label>
              <select id="reminder-type" className="uw-select" value={type} onChange={(event) => setType(event.target.value)}>
                <option value="reminder">Reminder</option>
                <option value="alarm">Alarm</option>
              </select>
            </div>
            <div>
              <label className="uw-label" htmlFor="reminder-repeat">Repeat</label>
              <select id="reminder-repeat" className="uw-select" value={recurrence} onChange={(event) => setRecurrence(event.target.value)}>
                <option value="one_time">Once</option>
                <option value="daily">Daily</option>
                <option value="weekly">Weekly</option>
              </select>
            </div>
          </div>
          <button type="submit" disabled={loading || !title.trim() || !targetTime.trim()} className="uw-btn uw-btn-primary" style={{ width: '100%', marginTop: 8 }}>
            <AlarmClock size={12} aria-hidden="true" /> {loading ? 'Scheduling…' : 'Set alert'}
          </button>
        </form>
      </div>

      {message && (
        <p className={message.kind === 'ok' ? 'uw-status' : 'uw-error'} role="status">{message.text}</p>
      )}

      <div className="uw-list">
        <span className="uw-label" style={{ marginTop: 0 }}>Upcoming triggers</span>
        {listAvailable === true && reminders.length === 0 ? (
          <p className="uw-empty">No active schedules. Set one above — natural times work ("10m", "tomorrow 9am").</p>
        ) : (
          reminders.map((rem) => (
            <div key={rem.id} className="uw-item" style={rem.status === 'triggered' ? { borderColor: 'rgba(244,63,94,0.4)' } : undefined}>
              <div className="uw-item-main">
                <div className="flex items-center gap-1.5" style={{ flexWrap: 'wrap' }}>
                  <span className="uw-item-title" style={{ display: 'flex', alignItems: 'center', gap: 5 }}>
                    <span
                      aria-hidden="true"
                      style={{ width: 6, height: 6, borderRadius: 99, background: rem.type === 'alarm' ? '#fb7185' : '#7dd3fc', display: 'inline-block' }}
                    />
                    {rem.title}
                  </span>
                  <span className={STATUS_PILLS[rem.status] || 'uw-pill'}>{rem.status}</span>
                  {rem.recurrence && rem.recurrence !== 'one_time' && <span className="uw-pill uw-pill-info">{rem.recurrence}</span>}
                </div>
                <p className="uw-item-sub">Target: {formatTime(rem.target_time)} · {rem.type}</p>
              </div>
              <div className="uw-item-actions">
                {rem.status === 'triggered' ? (
                  <>
                    <button type="button" className="uw-btn uw-btn-ghost uw-btn-sm" onClick={() => handleAction('snooze', rem.id)} aria-label={`Snooze ${rem.title}`} title="Snooze 5m">
                      <Pause size={11} aria-hidden="true" />
                    </button>
                    <button type="button" className="uw-btn uw-btn-ghost uw-btn-sm" onClick={() => handleAction('dismiss', rem.id)} aria-label={`Dismiss ${rem.title}`} title="Dismiss">
                      <BellOff size={11} aria-hidden="true" />
                    </button>
                  </>
                ) : null}
                <button type="button" className="uw-btn uw-btn-danger uw-btn-sm" onClick={() => handleAction('delete', rem.id)} aria-label={`Delete ${rem.title}`} title="Delete">
                  <Trash2 size={11} aria-hidden="true" />
                </button>
              </div>
            </div>
          ))
        )}
      </div>
    </div>
  );
}
