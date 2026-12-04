import React, { useEffect, useState } from 'react';
import { executeTool } from '../../api';

/** Displays only telemetry reported by the local backend. */
export default function SystemWidget() {
  const [data, setData] = useState(null);
  const [status, setStatus] = useState('loading');
  const [error, setError] = useState('');

  const load = async () => {
    setStatus('loading');
    setError('');
    try {
      const result = await executeTool('system_metrics', {});
      if (!result.success) throw new Error(result.error || 'System metrics unavailable.');
      setData(result.data);
      setStatus('ready');
    } catch (err) {
      setData(null);
      setStatus('unavailable');
      setError(err.message || 'System metrics unavailable.');
    }
  };

  useEffect(() => { load(); }, []);

  if (status === 'loading') {
    return <div className="uw-loading" role="status">Reading local sensors…</div>;
  }
  if (!data) {
    return (
      <div className="space-y-2 font-mono text-[9px]">
        <p className="uw-error" role="alert">Unavailable: {error}</p>
        <button type="button" onClick={load} className="uw-btn uw-btn-ghost uw-btn-sm" style={{ marginTop: 6 }}>Retry</button>
      </div>
    );
  }

  const uptime = data.uptime_seconds == null
    ? 'Unavailable'
    : `${(data.uptime_seconds / 3600).toFixed(1)} hours`;

  return (
    <div className="flex flex-col gap-2.5">
      <div className="uw-section-title">
        <span>Reported local telemetry</span>
        <button type="button" onClick={load} className="uw-btn uw-btn-ghost uw-btn-sm">Refresh</button>
      </div>
      <div className="uw-tiles" style={{ gridTemplateColumns: '1fr' }}>
        <Metric label="CPU Load" value={data.cpu} />
        <Metric label="RAM Utilization" value={data.ram} detail={`Ultron process: ${data.proc_ram_mb} MB`} />
        <Metric label="Disk Space" value={data.disk} />
        <Metric label="Temperature" value={data.temperature_display} />
        <Metric label="Battery" value={data.battery_display} />
        <Metric label="Network counters" value={data.network_display} />
        <Metric label="System uptime" value={uptime} />
      </div>
      {data.unavailable_fields?.length > 0 && (
        <p className="uw-pill uw-pill-warn" style={{ marginTop: 8 }}>
          Not reported by this device: {data.unavailable_fields.join(', ')}
        </p>
      )}
    </div>
  );
}

function Metric({ label, value, detail }) {
  return (
    <div className="uw-tile">
      <span className="uw-tile-label">{label}</span>
      <p className="uw-tile-value">{value ?? 'Unavailable'}</p>
      {detail && <p className="uw-tile-sub">{detail}</p>}
    </div>
  );
}
