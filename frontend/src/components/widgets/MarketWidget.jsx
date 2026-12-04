import React, { useEffect, useState } from 'react';
import { executeTool } from '../../api';

/** Live crypto quotes routed through the standardized backend world-monitor tool. */
export default function MarketWidget() {
  const [coins, setCoins] = useState([]);
  const [status, setStatus] = useState('loading');
  const [error, setError] = useState('');
  const [source, setSource] = useState('');

  const load = async () => {
    setStatus('loading');
    setError('');
    try {
      const result = await executeTool('world_monitor', {
        endpoint: 'list_market_quotes',
        parameters: {},
      });
      if (!result.success) throw new Error(result.error || 'Live market quotes unavailable.');
      setCoins(result.data.quotes || []);
      setSource(result.data.source || 'Source not reported');
      setStatus('ready');
    } catch (err) {
      setCoins([]);
      setSource('');
      setStatus('unavailable');
      setError(err.message || 'Live market quotes unavailable.');
    }
  };

  useEffect(() => { load(); }, []);

  return (
    <div className="flex flex-col gap-2.5">
      <div className="uw-section-title">
        <span>Market quotes {source && <span className="uw-muted">· {source}</span>}</span>
        <span className={`uw-pill ${status === 'ready' ? 'uw-pill-ok' : status === 'unavailable' ? 'uw-pill-err' : ''}`}>
          {status === 'loading' ? 'loading…' : status === 'unavailable' ? 'down' : 'live'}
        </span>
        <button type="button" onClick={load} className="uw-btn uw-btn-ghost uw-btn-sm">Retry</button>
      </div>
      {status === 'unavailable' && <p className="uw-error" role="alert">Unavailable: {error}</p>}
      {status === 'ready' && coins.length === 0 && <p className="uw-empty">Provider returned no valid quotes.</p>}
      <div className="uw-list">
        {coins.map((coin) => {
          const change = coin.change_24h;
          return (
            <div key={coin.asset} className="uw-item">
              <span className="uw-item-title">{coin.symbol}/USD</span>
              <span className="flex items-center gap-2">
                <span className="uw-item-title" style={{ color: 'rgba(255,255,255,0.75)' }}>${Number(coin.price_usd).toLocaleString(undefined, { maximumFractionDigits: 2 })}</span>
                <span className={change == null ? 'text-white/40' : change >= 0 ? 'text-emerald-400' : 'text-rose-400'}>
                  {change == null ? 'Unavailable' : `${change > 0 ? '+' : ''}${Number(change).toFixed(2)}%`}
                </span>
              </span>
            </div>
          );
        })}
      </div>
    </div>
  );
}
