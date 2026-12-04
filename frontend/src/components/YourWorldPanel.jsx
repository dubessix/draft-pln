import React, { useEffect, useState, useCallback } from 'react';
import { ArrowUpRight, RefreshCw } from 'lucide-react';
import LeftPanel from './LeftPanel';
import { executeTool } from '../api';

/**
 * YourWorldPanel — the left column of the ref layout.
 *  YOUR WORLD (default): Zora's real daily picks from GET /api/your_world plus
 *  a real glance at open tasks. Tap a pick → it is asked in the chat through
 *  the same `ultron:ask` transport the DailyBriefingWidget uses.
 *  SYSTEM: the existing LeftPanel (unchanged).
 * Everything shown comes from the real backend; honest empty and offline states.
 */

const VOICE_NAMES = { ultron: 'Ultron', zora: 'Zora' };

export default function YourWorldPanel({ systemMetrics, backendStatus, activePersonality = 'ultron' }) {
  const [tab, setTab] = useState('world');
  const tabsRef = React.useRef(null);
  const selectTab = (event, index) => {
    const direction = event.key === 'ArrowRight' ? 1 : event.key === 'ArrowLeft' ? -1 : 0;
    if (!direction && !['Home', 'End'].includes(event.key)) return;
    event.preventDefault();
    const order = ['world', 'system'];
    const next = event.key === 'Home' ? 0 : event.key === 'End' ? order.length - 1 : (index + direction + order.length) % order.length;
    setTab(order[next]);
    event.currentTarget.parentElement.children[next].focus();
  };
  const [world, setWorld] = useState(null); // { picks, note, generated_at }
  const [loadState, setLoadState] = useState('loading'); // loading | ready | offline
  const [glance, setGlance] = useState(null); // { open, next } — real task glance

  const loadWorld = useCallback(async () => {
    setLoadState('loading');
    try {
      const data = await fetch('/api/your_world').then((r) => r.json());
      if (!data?.success) throw new Error(data?.error || 'unavailable');
      setWorld(data.data || { picks: [], note: null });
      setLoadState('ready');
    } catch (_error) {
      setWorld({ picks: [], note: null });
      setLoadState('offline');
    }
  }, []);

  const loadGlance = useCallback(async () => {
    try {
      const data = await executeTool('manage_task', { action: 'list' }, { sessionId: 'your_world_glance' });
      const tasks = Array.isArray(data?.data?.tasks) ? data.data.tasks : [];
      const open = tasks.filter((t) => (t.status || 'todo') !== 'done');
      const withDue = open
        .filter((t) => t.due_date)
        .sort((a, b) => String(a.due_date).localeCompare(String(b.due_date)));
      setGlance({
        open: open.length,
        next: withDue[0]?.title || null,
        project: open[0]?.project_name || null,
      });
    } catch (_error) {
      setGlance(null); // honest: no glance when the backend says no
    }
  }, []);

  useEffect(() => {
    loadWorld();
    loadGlance();
  }, [loadWorld, loadGlance]);

  const askAbout = (topic) => {
    window.dispatchEvent(new CustomEvent('ultron:ask', { detail: { text: `Tell me about ${topic}` } }));
  };

  const assistantName = VOICE_NAMES[activePersonality] || 'Ultron';
  const picks = Array.isArray(world?.picks) ? world.picks.slice(0, 3) : [];
  const dayLabel = (() => {
    try {
      return new Date().toLocaleDateString(undefined, { weekday: 'long', day: 'numeric', month: 'long' });
    } catch (_error) {
      return '';
    }
  })();

  return (
    <aside className="workspace-sidebar" aria-label="Your world and system sidebar">
      <div className="sidebar-tabs" role="tablist" aria-label="Sidebar sections" ref={tabsRef}>
        <button role="tab" aria-selected={tab === 'world'} tabIndex={tab === 'world' ? 0 : -1}
          onKeyDown={(event) => selectTab(event, 0)} onClick={() => setTab('world')}>Your World</button>
        <button role="tab" aria-selected={tab === 'system'} tabIndex={tab === 'system' ? 0 : -1}
          onKeyDown={(event) => selectTab(event, 1)} onClick={() => setTab('system')}>System</button>
      </div>

      {tab === 'system' ? (
        <LeftPanel systemMetrics={systemMetrics} backendStatus={backendStatus} />
      ) : (
        <div className="sidebar-content" role="tabpanel" aria-label="Your world" tabIndex={0}>
          <div className="flex items-center justify-between">
            <div>
              <p className="text-[8px] uppercase tracking-[0.18em] text-white/35">{dayLabel}</p>
              <h2 className="text-[13px] font-bold tracking-wide text-white/90">
                Three things for you today
              </h2>
            </div>
            <button
              type="button"
              onClick={loadWorld}
              aria-label="Refresh your world picks"
              title="Ask again for fresh picks"
              className="flex h-7 w-7 items-center justify-center rounded-md border border-white/[0.08] text-white/45 transition hover:border-white/20 hover:text-white/80"
            >
              <RefreshCw size={12} strokeWidth={1.8} className={loadState === 'loading' ? 'animate-spin' : ''} aria-hidden="true" />
            </button>
          </div>
          <p className="mt-0.5 text-[9px] text-white/40">Picked from your memories, found on your machine.</p>

          <div className="mt-3 space-y-2.5">
            {loadState === 'loading' && (
              <p className="rounded-lg border border-white/[0.06] bg-black/20 px-3 py-3 text-[10px] text-white/40">
                Listening for what matters…
              </p>
            )}
            {loadState === 'offline' && (
              <p className="rounded-lg border border-amber-400/20 bg-amber-500/[0.05] px-3 py-3 text-[10px] text-amber-200/80">
                The backend is not reachable, so the picks are empty right now.
              </p>
            )}
            {loadState === 'ready' && picks.length === 0 && (
              <p className="rounded-lg border border-white/[0.06] bg-black/20 px-3 py-3 text-[10px] leading-relaxed text-white/45">
                {world?.note || 'Nothing to pick from yet — talk to me and I will have things to bring up.'}
              </p>
            )}
            {loadState === 'ready' && picks.map((pick) => (
              <button
                key={`${pick.source}-${pick.topic}`}
                type="button"
                onClick={() => askAbout(pick.topic)}
                className="group block w-full rounded-xl border border-white/[0.07] bg-black/25 p-3 text-left transition hover:border-white/[0.16] hover:bg-black/40"
                title={`Ask ${assistantName} about this`}
              >
                <span className="flex items-center justify-between text-[8px] font-bold uppercase tracking-[0.16em] text-emerald-300/80">
                  {pick.label || 'From your world'}
                  <ArrowUpRight size={11} strokeWidth={1.8} className="text-white/25 transition group-hover:text-emerald-300" aria-hidden="true" />
                </span>
                <span className="mt-1.5 block break-words text-[11px] leading-relaxed text-white/85">{pick.line}</span>
              </button>
            ))}
            {loadState === 'ready' && picks.length > 0 && (
              <p className="text-[9px] text-white/35">◌ Tap one to talk about it</p>
            )}
          </div>

          <div className="mt-5">
            <p className="text-[8px] font-bold uppercase tracking-[0.18em] text-white/35">Today's glance</p>
            <div className="mt-2 grid grid-cols-2 gap-2.5">
              <div className="rounded-xl border border-white/[0.06] bg-black/25 px-3 py-2.5">
                <span className="block text-[7px] uppercase tracking-widest text-white/35">Open tasks</span>
                <span className="mt-1 block text-[15px] font-bold text-violet-300">
                  {glance ? glance.open : '—'}
                </span>
              </div>
              <div className="min-w-0 rounded-xl border border-white/[0.06] bg-black/25 px-3 py-2.5">
                <span className="block text-[7px] uppercase tracking-widest text-white/35">Next up</span>
                <span className="mt-1 block truncate text-[10px] font-bold text-emerald-300" title={glance?.next || undefined}>
                  {glance ? (glance.next || 'Nothing due') : '—'}
                </span>
              </div>
            </div>
            {!glance && (
              <p className="mt-1.5 text-[8px] text-white/30">Task glance arrives when the backend responds.</p>
            )}
          </div>
        </div>
      )}
    </aside>
  );
}
