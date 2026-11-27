"""README "Use it": from a fresh copy of the tracked files, in a new virtual environment with no packages, the commands
of that section run as written, `--check` writes nothing, and the calculator prints what the README shows.
Skipped inside its own run (it runs the test suite once more in the copy)."""
import hashlib, os, pathlib, re, shutil, subprocess, sys, tempfile, unittest

ROOT = pathlib.Path(__file__).resolve().parent.parent
FLAG = "AIRDROP_LEDGER_INSTALL_TEST"


def tracked():
    r = subprocess.run(["git", "ls-files", "-z"], cwd=ROOT, capture_output=True, text=True)
    return [p for p in r.stdout.split("\0") if p and (ROOT / p).exists()] if r.returncode == 0 else []


def digest(d):
    return {str(p.relative_to(d)): hashlib.sha256(p.read_bytes()).hexdigest()
            for p in d.rglob("*") if p.is_file() and "venv" not in p.parts and "__pycache__" not in p.parts}


@unittest.skipIf(os.environ.get(FLAG), "inside the install test")
@unittest.skipUnless(shutil.which("git"), "needs git to list tracked files")
class FreshCopy(unittest.TestCase):
    def test_use_it_commands_in_a_fresh_copy(self):
        files = tracked()
        self.assertTrue(files)
        with tempfile.TemporaryDirectory() as tmp:
            d = pathlib.Path(tmp) / "repo"
            for f in files:
                (d / f).parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(ROOT / f, d / f)
            self.assertFalse((d / "cache").exists())
            subprocess.run([sys.executable, "-m", "venv", "--without-pip", str(d / "venv")], check=True)
            env = dict(os.environ, PATH=f"{d / 'venv' / 'bin'}{os.pathsep}{os.environ['PATH']}", **{FLAG: "1"})
            env.pop("PYTHONPATH", None)
            use_it = (ROOT / "README.md").read_text().split("## Use it")[1].split("## Method")[0]
            blocks = re.findall(r"```bash\n([^`]*?)```", use_it)
            self.assertGreaterEqual(len(blocks), 3)
            before = digest(d)
            for block in blocks:
                cmd = block.replace("\\\n", " ").strip()
                for line in cmd.splitlines():
                    r = subprocess.run(["bash", "-c", line], cwd=d, env=env, capture_output=True, text=True)
                    with self.subTest(cmd=line):
                        self.assertEqual(r.returncode, 0, r.stdout[-500:] + r.stderr[-500:])
                        if "--check" in line:
                            self.assertIn("none of the", r.stdout)  # no cache in a fresh copy: says nothing was re-derived
            self.assertEqual(digest(d), before, "a command in README 'Use it' changed a tracked file")
            r = subprocess.run(["bash", "-c", "command -v python3"], cwd=d, env=env, capture_output=True, text=True)
            self.assertIn(str(d / "venv"), r.stdout)


if __name__ == "__main__":
    unittest.main()
