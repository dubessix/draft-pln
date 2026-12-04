// @vitest-environment jsdom
import React from 'react';
import { render, screen, fireEvent, waitFor, cleanup } from '@testing-library/react';
import { afterEach, describe, expect, it, vi } from 'vitest';
const mocks = vi.hoisted(() => ({ executeTool: vi.fn() }));
vi.mock('../api', () => mocks);
import FetchPageCard, { safePageUrl } from './FetchPageCard';

afterEach(() => { cleanup(); vi.clearAllMocks(); });

describe('safePageUrl', () => {
  it('accepts explicit web links without embedded credentials', () => {
    expect(safePageUrl('https://example.com/a')).toBe('https://example.com/a');
    for (const url of ['javascript:alert(1)', 'data:text/html,hi', 'file:///etc/passwd', 'https://user:pw@example.com', '/relative', 'nonsense']) {
      expect(safePageUrl(url)).toBeNull();
    }
  });
});

describe('FetchPageCard', () => {
  it('fetches a page and shows the real extracted text', async () => {
    mocks.executeTool.mockResolvedValue({
      success: true,
      data: {
        message: 'ok', url: 'https://example.com/article', title: 'A Real Article',
        text: 'The real page text begins here.', text_truncated: false,
        word_count: 6, status_code: 200,
      },
    });
    render(<FetchPageCard />);
    fireEvent.change(screen.getByLabelText('Page URL'), { target: { value: 'https://example.com/article' } });
    fireEvent.click(screen.getByRole('button', { name: 'Fetch page' }));
    await waitFor(() => expect(screen.getByText('A Real Article')).toBeTruthy());
    expect(screen.getByText(/The real page text begins here/)).toBeTruthy();
    expect(screen.getByText('6 words')).toBeTruthy();
    const link = screen.getByRole('link');
    expect(link.getAttribute('href')).toBe('https://example.com/article');
    expect(mocks.executeTool).toHaveBeenCalledWith('fetch_page', { url: 'https://example.com/article', max_chars: 20000 }, expect.anything());
  });

  it('shows the honest backend error, never a fake page', async () => {
    mocks.executeTool.mockResolvedValue({ success: false, data: {}, error: 'The site answered HTTP 404; nothing was extracted.' });
    render(<FetchPageCard />);
    fireEvent.change(screen.getByLabelText('Page URL'), { target: { value: 'https://example.com/missing' } });
    fireEvent.click(screen.getByRole('button', { name: 'Fetch page' }));
    await waitFor(() => expect(screen.getByRole('alert')).toBeTruthy());
    expect(screen.getByText(/HTTP 404/)).toBeTruthy();
    expect(screen.queryByText(/words/)).toBeNull();
  });

  it('saves the fetched page as a local note with provenance', async () => {
    mocks.executeTool
      .mockResolvedValueOnce({
        success: true,
        data: { url: 'https://example.com/a', title: 'T', text: 'body text', text_truncated: false, word_count: 2, status_code: 200 },
      })
      .mockResolvedValueOnce({ success: true, data: { message: "Noted, Sir: 'T'." } });
    render(<FetchPageCard />);
    fireEvent.change(screen.getByLabelText('Page URL'), { target: { value: 'https://example.com/a' } });
    fireEvent.click(screen.getByRole('button', { name: 'Fetch page' }));
    await waitFor(() => expect(screen.getByRole('button', { name: 'Save as local note' })).toBeTruthy());
    fireEvent.click(screen.getByRole('button', { name: 'Save as local note' }));
    await waitFor(() => expect(screen.getByText(/Noted, Sir/)).toBeTruthy());
    expect(mocks.executeTool).toHaveBeenLastCalledWith(
      'manage_note',
      expect.objectContaining({ action: 'create', title: 'T', content: expect.stringContaining('Source: https://example.com/a') }),
      expect.anything(),
    );
  });

  it('does not submit an empty URL', () => {
    render(<FetchPageCard />);
    const button = screen.getByRole('button', { name: 'Fetch page' });
    expect(button.disabled).toBe(true);
  });
});
