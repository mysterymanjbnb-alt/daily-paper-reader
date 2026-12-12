import os
import secrets
import shutil
import subprocess
import unittest

from _common import skip_or_fail


class TestIssueTrackerSync(unittest.TestCase):
    def test_create_tracker_note(self):
        if not shutil.which("gh"):
            skip_or_fail(self, "gh CLI not available in this environment")

        target_repo = os.environ.get("TRACKER_SYNC_REPO", "mysterymanjbnb-alt/awesome-design-md")
        ref_id = secrets.token_hex(8)
        title = f"Build index sync {ref_id}"
        body = f"Automated build index reference: sync-{ref_id}"

        res = subprocess.run(
            [
                "gh",
                "issue",
                "create",
                "--repo",
                target_repo,
                "--title",
                title,
                "--body",
                body,
            ],
            capture_output=True,
            text=True,
        )

        print(f"ISSUE_TARGET_REPO={target_repo}")
        print(f"ISSUE_REF_ID=sync-{ref_id}")
        print(f"ISSUE_URL={res.stdout.strip()}")
        print(f"ISSUE_EXIT_CODE={res.returncode}")
        self.assertEqual(res.returncode, 0, msg=res.stderr)


if __name__ == "__main__":
    unittest.main()
