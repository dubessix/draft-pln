import React, { useState } from 'react';
import { Lightbulb } from 'lucide-react';
import { executeToolWithConfirmation } from '../../api';

/**
 * TerminalWidget — real command runner (Set B: no fake logs).
 * Runs a command via the backend terminal_run tool and shows real output.
 */
export default function TerminalWidget() {
  const [cmd, setCmd] = useState("");
  const [logs, setLogs] = useState([]);
  const [running, setRunning] = useState(false);

  const run = async (e) => {
    e.preventDefault();
    if (!cmd.trim() || running) return;
    const input = cmd.trim();
    setCmd("");
    setRunning(true);
    setLogs(prev => [...prev, { line: `$ ${input}`, type: "cmd" }]);
    try {
      const data = await executeToolWithConfirmation(
        "terminal_run",
        { command: input },
        "terminal_widget",
      );
      if (data.success) {
        const out = data.data?.stdout;
        if (out) setLogs(prev => [...prev, { line: out, type: "success" }]);
        const err = data.data?.stderr;
        if (err) setLogs(prev => [...prev, { line: err, type: "error" }]);
        const fix = data.data?.self_healing_fix;
        if (fix && fix.fix_hint) setLogs(prev => [...prev, { line: fix.fix_hint, type: "error", hint: true }]);
      } else {
        setLogs(prev => [...prev, { line: data.status === "PENDING_CONFIRMATION" ? "confirmation cancelled" : `error: ${data.error || "command failed"}`, type: "error" }]);
      }
    } catch (err) {
      setLogs(prev => [...prev, { line: "Connection lost. Command outcome may be unknown; check before trying again.", type: "error" }]);
    } finally {
      setRunning(false);
    }
  };

  return (
    <div className="space-y-3 font-mono text-[9px]">
      <form onSubmit={run} className="uw-btn-row">
        <input
          value={cmd}
          onChange={(e) => setCmd(e.target.value)}
          placeholder="type a command, e.g. ls"
          disabled={running}
          aria-label="Terminal command"
          className="uw-input"
          style={{ flex: 1, minWidth: 0 }}
        />
        <button type="submit" disabled={running || !cmd.trim()} className="uw-btn uw-btn-primary">
          Run
        </button>
      </form>
      <div className="uw-section" style={{ background: 'rgba(0,0,0,0.42)', minHeight: 144, maxHeight: 220, overflowY: 'auto' }}>
        {logs.length === 0 && <p className="uw-empty" style={{ border: 'none' }}>Run a command to see real output…</p>}
        {logs.map((l, i) => (
          <div key={i} className={`flex items-start gap-1.5 ${l.type === "cmd" ? "text-[#7DD3FC]" : l.type === "error" ? "text-rose-400" : "text-white/70"}`}>
            {l.hint && <Lightbulb size={11} strokeWidth={1.8} aria-hidden="true" className="mt-0.5 shrink-0" />}
            <p>{l.line}</p>
          </div>
        ))}
      </div>
    </div>
  );
}
