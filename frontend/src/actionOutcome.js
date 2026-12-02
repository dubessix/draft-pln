// Classify explicit action evidence only. Never infer success from assistant prose.
export function actionOutcome(result) {
  if (!result || typeof result !== 'object') return 'unknown_outcome';
  if (result.pending_confirmation?.confirmation_token || result.status === 'PENDING_CONFIRMATION') return 'awaiting_approval';
  if (result.status === 'ALREADY_DONE') return 'unknown_outcome';
  if (result.status === 'CONFIRMATION_REJECTED') return 'rejected';
  if (result.status === 'CANCELLED' || result.data?.cancelled === true) return 'cancelled';
  if (result.status === 'UNKNOWN_OUTCOME' || /TimeoutError/.test(String(result.error || ''))) return 'unknown_outcome';
  if (result.success === true) return 'completed';
  if (result.success === false) return 'failed';
  return 'unknown_outcome';
}
