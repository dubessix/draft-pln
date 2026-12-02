// A narrow UI equivalent of clicking Yes/No, only for a visible stored action.
// Longer/qualified phrases must go to the assistant for clarification.
export function pendingReply(text) {
  const value = String(text || '').trim().toLowerCase().replace(/[.!?]+$/, '').trim();
  if (['yes', 'yes do it', 'yes, do it', 'approve', 'go ahead'].includes(value)) return 'approve';
  if (['no', 'no cancel', 'no, cancel', 'cancel it', 'reject'].includes(value)) return 'cancel';
  return null;
}
