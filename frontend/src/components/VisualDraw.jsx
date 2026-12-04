import React, { useEffect, useRef, useState } from 'react';
import { executeTool } from '../api';

/**
 * VisualDraw — Batch V: the Visual Hub draws charts, flowcharts and plans
 * from REAL data while he asks. SVG only — no three.js, no GPU-heavy tricks.
 *
 * Real sources (never invented):
 *   - plan   : open tasks from manage_task (a goal-to-work flowchart)
 *   - load   : task counts by priority from manage_task
 *   - pulse  : live CPU/RAM sampled from the real /api/health poll
 *   - graph  : the existing semantic code graph widget (already built)
 * Honest collecting/empty states when the backend has nothing yet.
 */

const BAR_COLORS = { high: '#fb7185', medium: '#f59e0b', low: '#38bdf8', none: '#94a3b8' };

export default function VisualDraw({ toggleWidget }) {
  const [view, setView] = useState(null); // null | 'plan' | 'load' | 'pulse'
  const [tasks, setTasks] = useState(null);
  const [note, setNote] = useState('');
  const [pulse, setPulse] = useState([]); // [{ cpu, ram }]
  const pulseTimer = useRef(null);

  const loadTasks = async () => {
    try {
      const data = await executeTool('manage_task', { action: 'list' }, { sessionId: 'visual_draw' });
      setTasks(Array.isArray(data?.data?.tasks) ? data.data.tasks : []);
    } catch (_error) {
      setTasks([]); // honest: no drawing without real data
    }
  };

  useEffect(() => {
    if (view === 'plan' || view === 'load') loadTasks();
    if (view === 'pulse') {
      setPulse([]);
      const sample = async () => {
        try {
          const data = await fetch('/api/health').then((r) => r.json());
          const sys = data?.system || data?.data?.system || {};
          const cpu = typeof sys.cpu_percent === 'number' ? sys.cpu_percent
            : typeof data?.cpu_percent === 'number' ? data.cpu_percent : null;
          const ram = typeof sys.ram_percent === 'number' ? sys.ram_percent
            : typeof data?.ram_percent === 'number' ? data.ram_percent : null;
          if (cpu !== null || ram !== null) {
            setPulse((prev) => [...prev.slice(-19), { cpu: cpu ?? 0, ram: ram ?? 0 }]);
          }
        } catch (_error) { /* honest: the line just stops growing */ }
      };
      sample();
      pulseTimer.current = setInterval(sample, 2000);
      return () => clearInterval(pulseTimer.current);
    }
    return undefined;
  }, [view]);

  const openTasks = Array.isArray(tasks) ? tasks.filter((t) => (t.status || 'todo') !== 'done') : [];

  const suggestions = [
    { id: 'plan', num: '01', label: "Draw today's plan" },
    { id: 'load', num: '02', label: "Chart my task load" },
    { id: 'pulse', num: '03', label: "Chart my machine's pulse" },
    { id: 'graph', num: '04', label: 'Look inside my project graph' },
  ];

  const choose = (id) => {
    if (id === 'graph') {
      toggleWidget?.('semantic_code_graph');
      return;
    }
    setNote('');
    setView((current) => (current === id ? null : id));
  };

  return (
    <div className="visual-draw" data-testid="visual-draw">
      <div className="visual-draw-header">
        <h3>What do you want to see?</h3>
        <p>Ask by tapping a row. It draws from your real data — nothing invented.</p>
      </div>
      <div className="visual-draw-rows" role="group" aria-label="Drawing suggestions">
        {suggestions.map((item) => (
          <button
            key={item.id}
            type="button"
            className={view === item.id ? 'visual-row active' : 'visual-row'}
            onClick={() => choose(item.id)}
          >
            <span className="visual-row-num">{item.num}</span>
            <span>{item.label}</span>
          </button>
        ))}
      </div>

      {view === 'plan' && (
        <div className="visual-draw-stage" data-testid="visual-plan">
          {tasks === null && <p className="visual-note">Reading your tasks…</p>}
          {tasks !== null && openTasks.length === 0 && (
            <p className="visual-note">Nothing open on your plate — the plan draws itself when there is work to arrange.</p>
          )}
          {openTasks.length > 0 && (
            <svg viewBox={`0 0 320 ${Math.min(openTasks.length, 5) * 56 + 12}`} className="visual-svg" role="img" aria-label="Flowchart of your open tasks">
              {openTasks.slice(0, 5).map((task, index, all) => {
                const y = 12 + index * 56;
                const last = index === Math.min(all.length, 5) - 1;
                return (
                  <g key={index}>
                    <rect x="40" y={y} width="240" height="40" rx="8"
                      fill="#0d1a22" stroke={index === 0 ? '#2dd4bf' : '#475569'} />
                    <text x="160" y={y + 24} textAnchor="middle" fontSize="11" fill="#d7e7e4">
                      {String(task.title || 'Untitled').slice(0, 30)}
                    </text>
                    {!last && <path d={`M160 ${y + 40} v16`} stroke="#475569" strokeWidth="1.5" />}
                    {!last && <path d={`M155 ${y + 50} l5 6 5 -6`} stroke="#475569" strokeWidth="1.5" fill="none" />}
                  </g>
                );
              })}
            </svg>
          )}
        </div>
      )}

      {view === 'load' && (
        <div className="visual-draw-stage" data-testid="visual-load">
          {tasks === null && <p className="visual-note">Reading your tasks…</p>}
          {tasks !== null && tasks.length === 0 && (
            <p className="visual-note">No tasks recorded yet — add one and the chart appears.</p>
          )}
          {tasks !== null && tasks.length > 0 && (
            <svg viewBox="0 0 320 160" className="visual-svg" role="img" aria-label="Task load by priority">
              {(() => {
                const counts = { high: 0, medium: 0, low: 0, none: 0 };
                for (const task of tasks) {
                  const priority = String(task.priority || 'none').toLowerCase();
                  counts[priority in counts ? priority : 'none'] += 1;
                }
                const max = Math.max(...Object.values(counts), 1);
                const keys = Object.keys(counts);
                return keys.map((key, index) => {
                  const height = (counts[key] / max) * 110;
                  return (
                    <g key={key}>
                      <rect x={44 + index * 62} y={130 - height} width="34" height={height}
                        fill={BAR_COLORS[key]} opacity="0.85" rx="3" />
                      <text x={61 + index * 62} y={148} textAnchor="middle" fontSize="9" fill="#7d8f96">{key}</text>
                      <text x={61 + index * 62} y={124 - height} textAnchor="middle" fontSize="10" fill="#d7e7e4">{counts[key]}</text>
                    </g>
                  );
                });
              })()}
              <line x1="30" y1="130" x2="300" y2="130" stroke="#334155" />
            </svg>
          )}
        </div>
      )}

      {view === 'pulse' && (
        <div className="visual-draw-stage" data-testid="visual-pulse">
          {pulse.length < 2 && <p className="visual-note">Sampling your machine every 2 seconds — collecting…</p>}
          {pulse.length >= 2 && (
            <svg viewBox="0 0 320 160" className="visual-svg" role="img" aria-label="Live CPU and RAM pulse">
              <line x1="30" y1="130" x2="300" y2="130" stroke="#334155" />
              <polyline
                points={pulse.map((point, index) => `${30 + (index * 270) / 19},${130 - (point.cpu / 100) * 110}`).join(' ')}
                fill="none" stroke="#34d399" strokeWidth="1.6" />
              <polyline
                points={pulse.map((point, index) => `${30 + (index * 270) / 19},${130 - (point.ram / 100) * 110}`).join(' ')}
                fill="none" stroke="#fb923c" strokeWidth="1.6" />
              <text x="34" y="20" fontSize="9" fill="#34d399">CPU {Math.round(pulse[pulse.length - 1].cpu)}%</text>
              <text x="90" y="20" fontSize="9" fill="#fb923c">RAM {Math.round(pulse[pulse.length - 1].ram)}%</text>
            </svg>
          )}
        </div>
      )}
      {note && <p className="visual-note">{note}</p>}
    </div>
  );
}
