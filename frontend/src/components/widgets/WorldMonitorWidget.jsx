import React, { useState, useEffect } from 'react';

/**
 * WorldMonitorWidget — real live earthquakes via world_monitor tool.
 */
export default function WorldMonitorWidget() {
  const [quakes, setQuakes] = useState([]);
  const [msg, setMsg] = useState("loading");

  const load = async () => {
    setMsg("loading");
    try {
      const apiUrl = (typeof window !== "undefined" && window.location.port === "5173") ? "" : (import.meta.env.VITE_API_URL || "http://127.0.0.1:8000");
      const res = await fetch(`${apiUrl}/api/tools/execute`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ tool_id: "world_monitor", arguments: { endpoint: "list_earthquakes", parameters: { min_magnitude: 5.0 } } })
      });
      const data = await res.json();
      if (data.success) {
        const items = (data.data?.events) || (data.data?.earthquakes) || [];
        setQuakes(items);
        setMsg(items.length ? "live" : "no significant quakes");
      } else {
        setQuakes([]); setMsg(data.error || "failed");
      }
    } catch (err) { setMsg("offline"); }
  };

  useEffect(() => { load(); }, []);

  return (
    <div className="flex flex-col gap-2.5">
      <div className="uw-section-title">
        <span>World monitor</span>
        <button type="button" onClick={load} className="uw-btn uw-btn-ghost uw-btn-sm">refresh</button>
      </div>
      <p className={msg==="offline"?"text-rose-400":"text-white/40"}>{msg}</p>
      <div className="uw-list" style={{ maxHeight: 176, overflowY: "auto" }}>
        {quakes.map((q, i) => (
          <div key={i} className="uw-item">
            <div className="flex justify-between">
              <span className="uw-pill uw-pill-err">M{q.mag ?? q.magnitude ?? "?"}</span>
              <span className="uw-item-sub">{q.place || q.location || ""}</span>
            </div>
            <p className="uw-meta">{q.time || q.ts || ""}</p>
          </div>
        ))}
      </div>
    </div>
  );
}
