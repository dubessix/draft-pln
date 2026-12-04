import React, { useEffect, useState } from 'react';
import { CloudSun, RefreshCw, Search } from 'lucide-react';
import { executeTool } from '../../api';

const DEFAULT_PLACE = 'Howrah · West Bengal';

/** Displays only live Open-Meteo values returned by the backend. City is searchable. */
export default function WeatherWidget() {
  const [weather, setWeather] = useState(null);
  const [status, setStatus] = useState('loading');
  const [error, setError] = useState('');
  const [city, setCity] = useState('');
  const [lastQuery, setLastQuery] = useState('');

  const load = async (place = '') => {
    setStatus('loading');
    setError('');
    try {
      const result = await executeTool(
        'weather_tool',
        place.trim() ? { city: place.trim() } : {},
        { sessionId: 'weather_widget' },
      );
      if (!result.success) throw new Error(result.error || 'Live weather unavailable.');
      setWeather(result.data);
      setLastQuery(place.trim());
      setStatus('ready');
    } catch (err) {
      setWeather(null);
      setStatus('unavailable');
      setError(err.message || 'Live weather unavailable.');
    }
  };

  useEffect(() => { load(); }, []);

  const submit = (event) => {
    event.preventDefault();
    if (city.trim() && city.trim() !== lastQuery) load(city);
  };

  const location = weather?.location || lastQuery || DEFAULT_PLACE;

  return (
    <div className="flex flex-col gap-2.5">
      <form onSubmit={submit} className="uw-btn-row" role="search">
        <input
          value={city}
          onChange={(event) => setCity(event.target.value)}
          placeholder="Search any city…"
          aria-label="Weather city"
          className="uw-input"
          style={{ flex: 1, minWidth: 0 }}
          maxLength={120}
        />
        <button type="submit" className="uw-btn uw-btn-primary uw-btn-sm" disabled={!city.trim()} aria-label="Check weather">
          <Search size={12} aria-hidden="true" /> Check
        </button>
        <button type="button" className="uw-btn uw-btn-ghost uw-btn-sm" onClick={() => load(lastQuery)} aria-label="Refresh weather">
          <RefreshCw size={12} aria-hidden="true" />
        </button>
      </form>

      {status === 'loading' && <p className="uw-loading">Requesting live weather…</p>}

      {status === 'unavailable' && (
        <div className="uw-error" role="alert">
          <p>Unavailable: {error}</p>
          <p className="uw-muted-text" style={{ color: 'rgba(251,191,36,0.6)' }}>No estimate or cached forecast was substituted.</p>
          <button type="button" className="uw-btn uw-btn-ghost uw-btn-sm" style={{ marginTop: 6 }} onClick={() => load(lastQuery)}>Retry</button>
        </div>
      )}

      {weather && (
        <>
          <div className="uw-section">
            <div className="uw-section-title">
              <span className="flex items-center gap-1.5"><CloudSun size={12} aria-hidden="true" /> Now · {location}</span>
              <span className="uw-pill uw-pill-ok">{weather.source || 'live'}</span>
            </div>
            <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', gap: 10 }}>
              <div>
                <p className="uw-value" style={{ fontSize: 26, lineHeight: 1.1 }}>{weather.temp}</p>
                <p className="uw-muted-text" style={{ color: '#fbbf24' }}>{weather.condition}</p>
              </div>
              <div className="text-right">
                <p className="uw-meta">Wind {weather.windspeed}</p>
                <p className="uw-meta">{weather.observed_at || 'time not reported'}</p>
              </div>
            </div>
          </div>

          <HourlyStrip hourly={weather.hourly || []} />
          <WeeklyList weekly={weather.weekly || []} />
        </>
      )}
    </div>
  );
}

function HourlyStrip({ hourly }) {
  return (
    <div className="uw-section">
      <div className="uw-section-title"><span>Next hours</span><span className="uw-muted">{hourly.length ? `${hourly.length} values` : ''}</span></div>
      {hourly.length ? (
        <div className="uw-tiles" style={{ gridTemplateColumns: 'repeat(auto-fit, minmax(72px, 1fr))' }}>
          {hourly.map((item) => (
            <div key={item.time} className="uw-tile" style={{ textAlign: 'center', padding: 8 }}>
              <span className="uw-meta" style={{ display: 'block' }}>{String(item.time).replace('T', ' ')}</span>
              <span className="uw-tile-value" style={{ fontSize: 13 }}>{item.temp}</span>
              <span className="uw-tile-sub" style={{ display: 'block' }}>{item.condition}</span>
            </div>
          ))}
        </div>
      ) : <p className="uw-empty">Provider returned no upcoming hourly values.</p>}
    </div>
  );
}

function WeeklyList({ weekly }) {
  return (
    <div className="uw-section">
      <div className="uw-section-title"><span>Daily forecast</span></div>
      {weekly.length ? (
        <div className="uw-list">
          {weekly.map((item) => (
            <div key={item.date || item.day} className="uw-item">
              <span className="uw-item-title" style={{ width: 64 }}>{item.day}</span>
              <span className="uw-item-sub" style={{ flex: 1, textAlign: 'center' }}>{item.cond}</span>
              <span className="uw-item-title" style={{ color: '#7dd3fc' }}>{item.temp}</span>
            </div>
          ))}
        </div>
      ) : <p className="uw-empty">Provider returned no daily values.</p>}
    </div>
  );
}
