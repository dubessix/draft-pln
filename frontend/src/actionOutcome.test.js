import { describe, it, expect } from 'vitest';
import { actionOutcome } from './actionOutcome';
describe('Explicit action evidence', () => {
 it('never treats a prose response or missing payload as success', () => {
  expect(actionOutcome({ content: 'Done!' })).toBe('unknown_outcome');
  expect(actionOutcome(null)).toBe('unknown_outcome');
 });
 it('prioritizes pending follow-up approval over successful previous step', () => {
  expect(actionOutcome({ success: true, pending_confirmation: { confirmation_token: 'test' } })).toBe('awaiting_approval');
 });
 it('distinguishes terminal outcomes', () => {
  expect(actionOutcome({ success: true })).toBe('completed');
  expect(actionOutcome({ status: 'ALREADY_DONE' })).toBe('unknown_outcome');
  expect(actionOutcome({ success: false })).toBe('failed');
  expect(actionOutcome({ success: false, error: 'TimeoutError: interrupted' })).toBe('unknown_outcome');
  expect(actionOutcome({ status: 'CANCELLED' })).toBe('cancelled');
  expect(actionOutcome({ status: 'CONFIRMATION_REJECTED' })).toBe('rejected');
 });
});
