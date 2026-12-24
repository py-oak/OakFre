import os
import subprocess
import tempfile
import unittest
from pathlib import Path


class OakFreCliTest(unittest.TestCase):
    def test_update_refreshes_apt_then_upgrades_oakfre(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            temp_path = Path(temp_dir)
            bin_path = temp_path / "bin"
            bin_path.mkdir()
            call_log = temp_path / "apt-calls"

            fake_id = bin_path / "id"
            fake_id.write_text("#!/bin/sh\nprintf '0\\n'\n")
            fake_id.chmod(0o755)
            fake_apt = bin_path / "apt-get"
            fake_apt.write_text(
                "#!/bin/sh\n"
                "printf '%s\\n' \"$*\" >> \"$APT_CALL_LOG\"\n"
            )
            fake_apt.chmod(0o755)

            environment = os.environ.copy()
            environment["PATH"] = f"{bin_path}:{environment['PATH']}"
            environment["APT_CALL_LOG"] = str(call_log)
            result = subprocess.run(
                [
                    "/bin/sh",
                    str(Path(__file__).parents[1] / "packaging" / "oakfre-cli"),
                    "update",
                ],
                env=environment,
                capture_output=True,
                text=True,
                check=False,
            )

            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual(
                call_log.read_text().splitlines(),
                ["update", "install --only-upgrade oakfre-player"],
            )


if __name__ == "__main__":
    unittest.main()
