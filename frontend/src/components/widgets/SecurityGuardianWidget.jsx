import React, { useState } from 'react';
import { ShieldCheck } from 'lucide-react';
import { executeToolWithConfirmation } from '../../api';

/**
 * SecurityGuardianWidget Component
 * Renders results from bounded secret-pattern, high-memory process, and limited manifest checks.
 */
export default function SecurityGuardianWidget() {
  const [loading, setLoading] = useState(false);
  const [results, setResults] = useState(null);
  const [error, setError] = useState('');

  const runAudit = async () => {
    setLoading(true);
    setError('');
    try {
      const data = await executeToolWithConfirmation(
        'security_scan',
        {
          scan_workspace_secrets: true,
          scan_active_processes: true,
          scan_dependency_manifests: true,
        },
        'security_guardian_widget',
      );
      if (!data.success) throw new Error(data.error || data.message || 'Security checks unavailable.');
      setResults(data.data);
    } catch (e) {
      setResults(null);
      setError(e.message || 'Security checks unavailable.');
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="flex flex-col gap-2.5">
      
      {/* Header */}
      <div className="uw-section-title">
        <span className="flex items-center gap-1.5 text-[11px] font-bold tracking-widest text-rose-400 uppercase">
          <ShieldCheck size={13} strokeWidth={1.8} aria-hidden="true" />
          Security Shield
        </span>
        <button
          onClick={runAudit}
          disabled={loading}
          className="uw-btn uw-btn-danger uw-btn-sm"
        >
          {loading ? 'Auditing...' : 'Run Audit'}
        </button>
      </div>

      {/* Main Panel Content */}
      {!results ? (
        <div className="uw-empty" style={{ margin: 0 }}>
          <span>{error ? `Checks unavailable: ${error}` : 'Not checked yet. Run the limited local security checks.'}</span>
        </div>
      ) : (
        <div className="uw-list" style={{ maxHeight: 220, overflowY: "auto" }}>
          
          {/* Summary */}
          <div className="uw-tiles" style={{ gridTemplateColumns: "repeat(4, 1fr)" }}>
            <div className="uw-tile" style={{ textAlign: "center", padding: 6 }}>
              <div className="uw-tile-label">Total</div>
              <div className="uw-tile-value" style={{ fontSize: 12 }}>{results.statistics.total_findings}</div>
            </div>
            <div className="uw-tile" style={{ textAlign: "center", padding: 6, borderColor: "rgba(244,63,94,0.25)" }}>
              <div className="text-rose-400/40 mb-0.5">Critical</div>
              <div className="uw-tile-value" style={{ fontSize: 12, color: "#fb7185" }}>{results.statistics.critical_count}</div>
            </div>
            <div className="uw-tile" style={{ textAlign: "center", padding: 6, borderColor: "rgba(251,191,36,0.25)" }}>
              <div className="text-amber-400/40 mb-0.5">High</div>
              <div className="uw-tile-value" style={{ fontSize: 12, color: "#fbbf24" }}>{results.statistics.high_count}</div>
            </div>
            <div className="uw-tile" style={{ textAlign: "center", padding: 6, borderColor: "rgba(125,211,252,0.25)" }}>
              <div className="text-sky-400/40 mb-0.5">Medium</div>
              <div className="uw-tile-value" style={{ fontSize: 12, color: "#7dd3fc" }}>{results.statistics.medium_count}</div>
            </div>
          </div>

          {/* Verdict Message */}
          <div className="uw-item" style={{ fontSize: 9 }}>
            {results.message}
          </div>

          {/* Finding items list */}
          <div className="uw-list">
            {results.findings.length === 0 ? (
              <div className="uw-empty" style={{ color: "#34d399", borderColor: "rgba(52,211,153,0.3)" }}>
                No findings in selected checks — not a complete safety guarantee
              </div>
            ) : (
              results.findings.map((item, idx) => (
                <div 
                  key={idx} 
                  className={`p-2 rounded-sm border text-[8px] uppercase space-y-1 ${
                    item.severity === 'CRITICAL' 
                      ? 'bg-rose-500/10 border-rose-500/20 text-rose-400' 
                      : item.severity === 'HIGH'
                        ? 'bg-amber-500/10 border-amber-500/20 text-amber-300'
                        : 'bg-white/5 border-white/10 text-white/80'
                  }`}
                >
                  <div className="flex justify-between items-center font-bold">
                    <span>[{item.severity}] {item.category}</span>
                    <span className="uw-meta">{item.file}</span>
                  </div>
                  <div className="uw-item-sub">
                    {item.detail}
                  </div>
                  <div className="text-white/40 leading-normal border-t border-white/5 pt-1 uppercase text-[7px]">
                    Remedy: {item.remediation}
                  </div>
                </div>
              ))
            )}
          </div>

        </div>
      )}

    </div>
  );
}
