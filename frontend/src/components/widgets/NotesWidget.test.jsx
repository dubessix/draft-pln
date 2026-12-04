// @vitest-environment jsdom
import React from 'react';
import { render, screen, fireEvent, waitFor, cleanup } from '@testing-library/react';
import { afterEach, describe, expect, it, vi } from 'vitest';
const mocks = vi.hoisted(() => ({ executeTool: vi.fn() }));
vi.mock('../../api', () => mocks);
import NotesWidget from './NotesWidget';

afterEach(() => { cleanup(); vi.clearAllMocks(); });

describe('NotesWidget', () => {
  it('lists existing notes on load', async () => {
    mocks.executeTool.mockResolvedValue({
      success: true,
      data: { message: 'You have 1 note(s), Sir.', count: 1, notes: [{ id: 'n1', title: 'Exam on Friday', preview: 'Physics', updated_at: '2026-12-01' }] },
    });
    render(<NotesWidget />);
    await waitFor(() => expect(screen.getByText('Exam on Friday')).toBeTruthy());
    expect(mocks.executeTool).toHaveBeenCalledWith('manage_note', { action: 'list' }, expect.anything());
  });

  it('shows an honest empty state', async () => {
    mocks.executeTool.mockResolvedValue({ success: true, data: { message: 'No notes yet, Sir.', notes: [], count: 0 } });
    render(<NotesWidget />);
    await waitFor(() => expect(screen.getByText(/No notes yet/)).toBeTruthy());
  });

  it('creates a note and refreshes the list', async () => {
    mocks.executeTool
      .mockResolvedValueOnce({ success: true, data: { notes: [], count: 0 } })
      .mockResolvedValueOnce({ success: true, data: { message: "Noted, Sir: 'Milk'." } })
      .mockResolvedValueOnce({ success: true, data: { notes: [{ id: 'n2', title: 'Milk', preview: '2 litres', updated_at: '' }], count: 1 } });
    render(<NotesWidget />);
    await waitFor(() => expect(screen.getByLabelText('Note title')).toBeTruthy());
    fireEvent.change(screen.getByLabelText('Note title'), { target: { value: 'Milk' } });
    fireEvent.change(screen.getByLabelText('Note content'), { target: { value: '2 litres' } });
    fireEvent.click(screen.getByRole('button', { name: 'Save note' }));
    await waitFor(() => expect(screen.getByText(/Noted, Sir/)).toBeTruthy());
    // The create happened, then the list was refreshed (the last call).
    expect(mocks.executeTool).toHaveBeenCalledWith('manage_note', expect.objectContaining({ action: 'create', title: 'Milk' }), expect.anything());
    await waitFor(() => expect(screen.getByText('Milk')).toBeTruthy());
    expect(mocks.executeTool).toHaveBeenLastCalledWith('manage_note', { action: 'list' }, expect.anything());
  });

  it('shows tool errors honestly', async () => {
    mocks.executeTool.mockResolvedValue({ success: false, data: {}, error: 'Notes store unavailable: db locked' });
    render(<NotesWidget />);
    await waitFor(() => expect(screen.getByRole('alert')).toBeTruthy());
    expect(screen.getByText(/db locked/)).toBeTruthy();
  });

  it('searches when the search form is submitted', async () => {
    mocks.executeTool
      .mockResolvedValueOnce({ success: true, data: { notes: [], count: 0 } })
      .mockResolvedValueOnce({ success: true, data: { notes: [{ id: 'n3', title: 'Exam prep', preview: '', updated_at: '' }], count: 1 } });
    render(<NotesWidget />);
    await waitFor(() => expect(screen.getByLabelText('Search notes')).toBeTruthy());
    fireEvent.change(screen.getByLabelText('Search notes'), { target: { value: 'exam' } });
    fireEvent.click(screen.getByRole('button', { name: 'Search' }));
    await waitFor(() => expect(screen.getByText('Exam prep')).toBeTruthy());
    expect(mocks.executeTool).toHaveBeenLastCalledWith('manage_note', { action: 'search', query: 'exam' }, expect.anything());
  });
});
