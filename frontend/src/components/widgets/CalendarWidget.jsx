import React, { useState, useEffect, useCallback } from 'react';
import { CalendarDays, Sparkles, Trash2 } from 'lucide-react';
import { executeTool } from '../../api';

const CATEGORY_DOTS = {
  meeting: '#7dd3fc',
  personal: '#fbbf24',
  development: '#34d399',
  general: '#a78bfa',
};

/**
 * CalendarWidget — day planner backed by manage_calendar (SQLite).
 * Fully workable: add events with date+time, delete them, and ask the
 * smart-schedule solver for free 2-hour slots, then book one.
 */
export default function CalendarWidget() {
  const [events, setEvents] = useState([]);
  const [title, setTitle] = useState('');
  const [startTime, setStartTime] = useState('');
  const [endTime, setEndTime] = useState('');
  const [category, setCategory] = useState('work');
  const [suggestions, setSuggestions] = useState([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');

  const fetchEvents = useCallback(async () => {
    setError('');
    try {
      const data = await executeTool('manage_calendar', { action: 'list' }, { sessionId: 'calendar_widget' });
      if (!data.success) throw new Error(data.error || 'Calendar unavailable.');
      setEvents(data.data.events || []);
    } catch (err) {
      setEvents([]);
      setError(err.message || 'Calendar unavailable.');
    }
  }, []);

  useEffect(() => { fetchEvents(); }, [fetchEvents]);

  const handleAddEvent = async (event) => {
    event.preventDefault();
    if (!title.trim() || !startTime || !endTime) return;
    try {
      const data = await executeTool('manage_calendar', {
        action: 'create',
        title: title.trim(),
        start_time: startTime,
        end_time: endTime,
        category,
      }, { sessionId: 'calendar_widget' });
      if (!data.success) throw new Error(data.error || 'Event creation failed.');
      setTitle('');
      setStartTime('');
      setEndTime('');
      setError('');
      fetchEvents();
    } catch (err) {
      setError(err.message || 'Event creation failed.');
    }
  };

  const deleteEvent = async (id) => {
    try {
      const data = await executeTool('manage_calendar', { action: 'delete', event_id: id }, { sessionId: 'calendar_widget' });
      if (!data.success) throw new Error(data.error || 'Event deletion failed.');
      setError('');
      fetchEvents();
    } catch (err) {
      setError(err.message || 'Event deletion failed.');
    }
  };

  const getSmartFreeTime = async () => {
    setLoading(true);
    try {
      const data = await executeTool('manage_calendar', { action: 'smart_schedule', duration_hours: 2.0 }, { sessionId: 'calendar_widget' });
      if (!data.success) throw new Error(data.error || 'Smart schedule unavailable.');
      setSuggestions(data.data.suggestions || []);
      setError('');
    } catch (err) {
      setSuggestions([]);
      setError(err.message || 'Smart schedule unavailable.');
    } finally {
      setLoading(false);
    }
  };

  const bookSuggestedSlot = async (slot) => {
    if (!title.trim()) {
      setError('Enter an event title before booking a suggested slot.');
      return;
    }
    try {
      const data = await executeTool('manage_calendar', {
        action: 'create',
        title: title.trim(),
        start_time: slot.start_time,
        end_time: slot.end_time,
        category: 'development',
      }, { sessionId: 'calendar_widget' });
      if (!data.success) throw new Error(data.error || 'Suggested slot booking failed.');
      setSuggestions([]);
      setTitle('');
      setError('');
      fetchEvents();
    } catch (err) {
      setError(err.message || 'Suggested slot booking failed.');
    }
  };

  const formatTime = (isoString) => {
    try {
      const dt = new Date(isoString);
      return `${dt.toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })} · ${dt.toLocaleDateString([], { month: 'short', day: '2-digit' })}`;
    } catch {
      return isoString;
    }
  };

  return (
    <div className="flex flex-col gap-2.5">
      <div className="uw-section" style={{ padding: '8px 10px' }}>
        <div className="uw-section-title">
          <span className="flex items-center gap-1.5"><CalendarDays size={12} aria-hidden="true" /> Day planner</span>
          <button type="button" onClick={getSmartFreeTime} disabled={loading} className="uw-btn uw-btn-ghost uw-btn-sm">
            <Sparkles size={11} aria-hidden="true" /> {loading ? 'Solving…' : 'Find free slots'}
          </button>
        </div>

        <form onSubmit={handleAddEvent}>
          <label className="uw-label" htmlFor="event-title">Event</label>
          <input id="event-title" className="uw-input" value={title} onChange={(event) => setTitle(event.target.value)} placeholder="e.g. Project review" maxLength={160} />
          <div className="grid grid-cols-2 gap-2" style={{ marginTop: 6 }}>
            <div>
              <label className="uw-label" htmlFor="event-start">Starts</label>
              <input id="event-start" type="datetime-local" className="uw-input" value={startTime} onChange={(event) => setStartTime(event.target.value)} />
            </div>
            <div>
              <label className="uw-label" htmlFor="event-end">Ends</label>
              <input id="event-end" type="datetime-local" className="uw-input" value={endTime} onChange={(event) => setEndTime(event.target.value)} />
            </div>
          </div>
          <div className="uw-btn-row" style={{ marginTop: 8 }}>
            <select value={category} onChange={(event) => setCategory(event.target.value)} aria-label="Category" className="uw-select" style={{ width: 'auto' }}>
              <option value="work">Work</option>
              <option value="meeting">Meeting</option>
              <option value="personal">Personal</option>
              <option value="development">Development</option>
              <option value="general">General</option>
            </select>
            <button type="submit" disabled={!title.trim() || !startTime || !endTime} className="uw-btn uw-btn-primary" style={{ flex: 1 }}>
              Add to calendar
            </button>
          </div>
        </form>
      </div>

      {suggestions.length > 0 && (
        <div className="uw-section" style={{ borderColor: 'rgba(125,211,252,0.25)' }}>
          <div className="uw-section-title" style={{ color: '#7dd3fc' }}><span>Suggested 2-hour open slots</span></div>
          <div className="uw-list">
            {suggestions.map((slot, index) => (
              <div key={index} className="uw-item">
                <span className="uw-item-sub" style={{ flex: 1 }}>
                  {slot.day_string} @ {new Date(slot.start_time).toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })}
                </span>
                <button type="button" className="uw-btn uw-btn-primary uw-btn-sm" onClick={() => bookSuggestedSlot(slot)}>Book</button>
              </div>
            ))}
          </div>
        </div>
      )}

      {error && <p className="uw-error" role="alert">Unavailable: {error}</p>}

      <div className="uw-list">
        {!error && events.length === 0 ? (
          <p className="uw-empty">No events scheduled. Add your first one above.</p>
        ) : (
          events.map((item) => (
            <div key={item.id} className="uw-item">
              <div className="uw-item-main" style={{ display: 'flex', gap: 8, alignItems: 'flex-start' }}>
                <span
                  aria-hidden="true"
                  style={{ width: 7, height: 7, borderRadius: 99, marginTop: 5, flexShrink: 0, background: CATEGORY_DOTS[item.category] || CATEGORY_DOTS.general }}
                />
                <div style={{ minWidth: 0 }}>
                  <p className="uw-item-title">{item.title}</p>
                  <p className="uw-item-sub">{formatTime(item.start_time)} → {item.end_time ? formatTime(item.end_time) : '?'} · {item.category}</p>
                </div>
              </div>
              <div className="uw-item-actions">
                <button type="button" className="uw-btn uw-btn-danger uw-btn-sm" onClick={() => deleteEvent(item.id)} aria-label={`Delete event ${item.title}`} title="Delete event">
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
