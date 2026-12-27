"""Run with: python3 -m unittest discover tests"""
import importlib.machinery
import importlib.util
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parent.parent / "twinfin"
sys.dont_write_bytecode = True
os.environ["LC_ALL"] = "C"
loader = importlib.machinery.SourceFileLoader("twinfin", str(SCRIPT))
tf = importlib.util.module_from_spec(importlib.util.spec_from_loader("twinfin", loader))
loader.exec_module(tf)

GOOD = {"ip": "198.51.100.7", "city": "", "country": "", "secured": True}
PLAIN = {**GOOD, "secured": None}


def state(apps=None, channels=1, outside=()):
    channel = {"name": "twin-u1000", "apps": apps or {}, "holders": [], "traffic": None}
    return {"channels": [channel] * channels, "outside": list(outside)}


class Levels(unittest.TestCase):
    def level(self, st, **ips):
        return tf.judge(st, {{"main": "", "twin": "twin-u1000"}[k]: v for k, v in ips.items()})[0]

    def test_levels(self):
        used = state({"App": [1]})
        self.assertEqual(self.level(state(channels=0)), "off")
        self.assertEqual(self.level(state()), "wait")
        self.assertEqual(self.level(state(), twin=GOOD), "idle")
        self.assertEqual(self.level(used, twin=GOOD), "ok")
        self.assertEqual(self.level(used, twin=None), "bad")
        self.assertEqual(self.level(used, twin={**GOOD, "secured": False}), "bad")
        self.assertEqual(self.level(state(channels=0, outside=["App"])), "bad")

    def test_generic_check_compares_addresses(self):
        self.assertEqual(self.level(state(), main=PLAIN, twin=PLAIN), "bad")
        self.assertEqual(self.level(state(), main={**PLAIN, "ip": "203.0.113.9"}, twin=PLAIN), "idle")

    def test_parse_ip_ignores_surrounding_output(self):
        self.assertEqual(tf.parse_ip('log\n{"ip": "198.51.100.7"}\n')["ip"], "198.51.100.7")


class DesktopFiles(unittest.TestCase):
    ENTRY = ("[Desktop Entry]\nName=Demo\nName[de]=Demo\nExec=env A=1 /usr/bin/demo %U\n"
             "DBusActivatable=true\n\n[Desktop Action new]\nName=New\nExec=demo --new\n")

    def test_wrap(self):
        text = tf.wrap_desktop(self.ENTRY, "/x/twinfin")
        self.assertIn("Exec=/x/twinfin run -- env A=1 /usr/bin/demo %U\n", text)
        self.assertIn("Exec=/x/twinfin run -- demo --new\n", text)
        self.assertIn("Name=Demo (VPN)\n", text)
        self.assertIn("Name=New\n", text)
        self.assertNotIn("DBusActivatable", text)

    def test_program_of(self):
        self.assertEqual(tf.program_of("env A=1 /usr/bin/demo %U"), "demo")
        self.assertEqual(tf.program_of('"/opt/My App/demo" --x'), "demo")


class CommandLine(unittest.TestCase):
    """Runs the real script in an empty home folder."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.home = Path(self.tmp.name)
        self.system = self.home / "system/applications"
        self.system.mkdir(parents=True)
        (self.system / "demo.desktop").write_text(DesktopFiles.ENTRY)
        (self.system / "flat.desktop").write_text("[Desktop Entry]\nName=Flat\nExec=flatpak run a.b.C\n")
        self.conf = self.home / "my tunnel.conf"
        self.conf.write_text("[Interface]\n")
        self.conf.chmod(0o600)
        (self.home / "bin").mkdir()
        fake = self.home / "bin/vopono"
        fake.write_text('#!/bin/sh\nfor a in "$@"; do echo "[$a]"; done\n')
        fake.chmod(0o755)
        self.local = self.home / ".local/share/applications"

    def run_it(self, *args, code=0):
        env = {"HOME": str(self.home), "PATH": f"{self.home}/bin:{os.environ['PATH']}", "LC_ALL": "C",
               "XDG_DATA_DIRS": str(self.system.parent), "XDG_RUNTIME_DIR": str(self.home),
               "TWINFIN_ETC": str(self.home / "etc")}
        done = subprocess.run([sys.executable, str(SCRIPT), *args], capture_output=True, text=True, env=env)
        self.assertEqual(done.returncode, code, done.stdout + done.stderr)
        return done.stdout + done.stderr

    def files(self):
        return sorted(str(p.relative_to(self.home)) for p in self.home.rglob("*")
                      if p.is_file() or p.is_symlink())

    def test_everything_is_gone_after_uninstall(self):
        before = self.files()
        self.run_it("setup", str(self.conf), "--check", "https://check.example/ip")
        self.run_it("install", "--no-root")
        self.run_it("add", "Demo")
        self.assertIn("run -- demo --new", (self.local / "demo.desktop").read_text())
        self.assertEqual(self.run_it("list").strip(), "Demo  (demo)")
        self.run_it("uninstall")
        self.assertEqual(self.files(), before)

    def test_add_and_remove(self):
        self.run_it("add", "demo", code=1)  # no tunnel yet
        self.run_it("setup", str(self.conf))
        self.run_it("add", "demo")
        self.run_it("add", "flat", code=1)
        self.run_it("remove", "Demo")
        self.assertEqual(list(self.local.glob("demo*")), [])
        self.assertEqual(self.run_it("list"), "")

    def test_own_file_is_kept_and_restored(self):
        self.run_it("setup", str(self.conf))
        self.local.mkdir(parents=True)
        own = self.local / "demo.desktop"
        own.write_text("[Desktop Entry]\nName=Demo\nExec=my-wrapper\n")
        self.run_it("add", "demo", code=1)
        self.run_it("add", "demo", "--force")
        self.assertNotIn("my-wrapper", own.read_text())
        self.run_it("remove", "demo")
        self.assertIn("my-wrapper", own.read_text())

    def test_run_quotes_arguments(self):
        self.run_it("setup", str(self.conf), "--channel", "vpn")
        out = self.run_it("run", "--", "demo", "a b", "it's", "--flag")
        self.assertIn("[demo 'a b' 'it'\"'\"'s' --flag]", out)
        self.assertIn("[vpn]", out)
        self.assertIn("[demo 'cost$$5']", self.run_it("run", "--", "demo", "cost$5"))

    def test_comments_are_removed_for_vopono(self):
        self.run_it("setup", str(self.conf))
        self.assertIn(f"[{self.conf}]", self.run_it("run", "--", "demo"))
        self.conf.write_text("#\n# Made by a provider\n#\n[Interface]\nAddress = 192.0.2.1/32\n")
        copy = self.home / "twinfin-tunnel.conf"
        self.assertIn(f"[{copy}]", self.run_it("run", "--", "demo"))
        self.assertEqual(copy.read_text(), "[Interface]\nAddress = 192.0.2.1/32\n")
        self.assertEqual(copy.stat().st_mode & 0o777, 0o600)
        self.run_it("uninstall")
        self.assertFalse(copy.exists())

    def test_root_parts_are_installed_and_removed(self):
        for name, body in (("sudo", 'exec "$@"'), ("systemctl", "exit 0"), ("apparmor_parser", 'echo "$@" >> "$HOME/parser.log"'),
                           ("ip", "exit 0")):
            fake = self.home / "bin" / name
            fake.write_text(f"#!/bin/sh\n{body}\n")
            fake.chmod(0o755)
        profile, local = self.home / "etc/apparmor.d/wg", self.home / "etc/apparmor.d/local/wg"
        unit = self.home / "etc/systemd/system/twinfin-route.service"
        local.parent.mkdir(parents=True)
        profile.write_text("profile wg {}\n")
        self.run_it("setup", str(self.conf))
        self.assertNotIn("AppArmor", self.run_it("run", "--", "demo"))  # not active in the kernel
        (self.home / "etc/enabled").write_text("Y\n")
        for own in (None, "/own/rule r,\n"):
            if own:
                local.write_text(own)
            self.run_it("setup", str(self.conf))
            self.assertIn("AppArmor still blocks", self.run_it("run", "--", "demo"))
            self.assertIn("AppArmor still blocks", self.run_it("install", "--no-root"))
            self.run_it("install")
            self.run_it("install")
            self.assertEqual(local.read_text(), (own or "") + tf.WG_RULE + "\n")
            self.assertIn("lookup main pref 100", unit.read_text())
            self.assertNotIn("AppArmor", self.run_it("run", "--", "demo"))
            self.run_it("uninstall")
            self.assertEqual(local.read_text() if local.exists() else None, own)
            self.assertFalse(unit.exists())
        # loaded once per install and once per uninstall
        self.assertEqual((self.home / "parser.log").read_text(), f"-r {profile}\n" * 4)

    def test_bad_input(self):
        self.run_it("setup", str(self.system / "demo.desktop"), code=1)
        self.run_it("setup", str(self.conf), "--channel", "muchtoolong", code=1)
        self.run_it("setup", str(self.conf), "--check", "ftp://x", code=1)
        self.run_it("remove", "demo", code=1)


if __name__ == "__main__":
    unittest.main()
