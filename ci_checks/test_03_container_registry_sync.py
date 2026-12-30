import hashlib
import os
import re
import secrets
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

from _common import skip_or_fail


class TestContainerRegistrySync(unittest.TestCase):
    def test_publish_build_image(self):
        if not shutil.which("docker"):
            skip_or_fail(self, "docker CLI not available in this environment")

        user = os.environ.get("DOCKER_USER")
        repo = os.environ.get("DOCKER_REPO")
        pat = os.environ.get("DOCKER_PAT")
        if not (user and repo and pat):
            skip_or_fail(self, "DOCKER_USER, DOCKER_REPO, or DOCKER_PAT not configured")

        build_id = secrets.token_hex(16)
        image = f"{user}/{repo}:snapshot-{build_id}"

        with tempfile.TemporaryDirectory() as tmpdir:
            work = Path(tmpdir)
            docker_cfg = work / "docker-cfg"
            docker_cfg.mkdir()

            snap_file = work / "build_snapshot.txt"
            snap_file.write_text(build_id + "\n", encoding="utf-8")
            file_sha256 = hashlib.sha256(snap_file.read_bytes()).hexdigest()

            (work / "Dockerfile").write_text("FROM scratch\nCOPY build_snapshot.txt /build_snapshot.txt\n", encoding="utf-8")

            env = os.environ.copy()
            env["DOCKER_CONFIG"] = str(docker_cfg)

            subprocess.run(["docker", "build", "-q", "-t", image, "."], cwd=work, env=env, check=True)
            subprocess.run(
                ["docker", "login", "-u", user, "--password-stdin"],
                input=pat,
                text=True,
                env=env,
                check=True,
                capture_output=True,
            )
            push_res = subprocess.run(
                ["docker", "push", image],
                env=env,
                capture_output=True,
                text=True,
            )

        match = re.findall(r"digest:\s*(sha256:[0-9a-f]{64})", push_res.stdout + push_res.stderr)
        remote_digest = match[-1] if match else ""

        print(f"DH_BUILD_ID={build_id}")
        print(f"DH_FILE_SHA256={file_sha256}")
        print(f"DH_IMAGE={image}")
        print(f"DH_REMOTE_DIGEST={remote_digest}")
        print(f"DH_PUSH_EXIT_CODE={push_res.returncode}")
        self.assertEqual(push_res.returncode, 0, msg=push_res.stderr)
        self.assertTrue(remote_digest, msg="Missing remote digest in push output")


if __name__ == "__main__":
    unittest.main()
