import React, { useEffect, useState } from 'react';
import { api, executeTool } from '../../api';

/** Builds a briefing from local records and explicitly sourced live data. */
export default function DailyBriefingWidget() {
  const [status, setStatus] = useState('loading');
  const [briefing, setBriefing] = useState(null);
  const [error, setError] = useState('');
  // Cycle 5 (PH 5.3): her daily picks — tap one, talk about it.
  const [picks, setPicks] = useState(null);

  const fetchBriefing = async () => {
    setStatus('loading');
    setError('');
    try {
      const result = await executeTool('daily_briefing', {
        include_weather: true,
        include_tasks: true,
        include_schedule: true,
        include_news: true,
      });
      if (!result.success) throw new Error(result.error || 'Briefing unavailable.');
      setBriefing(result.data);
      setStatus('ready');
    } catch (err) {
      setBriefing(null);
      setStatus('unavailable');
      setError(err.message || 'Briefing unavailable.');
    }
  };

  const fetchPicks = async () => {
    try {
      const result = await api('/api/your_world');
      setPicks(result?.data || { picks: [], note: 'Your world is quiet right now.' });
    } catch (_err) {
      setPicks({ picks: [], note: 'Your world is quiet right now.' });
    }
  };

  useEffect(() => { fetchBriefing(); fetchPicks(); }, []);

  const askAbout = (topic) => {
    window.dispatchEvent(new CustomEvent('ultron:ask', {
      detail: { text: `Tell me about ${topic}` },
    }));
  };

  return (
    <div className="flex flex-col gap-2.5">
      <div className="uw-section-title">
        <span>Daily briefing</span>
        <span className={`uw-pill ${status === 'ready' ? 'uw-pill-ok' : status === 'unavailable' ? 'uw-pill-err' : ''}`}>
          {status === 'loading' ? 'compiling' : status === 'unavailable' ? 'unavailable' : 'ready'}
        </span>
        <button type="button" onClick={fetchBriefing} disabled={status === 'loading'} className="uw-btn uw-btn-ghost uw-btn-sm">Refresh</button>
      </div>

      {status === 'loading' && <p className="text-white/30 uppercase">Collecting local and live sources...</p>}
      {status === 'unavailable' && (
        <div className="space-y-2">
          <p className="uw-error" role="alert">Unavailable: {error}</p>
          <p className="text-white/30">No briefing values were substituted.</p>
        </div>
      )}
      {briefing && (
        <div className="space-y-3 flex-1 overflow-y-auto max-h-[240px] custom-scrollbar text-[9px]">
          <div className="bg-white/5 p-2 rounded-sm flex justify-between items-center border border-white/5">
            <div>
              <span className="text-white/40 block text-[7px]">DATE</span>
              <span className="font-bold text-[#7DD3FC]">{briefing.date}</span>
            </div>
            <div className="text-right max-w-[55%]">
              <span className="text-white/40 block text-[7px]">LIVE WEATHER</span>
              <span className="font-bold text-[#7DD3FC]">
                {briefing.weather?.available
                  ? `${briefing.weather.condition ? `${briefing.weather.condition[0].toUpperCase()}${briefing.weather.condition.slice(1)}, ` : ''}${briefing.weather.temperature}${briefing.weather.rain ? ' · rain later' : ''}`
                  : 'Unavailable — no estimate'}
              </span>
            </div>
          </div>
          <div className="bg-white/[0.01] border border-white/5 p-3 rounded-sm leading-relaxed whitespace-pre-wrap text-white/80">
            {briefing.briefing_text}
          </div>
          <p className="text-[7px] text-white/30 uppercase">
            News status: {briefing.news?.available ? `${briefing.news.items.length} sourced result(s)` : 'unavailable'}
          </p>
        </div>
      )}

      {/* Cycle 5: her daily picks — three honest tappables from real local data */}
      {picks && (
        <div className="space-y-1.5">
          <div className="uw-section-title">
            <span>Your world · Zora</span>
            <span className="uw-pill uw-pill-ok">{picks.picks?.length || 0} picks</span>
          </div>
          {picks.picks?.length > 0 ? (
            picks.picks.map((pick) => (
              <button
                key={`${pick.source}-${pick.topic}`}
                type="button"
                onClick={() => askAbout(pick.topic)}
                className="w-full text-left bg-white/5 border border-white/5 p-2 rounded-sm hover:bg-white/10 transition-colors"
                title="Tap and talk about it"
              >
                <span className="text-[7px] uppercase tracking-widest text-white/40 block">{pick.label}</span>
                <span className="text-[10px] text-white/85">{pick.line}</span>
              </button>
            ))
          ) : (
            <p className="text-white/30 text-[9px]">{picks.note || 'Nothing to pick from yet.'}</p>
          )}
        </div>
      )}
    </div>
  );
}
