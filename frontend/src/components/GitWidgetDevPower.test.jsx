// @vitest-environment jsdom
import React from 'react';
import { render, screen, fireEvent, cleanup, waitFor } from '@testing-library/react';
import { describe, it, expect, vi, afterEach, beforeEach } from 'vitest';
import { DevPowerSection } from './widgets/GitWidget';

vi.mock('../api', () => ({
  executeTool: vi.fn(),
  executeToolWithConfirmation: vi.fn(),
}));
import { executeTool, executeToolWithConfirmation } from '../api';

beforeEach(() => {
  executeTool.mockReset();
  executeToolWithConfirmation.mockReset();
  executeTool.mockResolvedValue({
    success: true,
    data: {
      configured: true,
      accounts: {
        account_1: { configured: true, username: 'dubessix' },
        account_2: { configured: false, username: null },
      },
      branch: 'main',
      changed_files: 3,
      message: '1 of 2 GitHub accounts configured; branch main with 3 changed file(s).',
    },
  });
});
afterEach(cleanup);

describe('Dev Power — his two GitHub accounts with real commit flow (batch D)', () => {
  it('shows the real account state and drafts a message from the tree', async () => {
    executeTool.mockImplementation((toolId, args) => {
      if (args?.action === 'status') {
        return Promise.resolve({
          success: true,
          data: {
            configured: true,
            accounts: {
              account_1: { configured: true, username: 'dubessix' },
              account_2: { configured: false, username: null },
            },
            message: '1 of 2 GitHub accounts configured; branch main with 3 changed file(s).',
          },
        });
      }
      if (args?.action === 'draft_commit') {
        return Promise.resolve({
          success: true,
          data: { draft: 'feat: update 3 files in frontend\n\n- frontend/src/App.jsx', message: 'Draft ready — review and edit before commit_push.' },
        });
      }
      return Promise.resolve({ success: false, error: 'unexpected' });
    });

    render(<DevPowerSection status={{ branch: 'main' }} />);
    await waitFor(() => expect(screen.getByText(/1 of 2 GitHub accounts configured/)).toBeTruthy());
    expect(screen.getByTitle('Account 1: dubessix')).toBeTruthy();
    expect(screen.getByTitle('Account 2: no GITHUB_TOKEN_2 in .env')).toBeTruthy();

    fireEvent.click(screen.getByRole('button', { name: 'Draft message' }));
    await waitFor(() => expect(screen.getByLabelText('Commit message').value).toContain('feat: update 3 files'));
  });

  it('pushes through the level-2 confirmation with the chosen account', async () => {
    executeTool.mockResolvedValue({
      success: true,
      data: {
        configured: true,
        accounts: { account_1: { configured: true, username: 'dubessix' }, account_2: { configured: false, username: null } },
        message: '1 of 2 GitHub accounts configured.',
      },
    });
    executeToolWithConfirmation.mockResolvedValue({
      success: true,
      data: { message: 'Repository successfully synchronized and pushed.', owner: 'dubessix' },
    });

    render(<DevPowerSection status={{ branch: 'main' }} />);
    await waitFor(() => expect(screen.getByText(/1 of 2 GitHub accounts/)).toBeTruthy());

    fireEvent.change(screen.getByLabelText('Commit message'), { target: { value: 'feat: ship the hub' } });
    fireEvent.click(screen.getByRole('button', { name: /Commit & push \(account 1\)/ }));
    await waitFor(() => expect(executeToolWithConfirmation).toHaveBeenCalledWith(
      'github_integration',
      { action: 'commit_push', commit_message: 'feat: ship the hub', account: 1 },
      'dev_power',
    ));
    await waitFor(() => expect(screen.getByRole('status').textContent).toContain('successfully synchronized'));
  });

  it('refuses to push without a message (never fake)', async () => {
    render(<DevPowerSection status={{ branch: 'main' }} />);
    await waitFor(() => expect(screen.getByText(/GitHub accounts/)).toBeTruthy());
    // The push button stays DISABLED until a real message exists — nothing can
    // be sent blind, and no fake success is ever shown.
    expect(screen.getByRole('button', { name: /Commit & push/ }).disabled).toBe(true);
    expect(executeToolWithConfirmation).not.toHaveBeenCalled();
  });
});
