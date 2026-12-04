// @vitest-environment jsdom
import React from 'react';
import { render, screen, fireEvent, cleanup, waitFor } from '@testing-library/react';
import { describe, it, expect, vi, afterEach, beforeEach } from 'vitest';
import { SidebarTabs, CoreLinks, WorkspaceDeck } from './WorkspacePanels';
vi.mock('./LeftPanel', () => ({ default: ({ backendStatus }) => <div>Telemetry {backendStatus}</div> }));
vi.mock('../api', () => ({ executeTool: vi.fn() }));
afterEach(cleanup);

// YourWorldPanel uses the global fetch for /api/your_world.
beforeEach(() => {
  vi.stubGlobal('fetch', vi.fn(() => Promise.resolve({
    ok: true,
    json: () => Promise.resolve({
      success: true,
      data: {
        picks: [
          { label: 'From earlier today', line: 'You were on the physics exam plan', topic: 'physics exam plan', source: 'memory' },
          { label: 'On your plate', line: 'Try the new widget UI is still open', topic: 'Try the new widget UI', source: 'tasks' },
        ],
        note: null,
      },
    }),
  })));
});
afterEach(() => { vi.unstubAllGlobals(); });

describe('Approved workspace shell', () => {
 it('opens on Your World with real picks, arrow keys reach System telemetry', async () => {
  render(<SidebarTabs backendStatus="OFFLINE" activePersonality="ultron" />);
  // Default tab is YOUR WORLD (ref layout) with real picks, tappable to talk.
  expect(screen.getByText('Three things for you today')).toBeTruthy();
  await waitFor(() => expect(screen.getByText(/physics exam plan/)).toBeTruthy());
  fireEvent.click(screen.getByText(/Try the new widget UI is still open/));
  // The glance comes from the real task tool via executeTool (mocked) — honest states only.
  expect(screen.getByText("Today's glance")).toBeTruthy();
  // Arrow keys keep the sidebar keyboard-navigable: Your World -> System.
  fireEvent.keyDown(screen.getByRole('tab', { name: 'Your World' }), { key: 'ArrowRight' });
  expect(screen.getByRole('tab', { name: 'System' }).getAttribute('aria-selected')).toBe('true');
  expect(screen.getByText('Telemetry OFFLINE')).toBeTruthy();
 });
 it('offers local drafts and launches existing research', () => {
  const toggleWidget = vi.fn();
  render(<WorkspaceDeck toggleWidget={toggleWidget} onCoreSection={vi.fn()} />);
  expect(screen.getByLabelText('Diagram steps')).toBeTruthy();
  expect(screen.getByText(/does not inspect or generate your project architecture/)).toBeTruthy();
  fireEvent.click(screen.getByRole('tab', { name: 'Sources' }));
  // V2.1: the Sources workspace now really fetches pages (fetch_page tool).
  expect(screen.getByLabelText('Page URL')).toBeTruthy();
  expect(screen.getByText(/no summary, no invented sources/)).toBeTruthy();
  fireEvent.click(screen.getByRole('button', { name: /Open existing research/ }));
  expect(toggleWidget).toHaveBeenCalledWith('deep_research');
 });
 it('wired blocks navigate without performing actions', () => {
  const navigate = vi.fn();
  render(<CoreLinks onNavigate={navigate} />);
  fireEvent.click(screen.getByRole('button', { name: /Settings/ }));
  expect(navigate).toHaveBeenCalledWith('Settings');
 });
 it('shows real settings boundaries and a return control', () => {
  const close = vi.fn();
  render(<WorkspaceDeck coreSection="Settings" onCoreSection={close} />);
  expect(screen.getByText(/No new permissions/)).toBeTruthy();
  fireEvent.click(screen.getByRole('button', { name: 'Back to workspace' }));
  expect(close).toHaveBeenCalledWith(null);
 });
});
