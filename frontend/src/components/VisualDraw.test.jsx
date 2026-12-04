// @vitest-environment jsdom
import React from 'react';
import { render, screen, fireEvent, cleanup, waitFor } from '@testing-library/react';
import { describe, it, expect, vi, afterEach, beforeEach } from 'vitest';
import VisualDraw from './VisualDraw';

vi.mock('../api', () => ({ executeTool: vi.fn() }));
import { executeTool } from '../api';

beforeEach(() => {
  executeTool.mockReset();
});
afterEach(cleanup);

describe('VisualDraw — the Visual Hub draws from real data (batch V)', () => {
  it('draws a real flowchart from the open tasks', async () => {
    executeTool.mockResolvedValue({
      success: true,
      data: { tasks: [
        { title: 'Ship the Visual Hub', status: 'todo', priority: 'high' },
        { title: 'Wire dev power', status: 'todo', priority: 'medium' },
      ] },
    });
    render(<VisualDraw />);
    fireEvent.click(screen.getByRole('button', { name: /Draw today's plan/ }));
    await waitFor(() => expect(screen.getByTestId('visual-plan')).toBeTruthy());
    const svg = screen.getByRole('img', { label: /Flowchart of your open tasks/ });
    expect(svg.querySelectorAll('rect').length).toBe(2); // one node per real task
    expect(executeTool).toHaveBeenCalledWith('manage_task', { action: 'list' }, { sessionId: 'visual_draw' });
  });

  it('charts the task load by priority with honest counts', async () => {
    executeTool.mockResolvedValue({
      success: true,
      data: { tasks: [
        { title: 'A', status: 'todo', priority: 'high' },
        { title: 'B', status: 'todo', priority: 'high' },
        { title: 'C', status: 'todo', priority: 'low' },
      ] },
    });
    render(<VisualDraw />);
    fireEvent.click(screen.getByRole('button', { name: /Chart my task load/ }));
    await waitFor(() => expect(screen.getByTestId('visual-load')).toBeTruthy());
    const svg = screen.getByRole('img', { label: /Task load by priority/ });
    expect(svg.querySelectorAll('rect').length).toBe(4); // high, medium, low, none buckets
  });

  it('stays honest when there is nothing to draw', async () => {
    executeTool.mockResolvedValue({ success: true, data: { tasks: [] } });
    render(<VisualDraw />);
    fireEvent.click(screen.getByRole('button', { name: /Draw today's plan/ }));
    await waitFor(() => expect(screen.getByText(/Nothing open on your plate/)).toBeTruthy());
    cleanup();
    // project-graph row opens the EXISTING widget through the real toggle
    const toggle = vi.fn();
    render(<VisualDraw toggleWidget={toggle} />);
    fireEvent.click(screen.getByRole('button', { name: /Look inside my project graph/ }));
    expect(toggle).toHaveBeenCalledWith('semantic_code_graph');
  });
});
