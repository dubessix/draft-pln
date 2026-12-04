// @vitest-environment jsdom
// Cycle 5 (PH 5.3): her daily picks render from real backend data, tap sends
// the exact text through the canonical ultron:ask transport, empties are honest.
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import { cleanup, render, screen, fireEvent } from '@testing-library/react';

const mocks = vi.hoisted(() => ({
  api: vi.fn(),
  executeTool: vi.fn(),
}));

vi.mock('../../api', () => mocks);

import DailyBriefingWidget from './DailyBriefingWidget';

beforeEach(() => {
  localStorage.clear();
  mocks.api.mockReset();
  mocks.executeTool.mockReset();
});
afterEach(() => { cleanup(); });

describe('DailyBriefingWidget — Your world picks', () => {
  it('shows three honest picks and dispatches the exact ask text on tap', async () => {
    mocks.executeTool.mockResolvedValue({ success: true, data: { date: 'Wed, 3 December', briefing_text: 'A quiet day.', news: { available: false, items: [] } } });
    mocks.api.mockResolvedValue({
      success: true,
      data: {
        picks: [
          { label: 'From last time', line: 'You were on the React notes', topic: 'the React notes', source: 'memory' },
          { label: 'On your plate', line: 'maths revision is still open', topic: 'maths revision', source: 'tasks' },
          { label: 'Coming up', line: 'Physics exam is in 1 day', topic: 'Physics exam', source: 'events' },
        ],
        mode: 'local',
        note: null,
      },
    });
    const listener = vi.fn();
    window.addEventListener('ultron:ask', listener);

    render(<DailyBriefingWidget />);
    await screen.findByText('maths revision is still open');
    expect(screen.getByText('You were on the React notes')).toBeTruthy();
    expect(screen.getByText('Physics exam is in 1 day')).toBeTruthy();

    fireEvent.click(screen.getByText('maths revision is still open'));
    expect(listener).toHaveBeenCalledTimes(1);
    expect(listener.mock.calls[0][0].detail.text).toBe('Tell me about maths revision');
    window.removeEventListener('ultron:ask', listener);
  });

  it('empty world shows the honest note instead of fake cards', async () => {
    mocks.executeTool.mockResolvedValue({ success: true, data: { date: 'Wed', briefing_text: 'Quiet.', news: { available: false, items: [] } } });
    mocks.api.mockResolvedValue({
      success: true,
      data: { picks: [], mode: 'local', note: 'Nothing to pick from yet — talk to me and I will have things to bring up.' },
    });
    render(<DailyBriefingWidget />);
    await screen.findByText(/Nothing to pick from yet/);
    expect(screen.queryByText('From last time')).toBeNull();
  });

  it('an unavailable world endpoint degrades honestly', async () => {
    mocks.executeTool.mockResolvedValue({ success: true, data: { date: 'Wed', briefing_text: 'Quiet.', news: { available: false, items: [] } } });
    mocks.api.mockRejectedValue(new Error('offline'));
    render(<DailyBriefingWidget />);
    await screen.findByText('Your world is quiet right now.');
  });
});
