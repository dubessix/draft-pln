// @vitest-environment jsdom
import React from 'react';
import { render, screen, fireEvent, cleanup } from '@testing-library/react';
import { describe, it, expect, vi, afterEach } from 'vitest';
import { SidebarTabs, CoreLinks, WorkspaceDeck } from './WorkspacePanels';
vi.mock('./LeftPanel', () => ({ default: ({ backendStatus }) => <div>Telemetry {backendStatus}</div> }));
afterEach(cleanup);
describe('Approved workspace shell', () => {
 it('keeps telemetry default, supports arrow keys and launches existing panels', () => {
  const toggleWidget = vi.fn();
  render(<SidebarTabs backendStatus="OFFLINE" toggleWidget={toggleWidget} />);
  expect(screen.getByText('Telemetry OFFLINE')).toBeTruthy();
  fireEvent.keyDown(screen.getByRole('tab', { name: 'System' }), { key: 'ArrowRight' });
  expect(screen.getByRole('tab', { name: 'Project' }).getAttribute('aria-selected')).toBe('true');
  fireEvent.click(screen.getByRole('button', { name: /Local File Explorer/ }));
  expect(toggleWidget).toHaveBeenCalledWith('file_explorer');
  fireEvent.click(screen.getByRole('tab', { name: 'Today' }));
  expect(screen.getByRole('button', { name: /Reminder/ })).toBeTruthy();
 });
 it('offers local drafts and launches existing research', () => {
  const toggleWidget = vi.fn();
  render(<WorkspaceDeck toggleWidget={toggleWidget} onCoreSection={vi.fn()} />);
  expect(screen.getByLabelText('Diagram steps')).toBeTruthy();
  expect(screen.getByText(/does not inspect or generate your project architecture/)).toBeTruthy();
  fireEvent.click(screen.getByRole('tab', { name: 'Sources' }));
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
