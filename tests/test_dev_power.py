"""Batch D — Dev Power: GitHub account status, honest commit drafts, day review.

The owner asked for assistant-grade dev help across his TWO GitHub accounts.
The existing github_integration tool (level-2, arg-based, secure push) gained:
  - action='status'       : real account + repo state, honest without tokens
  - action='draft_commit' : conventional-style draft from the REAL diff
and the engine gained the 'what did I do today' day review (journal + commits).
"""

import unittest
from unittest.mock import patch

from backend.app.core import action_journal
from backend.app.core.local_command_engine import match_local_command
from backend.app.tools.github_integration_tool import GitHubIntegrationTool


class _CannedGit(GitHubIntegrationTool):
    """Git subprocesses replaced with canned REAL-shaped output."""

    def __init__(self, porcelain: str = "", revparse: str = "main\n", diffstat: str = " 3 files changed, 12 insertions(+)"):
        super().__init__()
        self._porcelain = porcelain
        self._revparse = revparse
        self._diffstat = diffstat

    async def _execute_git(self, args):
        if args[:2] == ["rev-parse", "--abbrev-ref"]:
            return self._revparse
        if args[:1] == ["status"]:
            return self._porcelain
        if args[:1] == ["diff"]:
            return self._diffstat
        return ""


class GitHubStatusTest(unittest.IsolatedAsyncioTestCase):
    async def test_status_is_honest_without_any_token(self):
        env = {k: v for k, v in __import__("os").environ.items() if not k.startswith(("GITHUB_TOKEN", "GITHUB_USERNAME"))}
        with patch.dict(__import__("os").environ, env, clear=True):
            result = await _CannedGit(porcelain=" M backend/app/main.py\n M docs/plan.md\n").execute(action="status")
        data = result["data"]
        self.assertFalse(data["configured"])
        self.assertFalse(data["accounts"]["account_1"]["configured"])
        self.assertFalse(data["accounts"]["account_2"]["configured"])
        self.assertEqual(data["branch"], "main")
        self.assertEqual(data["changed_files"], 2)
        self.assertIn("0 of 2 GitHub accounts configured", data["message"])

    async def test_status_reports_two_configured_accounts(self):
        env = {
            "GITHUB_TOKEN_1": "real_token_one", "GITHUB_USERNAME_1": "dubessix",
            "GITHUB_TOKEN_2": "real_token_two", "GITHUB_USERNAME_2": "dubessix-work",
        }
        with patch.dict(__import__("os").environ, env, clear=True):
            result = await _CannedGit().execute(action="status")
        accounts = result["data"]["accounts"]
        self.assertTrue(accounts["account_1"]["configured"])
        self.assertEqual(accounts["account_1"]["username"], "dubessix")
        self.assertEqual(accounts["account_2"]["username"], "dubessix-work")
        self.assertIn("2 of 2 GitHub accounts configured", result["data"]["message"])

    async def test_draft_commit_builds_conventional_subject_from_real_files(self):
        result = await _CannedGit(
            porcelain=" M backend/app/core/local_command_engine.py\n A tests/test_dev_power.py\n M docs/ULTRON_NEXT_LEVEL_PLAN.md\n",
        ).execute(action="draft_commit")
        data = result["data"]
        self.assertIsNotNone(data["draft"])
        self.assertTrue(data["subject"].startswith("feat: update 3 files"))
        self.assertIn("- backend/app/core/local_command_engine.py", data["draft"])
        self.assertIn("review and edit", data["message"])

    async def test_draft_commit_handles_staged_and_untracked_formats(self):
        result = await _CannedGit(
            porcelain="M  backend/app/main.py\n M docs/plan.md\n?? tests/test_new.py\n",
        ).execute(action="draft_commit")
        files = result["data"]["files"]
        self.assertIn("backend/app/main.py", files)
        self.assertIn("docs/plan.md", files)
        self.assertIn("tests/test_new.py", files)

    async def test_draft_commit_is_honest_when_tree_is_clean(self):
        result = await _CannedGit().execute(action="draft_commit")
        self.assertIsNone(result["data"]["draft"])
        self.assertIn("clean", result["data"]["message"])

    async def test_unsupported_action_still_rejected(self):
        with patch.dict(__import__("os").environ, {"GITHUB_TOKEN_1": "real_token_one"}, clear=False):
            result = await _CannedGit().execute(action="explode_everything")
        self.assertFalse(result["success"])

    def test_read_only_actions_skip_confirmation_but_writes_stay_gated(self):
        tool = GitHubIntegrationTool()
        self.assertEqual(tool.permission_for_arguments({"action": "status"}), 1)
        self.assertEqual(tool.permission_for_arguments({"action": "draft_commit"}), 1)
        self.assertEqual(tool.permission_for_arguments({"action": "commit_push"}), 2)
        self.assertEqual(tool.permission_for_arguments({"action": "create_repo"}), 2)


class DayReviewTest(unittest.TestCase):
    def test_matches_owner_phrases(self):
        for phrase in ("What did I do today?", "what did i do", "recap my day", "day review"):
            self.assertIsNotNone(match_local_command(phrase), phrase)
        self.assertIsNone(match_local_command("what did the cat do today"))

    def test_reply_reports_the_real_journal(self):
        action_journal.record("create", "saved the refactor notes")
        reply = match_local_command("what did i do today")["reply"]
        self.assertTrue(reply.startswith("Today, Sir:"))
        self.assertIn("saved the refactor notes", reply)

    def test_quiet_day_is_honest(self):
        reply = match_local_command("show my day")["reply"]
        self.assertTrue(reply.startswith(("Today, Sir:", "A quiet day so far")))


if __name__ == "__main__":
    unittest.main()
