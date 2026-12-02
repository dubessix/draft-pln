from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch
from backend.app.security.pending_actions import PendingActionRegistry

class TestDurableClaims(TestCase):
 def test_failed_claim_does_not_authorize_or_lose_pending_action(self):
  with TemporaryDirectory() as folder:
   path = Path(folder)/'pending.json'
   with patch.object(PendingActionRegistry, '_store_path', return_value=path):
    pending=PendingActionRegistry(persist=True); token=pending.create('demo','s',{'action':'x'})['confirmation_token']
    with patch.object(Path, 'write_text', side_effect=OSError('disk full')):
     result=pending.claim(token,'s'); self.assertFalse(result['valid']); self.assertEqual(result['reason'],'persistence_unavailable')
    self.assertTrue(pending.claim(token,'s')['valid'])
    after_restart=PendingActionRegistry(persist=True)
    self.assertFalse(after_restart.claim(token,'s')['valid'])
 def test_failed_cancel_is_not_reported_as_cancelled(self):
  with TemporaryDirectory() as folder:
   with patch.object(PendingActionRegistry,'_store_path',return_value=Path(folder)/'pending.json'):
    pending=PendingActionRegistry(persist=True); token=pending.create('demo','s',{})['confirmation_token']
    with patch.object(Path,'write_text',side_effect=OSError('disk full')):
     self.assertFalse(pending.claim(token,'s',cancel=True)['valid'])
    self.assertTrue(pending.claim(token,'s',cancel=True)['valid'])
