import React, { useState } from 'react';
import LeftPanel from './LeftPanel';
import { DiagramDraft, WritingDraft } from './DraftWorkspaces';
import { WIDGET_REGISTRY } from './widgets/WidgetManager';

const sections = ['System', 'Project', 'Today', 'Tools'];

export function SidebarTabs({ systemMetrics, backendStatus, toggleWidget, widgetState = {} }) {
  const [section, setSection] = useState('System');
  const groups = {
    Project: Object.entries(WIDGET_REGISTRY).filter(([id, item]) => item.category === 'developer' || ['file_explorer', 'semantic_code_graph', 'code_optimizer'].includes(id)),
    Today: Object.entries(WIDGET_REGISTRY).filter(([id, item]) => item.category === 'productivity' || ['reminder', 'notification'].includes(id)),
    Tools: Object.entries(WIDGET_REGISTRY),
  };
  const selectTab = (event, index) => {
    const direction = event.key === 'ArrowRight' ? 1 : event.key === 'ArrowLeft' ? -1 : 0;
    if (!direction && !['Home', 'End'].includes(event.key)) return;
    event.preventDefault();
    const next = event.key === 'Home' ? 0 : event.key === 'End' ? sections.length - 1 : (index + direction + sections.length) % sections.length;
    setSection(sections[next]);
    event.currentTarget.parentElement.children[next].focus();
  };
  return <aside className="workspace-sidebar" aria-label="Workspace sidebar">
    <div className="sidebar-tabs" role="tablist" aria-label="Sidebar sections">
      {sections.map((name, index) => <button key={name} id={`sidebar-${name}`} role="tab" aria-selected={section === name} aria-controls="sidebar-content" tabIndex={section === name ? 0 : -1} onKeyDown={event => selectTab(event, index)} onClick={() => setSection(name)}>{name}</button>)}
    </div>
    <div id="sidebar-content" role="tabpanel" aria-labelledby={`sidebar-${section}`} className="sidebar-content" tabIndex={0}>
      {section === 'System' ? <LeftPanel systemMetrics={systemMetrics} backendStatus={backendStatus} /> : <>
        <h2>{section === 'Project' ? 'Project tools' : section === 'Today' ? 'Daily workspace' : 'Existing tool panels'}</h2>
        <p className="workspace-hint">{section === 'Project' ? 'Open a tool to select its project or folder. There is no shared project selection yet.' : 'Open an existing panel. Tool availability depends on backend configuration and permissions.'}</p>
        <div className="sidebar-tool-list">{groups[section].map(([id, item]) => <button key={id} onClick={() => toggleWidget?.(id)} aria-pressed={Boolean(widgetState[id]?.visible)}><span>{item.title}</span><span aria-hidden="true">↗</span></button>)}</div>
      </>}
    </div>
  </aside>;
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
    Sources: ['Research workspace', 'Open the existing research tool. Page-to-notes integration and source cards are planned for a later phase.', 'deep_research', 'Open existing research'],
    Code: ['Development workspace', 'Open the existing coding tool. Commands and file changes remain subject to backend permissions.', 'coding', 'Open existing coding tool'],
  };
  const core = {
    Memory: ['Memory console', 'Inspect the existing memory panel. New provenance and project-scoping controls come later.', 'memory', 'Open memory console'],
    Skills: ['Existing skills and tools', 'The left Tools tab and launcher contain existing panels. A reviewed capability library comes later.', 'universal_search', 'Open existing search'],
    Projects: ['Project tools', 'Choose a folder using the file explorer. A shared project selector is not connected yet.', 'file_explorer', 'Open file explorer'],
    Settings: ['Controls and privacy', 'Voice, personality, coding mode, and Stop remain above. Provider configuration remains in the existing setup flow. No new permissions or screen/camera capture are enabled.'],
  };
  const [title, description, widget, label] = coreSection ? core[coreSection] : content[tab];
  return <section className="workspace-deck" aria-label="Main workspace">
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
      {!coreSection && tab === 'Code' && codingLog.length > 0 && <pre>{codingLog.slice(-3).join('\n')}</pre>}
      {widget && WIDGET_REGISTRY[widget] && <button className="workspace-action" onClick={() => toggleWidget?.(widget)}>{label} ↗</button>}
      {coreSection && <button className="workspace-action" onClick={() => onCoreSection(null)}>Back to workspace</button>}
    </div>
  </section>;
}
