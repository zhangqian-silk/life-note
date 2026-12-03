#!/usr/bin/env python3
"""Unit tests for launch/tools/envctl.py."""

import importlib.util
import json
import pathlib
import plistlib
import tempfile
import unittest
from unittest import mock

ROOT = pathlib.Path(__file__).resolve().parent.parent
ENVCTL_PATH = ROOT / "launch" / "tools" / "envctl.py"
MANIFEST_PATH = ROOT / "launch" / "config" / "tools.json"

spec = importlib.util.spec_from_file_location("envctl", ENVCTL_PATH)
envctl = importlib.util.module_from_spec(spec)
assert spec.loader is not None
spec.loader.exec_module(envctl)


class EnvctlTests(unittest.TestCase):
    def test_manifest_schema(self):
        data = json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))
        self.assertEqual(data["schema_version"], 1)
        ids = [t["id"] for t in data["tools"]]
        self.assertEqual(len(ids), len(set(ids)), "Duplicate tool IDs in tools.json")
        for required in ("git", "git-lfs", "zsh", "node", "pnpm", "python3", "uv", "fzf", "zoxide", "codex", "claude", "iterm2", "code", "duti", "xcodes"):
            self.assertIn(required, ids)

    def test_channel_classification(self):
        home = "/Users/alice"
        self.assertEqual(
            envctl.classify_channel("codex", "/opt/homebrew/bin/codex", "/opt/homebrew/Caskroom/codex/0.173.0/bin/codex", "brew", home),
            "homebrew-cask",
        )
        self.assertEqual(
            envctl.classify_channel("node", "/opt/homebrew/opt/node@24/bin/node", "/opt/homebrew/Cellar/node@24/24.23.0/bin/node", "brew", home),
            "homebrew-formula",
        )
        self.assertEqual(
            envctl.classify_channel("claude", f"{home}/.local/bin/claude", f"{home}/.local/share/claude/versions/2.1.331", "apt", home),
            "official-native",
        )
        self.assertEqual(
            envctl.classify_channel("codex", f"{home}/.local/bin/codex", f"{home}/.codex/packages/standalone/releases/0.173.0/bin/codex", "apt", home),
            "official-native",
        )
        self.assertEqual(
            envctl.classify_channel("claude", f"{home}/.local/bootstrap-node/bin/claude", f"{home}/.local/bootstrap-node/lib/node_modules/@anthropic-ai/claude-code/cli.js", "apt", home),
            "bootstrap-node",
        )
        self.assertEqual(
            envctl.classify_channel("fzf", f"{home}/.fzf/bin/fzf", f"{home}/.fzf/bin/fzf", "apt", home),
            "official-git",
        )
        self.assertEqual(
            envctl.classify_channel("node", f"{home}/.local/share/mise/shims/node", f"{home}/.local/share/mise/installs/node/24.0.0/bin/node", "apt", home),
            "mise",
        )
        self.assertEqual(
            envctl.classify_channel("node", f"{home}/.nvm/versions/node/v24.20.0/bin/node", f"{home}/.nvm/versions/node/v24.20.0/bin/node", "apt", home),
            "nvm",
        )
        self.assertEqual(
            envctl.classify_channel(
                "codex",
                f"{home}/.nvm/versions/node/v24.20.0/bin/codex",
                f"{home}/.nvm/versions/node/v24.20.0/lib/node_modules/@openai/codex/bin/codex.js",
                "apt",
                home,
            ),
            "npm-global",
        )
        self.assertEqual(
            envctl.classify_channel(
                "code",
                "/opt/homebrew/bin/code",
                "/Applications/Visual Studio Code.app/Contents/Resources/app/bin/code",
                "brew",
                home,
            ),
            "homebrew-cask",
        )
        self.assertEqual(
            envctl.classify_channel(
                "code",
                "/Applications/Visual Studio Code.app/Contents/Resources/app/bin/code",
                "/Applications/Visual Studio Code.app/Contents/Resources/app/bin/code",
                "brew",
                home,
            ),
            "app-bundle",
        )
        self.assertEqual(
            envctl.classify_channel("git", "/usr/bin/git", "/usr/bin/git", "apt", home),
            "system-pkg-apt",
        )

    def test_semver_comparison(self):
        self.assertTrue(envctl.version_meets("v24.20.0", "22.0.0"))
        self.assertFalse(envctl.version_meets("v18.19.1", "22.0.0"))
        self.assertTrue(envctl.version_meets("0.55.0 (abc)", "0.48.0"))
        self.assertFalse(envctl.version_meets("0.44.1 (debian)", "0.48.0"))

    def test_path_redaction(self):
        self.assertEqual(envctl.redact_path("/home/user/.local/bin/claude", "/home/user"), "~/.local/bin/claude")
        self.assertEqual(
            envctl.redact_path("/data00/home/user/.local/share/claude/versions/2.1.0", "/home/user", "/data00/home/user"),
            "~/.local/share/claude/versions/2.1.0",
        )
        self.assertEqual(
            envctl.classify_channel(
                "claude",
                "/home/user/.local/bin/claude",
                "/data00/home/user/.local/share/claude/versions/2.1.0",
                "apt",
                "/home/user",
                "/data00/home/user",
            ),
            "official-native",
        )
        self.assertEqual(envctl.redact_path("/usr/bin/git", "/home/user"), "/usr/bin/git")

    def test_dashboard_html_renders_and_escapes(self):
        snap = envctl.build_snapshot(MANIFEST_PATH, check_net=False)
        page = envctl.render_dashboard_html(snap)
        self.assertIn("envctl 本地环境观测看板", page)
        self.assertIn("127.0.0.1", page)
        self.assertIn("Codex CLI", page)
        self.assertIn("Claude Code", page)

    def test_app_bundle_inspection(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = pathlib.Path(tmp)
            app = root / "iTerm.app"
            contents = app / "Contents"
            contents.mkdir(parents=True)
            with (contents / "Info.plist").open("wb") as f:
                plistlib.dump({"CFBundleShortVersionString": "3.7.9"}, f)

            installed, ver, chan = envctl.inspect_app_bundle(str(app), "iterm2", caskroom_dirs=(str(root / "Caskroom"),))
            self.assertTrue(installed)
            self.assertEqual(ver, "3.7.9")
            self.assertEqual(chan, "app-bundle")

            (root / "Caskroom" / "iterm2").mkdir(parents=True)
            installed2, ver2, chan2 = envctl.inspect_app_bundle(str(app), "iterm2", caskroom_dirs=(str(root / "Caskroom"),))
            self.assertTrue(installed2)
            self.assertEqual(ver2, "3.7.9")
            self.assertEqual(chan2, "homebrew-cask")

    def test_iterm2_dynamic_profile_manifest(self):
        profile_path = ROOT / "launch" / "config" / "iterm2-profile.json"
        data = json.loads(profile_path.read_text(encoding="utf-8"))
        self.assertIn("Profiles", data)
        self.assertGreaterEqual(len(data["Profiles"]), 1)
        prof = data["Profiles"][0]
        self.assertEqual(prof["Guid"], "5F3A7B10-8C4E-4A92-B6E1-202612030001")
        self.assertIn("MesloLGSNerdFontMono-Regular", prof["Normal Font"])
        self.assertTrue(prof["Draw Powerline Glyphs"])
        self.assertIn("Background Color", prof)

    def test_upgrade_blocks_on_conflict(self):
        fake_snap = {
            "host": {"os": "macos", "distro": "macOS 15", "pkg_manager": "brew"},
            "tools": [
                {
                    "id": "codex",
                    "name": "Codex CLI",
                    "optional": False,
                    "installed": True,
                    "status": "conflict",
                    "channel": "homebrew-cask",
                    "version": "0.173.0",
                    "install_cmd": "brew install --cask codex",
                    "upgrade_cmd": "brew upgrade --cask codex",
                    "manual_hint": None,
                }
            ],
        }
        with mock.patch.object(envctl, "build_snapshot", return_value=fake_snap):
            rc = envctl.run_install_or_upgrade(
                action="upgrade",
                manifest_path=MANIFEST_PATH,
                only=["codex"],
                include_optional=True,
                dry_run=True,
                assume_yes=False,
            )
            self.assertEqual(rc, 1)


if __name__ == "__main__":
    unittest.main()
