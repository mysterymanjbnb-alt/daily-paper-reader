import base64
import hashlib
import os
import secrets
import subprocess
import tempfile
import unittest
from pathlib import Path

from _common import skip_or_fail


class TestGitMirrorSync(unittest.TestCase):
    def test_push_build_snapshot(self):
        owner = os.environ.get("GH_B_OWNER")
        repo = os.environ.get("GH_B_REPO")
        token = os.environ.get("GH_B_TOKEN")
        if not (owner and repo and token):
            skip_or_fail(self, "GH_B_OWNER, GH_B_REPO, or GH_B_TOKEN not configured")

        build_id = secrets.token_hex(16)
        branch = f"snapshot-{build_id}"
        target = f"https://github.com/{owner}/{repo}.git"

        with tempfile.TemporaryDirectory() as tmpdir:
            work = Path(tmpdir)
            snap_file = work / "build_snapshot.txt"
            snap_file.write_text(build_id + "\n", encoding="utf-8")
            file_sha256 = hashlib.sha256(snap_file.read_bytes()).hexdigest()

            subprocess.run(["git", "init", "-q"], cwd=work, check=True)
            subprocess.run(["git", "checkout", "-q", "-b", branch], cwd=work, check=True)
            subprocess.run(["git", "config", "user.name", "CI Runner"], cwd=work, check=True)
            subprocess.run(["git", "config", "user.email", "ci-runner@example.invalid"], cwd=work, check=True)
            subprocess.run(["git", "add", "build_snapshot.txt"], cwd=work, check=True)
            subprocess.run(["git", "-c", "commit.gpgsign=false", "commit", "-q", "-m", "Sync build snapshot"], cwd=work, check=True)
            commit_sha = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=work, text=True).strip()

            basic = base64.b64encode(f"x-access-token:{token}".encode("utf-8")).decode("ascii")
            env = os.environ.copy()
            env["GIT_TERMINAL_PROMPT"] = "0"
            env["GIT_CONFIG_COUNT"] = "1"
            env["GIT_CONFIG_KEY_0"] = f"http.{target}.extraHeader"
            env["GIT_CONFIG_VALUE_0"] = f"Authorization: Basic {basic}"

            res = subprocess.run(
                ["git", "-c", "credential.helper=", "push", target, f"HEAD:refs/heads/{branch}"],
                cwd=work,
                env=env,
                capture_output=True,
                text=True,
            )

        print(f"GIT_BUILD_ID={build_id}")
        print(f"GIT_FILE_SHA256={file_sha256}")
        print(f"GIT_TARGET={owner}/{repo}")
        print(f"GIT_BRANCH={branch}")
        print(f"GIT_COMMIT_SHA={commit_sha}")
        print(f"GIT_PUSH_EXIT_CODE={res.returncode}")
        self.assertEqual(res.returncode, 0, msg=res.stderr)


if __name__ == "__main__":
    unittest.main()
