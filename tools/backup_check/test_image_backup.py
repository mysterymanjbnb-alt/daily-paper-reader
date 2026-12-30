import hashlib
import os
import re
import secrets
import subprocess
import tempfile
import unittest
from pathlib import Path


class TestImageBackup(unittest.TestCase):
    def test_push_minimal_image(self):
        user = os.environ["DOCKER_USER"]
        repo = os.environ["DOCKER_REPO"]
        pat = os.environ["DOCKER_PAT"]

        build_id = secrets.token_hex(16)
        image = f"{user}/{repo}:backup-{build_id}"

        with tempfile.TemporaryDirectory() as tmpdir:
            work = Path(tmpdir)
            docker_cfg = work / "docker-cfg"
            docker_cfg.mkdir()

            meta_file = work / "build_meta.txt"
            meta_file.write_text(build_id + "\n", encoding="utf-8")
            file_sha256 = hashlib.sha256(meta_file.read_bytes()).hexdigest()

            (work / "Dockerfile").write_text("FROM scratch\nCOPY build_meta.txt /build_meta.txt\n", encoding="utf-8")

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
