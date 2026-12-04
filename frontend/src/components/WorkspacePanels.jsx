import React, { useState } from 'react';
import { DiagramDraft, WritingDraft } from './DraftWorkspaces';
import FetchPageCard from './FetchPageCard';
import VisualDraw from './VisualDraw';
import YourWorldPanel from './YourWorldPanel';
import { WIDGET_REGISTRY } from './widgets/WidgetManager';

/**
 * SidebarTabs — the left column of the ref layout: YOUR WORLD | SYSTEM.
 * (All widgets stay reachable through the docked rail; the tool-list tabs
 * retired here live on as rail icons — nothing was removed.)
 */
export function SidebarTabs({ systemMetrics, backendStatus, activePersonality }) {
  return (
    <YourWorldPanel
      systemMetrics={systemMetrics}
      backendStatus={backendStatus}
      activePersonality={activePersonality}
    />
  );
}

export function CoreLinks({ onNavigate }) {
  return <div className="core-links" aria-label="Core feature shortcuts">
    {['Memory', 'Skills', 'Projects', 'Settings'].map((name, i) => <button key={name} className={`core-link core-link-${i}`} onClick={() => onNavigate(name)}>{name}<span aria-hidden="true">•</span></button>)}
  </div>;
}

export function WorkspaceDeck({ toggleWidget, codingLog = [], coreSection, onCoreSection }) {
  const [tab, setTab] = useState('Diagram');
  const tabs = ['Diagram', 'Write', 'Sources', 'Code'];
  const content = {
    Diagram: ['Diagram workspace', 'Create a simple sequential diagram from your own steps.', 'semantic_code_graph', 'Open existing code graph'],
    Write: ['Writing workspace', 'Create a local draft and download it as text.'],
    Sources: ['Research workspace', 'Fetch a page and read its real text, then save it as a local note. Or open the existing research tool.', 'deep_research', 'Open existing research'],
    Code: ['Development workspace', 'Open the existing coding tool. Commands and file changes remain subject to backend permissions.', 'coding', 'Open existing coding tool'],
  };
  const core = {
    Memory: ['Memory console', 'Inspect the existing memory panel. New provenance and project-scoping controls come later.', 'memory', 'Open memory console'],
    Skills: ['Existing skills and tools', 'The rail and launcher contain existing panels. A reviewed capability library comes later.', 'universal_search', 'Open existing search'],
    Projects: ['Project tools', 'Choose a folder using the file explorer. A shared project selector is not connected yet.', 'file_explorer', 'Open file explorer'],
    Settings: ['Controls and privacy', 'Voice, personality, coding mode, and Stop remain above. Provider configuration remains in the existing setup flow. No new permissions or screen/camera capture are enabled.'],
  };
  const [title, description, widget, label] = coreSection ? core[coreSection] : content[tab];
  return <section className="workspace-deck" aria-label="Visual Hub">
    <div className="hub-header" aria-label="Visual Hub status">
      <span className="hub-dot" aria-hidden="true" />
      <span className="hub-name">VISUAL HUB</span>
      <span className="hub-status">{coreSection ? 'Module' : 'Ready'}</span>
      <span className="hub-tabs-hint">{tabs.join(' · ')}</span>
    </div>
    <div className="deck-tabs" role="tablist" aria-label="Workspace views">{tabs.map((name, index) => <button key={name} id={`deck-${name}`} role="tab" tabIndex={tab === name ? 0 : -1} aria-selected={!coreSection && tab === name} aria-controls="deck-content" onClick={() => { setTab(name); onCoreSection(null); }} onKeyDown={event => {
      if (!['ArrowLeft', 'ArrowRight', 'Home', 'End'].includes(event.key)) return;
      event.preventDefault();
      const next = event.key === 'Home' ? 0 : event.key === 'End' ? 3 : (index + (event.key === 'ArrowRight' ? 1 : -1) + 4) % 4;
      setTab(tabs[next]); onCoreSection(null); event.currentTarget.parentElement.children[next].focus();
    }}>{name}</button>)}</div>
    <div id="deck-content" role={coreSection ? 'region' : 'tabpanel'} aria-label={coreSection || undefined} aria-labelledby={coreSection ? undefined : `deck-${tab}`} tabIndex={0}>
      <div className="deck-title"><h2>{title}</h2><span>{(!coreSection && ['Diagram', 'Write'].includes(tab)) ? 'Local draft' : 'Existing tools'}</span></div>
      <p>{description}</p>
      <div hidden={Boolean(coreSection) || tab !== 'Diagram'}><DiagramDraft /></div>
      <div hidden={Boolean(coreSection) || tab !== 'Write'}><WritingDraft /></div>
      {!coreSection && tab === 'Diagram' && <VisualDraw toggleWidget={toggleWidget} />}
      {!coreSection && tab === 'Sources' && <FetchPageCard />}
      {!coreSection && tab === 'Code' && codingLog.length > 0 && <pre>{codingLog.slice(-3).join('\n')}</pre>}
      {widget && WIDGET_REGISTRY[widget] && <button className="workspace-action" onClick={() => toggleWidget?.(widget)}>{label} ↗</button>}
      {coreSection && <button className="workspace-action" onClick={() => onCoreSection(null)}>Back to workspace</button>}
    </div>
  </section>;
}
