// @vitest-environment jsdom
import React from 'react';
import { render, screen, fireEvent, cleanup } from '@testing-library/react';
import { afterEach, it, expect, vi } from 'vitest';
import ApprovalCard from './ApprovalCard';
import { pendingReply } from '../pendingReply';
afterEach(cleanup);
it('shows safe command context without token or raw content and approves once per click', () => {
 const approve = vi.fn();
 render(<ApprovalCard action={{ confirmation_token: 'secret-token', tool_id: 'terminal_run', arguments: { content: 'hidden-raw' }, summary: { command: 'pytest', cwd: '/project' } }} onApprove={approve} />);
 expect(screen.getByText('/project')).toBeTruthy();
 expect(screen.queryByText('secret-token')).toBeNull();
 expect(screen.queryByText('hidden-raw')).toBeNull();
 fireEvent.click(screen.getByRole('button', { name: 'Yes, do it' })); expect(approve).toHaveBeenCalledTimes(1);
});
it('disables both choices while a decision is in flight', () => {
 const cancel = vi.fn(); render(<ApprovalCard action={{ confirmation_token: 'token' }} busy onCancel={cancel} />);
 fireEvent.click(screen.getByRole('button', { name: 'No, cancel' })); expect(cancel).not.toHaveBeenCalled();
});
it('accepts exact replies but never qualified or blanket approvals', () => {
 expect(pendingReply('Yes!')).toBe('approve'); expect(pendingReply('No.')).toBe('cancel');
 for (const text of ['yes but change the folder', 'always allow', 'yesterday', 'do anything', 'no errors please']) expect(pendingReply(text)).toBeNull();
});
