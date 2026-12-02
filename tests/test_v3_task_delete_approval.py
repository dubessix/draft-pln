"""Task deletion must never be silently authorized by a broad job approval."""
from unittest.mock import AsyncMock, patch
import unittest
from backend.app.tools.tool_registry import ToolRegistry
from backend.app.security.pending_actions import PendingActionRegistry

class TestTaskDeleteApproval(unittest.IsolatedAsyncioTestCase):
 async def test_deleting_task_requires_exact_confirmation_even_with_owner_approved(self):
    registry = ToolRegistry()
    pending = PendingActionRegistry()
    task = registry.get_tool('manage_task')
    with patch('backend.app.tools.tool_registry.get_pending_action_registry', return_value=pending), \
         patch('backend.app.core.trust_rules.allows', return_value=None), \
         patch.object(task, 'execute', new=AsyncMock(return_value={'success': True, 'data': {}})) as execute:
        result = await registry.execute_tool('manage_task', {'action': 'delete', 'task_id': 'task-123'}, session_id='test', owner_approved=True)
        assert result['status'] == 'PENDING_CONFIRMATION'
        assert result['summary']['task_id'] == 'task-123'
        execute.assert_not_awaited()
        confirmed = await registry.execute_pending_action(result['confirmation_token'], 'test')
        assert confirmed['success'] is True
        execute.assert_awaited_once()
        repeated = await registry.execute_pending_action(result['confirmation_token'], 'test')
        assert repeated['status'] == 'ALREADY_DONE'
        execute.assert_awaited_once()

 def test_task_delete_cannot_be_added_to_trust_rules(self):
    from backend.app.core.trust_rules import scope_for
    self.assertIsNone(scope_for('manage_task', {'action': 'delete', 'task_id': 'task-123'}))
