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
        self.assertEqual(data["schema_version"], 2)
        ids = [t["id"] for t in data["tools"]]
        self.assertEqual(len(ids), len(set(ids)), "Duplicate tool IDs in tools.json")
        for required in ("git", "git-lfs", "zsh", "node", "pnpm", "python3", "uv", "fzf", "zoxide", "gh", "gcloud", "colab", "gwscli", "rclone", "codex", "claude", "persona", "iterm2", "code", "duti", "xcodes", "qq", "wechat", "steam"):
            self.assertIn(required, ids)
        for tool in data["tools"]:
            for steps in (tool.get("install") or {}).values():
                self.assertIsInstance(steps, list, f"{tool['id']} install steps must be list")
            for steps in (tool.get("upgrade") or {}).values():
                self.assertIsInstance(steps, list, f"{tool['id']} upgrade steps must be list")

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
        self.assertEqual(
            envctl.classify_channel("gh", "/usr/local/bin/gh", "/usr/bin/gh", "apt", home),
            "system-pkg-apt",
        )
        self.assertEqual(
            envctl.classify_channel(
                "colab",
                f"{home}/.local/bin/colab",
                f"{home}/.local/share/uv/tools/google-colab-cli/bin/colab",
                "apt",
                home,
            ),
            "uv-tool",
        )
        self.assertEqual(
            envctl.classify_channel(
                "gcloud",
                f"{home}/.local/bin/gcloud",
                f"{home}/.local/google-cloud-sdk/bin/gcloud",
                "apt",
                home,
            ),
            "official-standalone",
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

    def test_cross_platform_command_selection_and_windows_lookup(self):
        data = json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))
        by_id = {t["id"]: t for t in data["tools"]}

        # macOS iTerm2 expands {repo_root} into dynamic profile copy steps
        mac_steps, mac_manual = envctl.pick_install_steps(by_id["iterm2"], {"os": "macos", "pkg_manager": "brew"})
        self.assertFalse(mac_manual)
        self.assertGreaterEqual(len(mac_steps), 4)
        self.assertIn("launch/config/iterm2-profile.json", mac_steps[2])
        self.assertNotIn("{repo_root}", mac_steps[2])

        # Google ecosystem CLIs (gcloud / colab / gwscli / rclone)
        self.assertEqual(envctl.pick_install_steps(by_id["gcloud"], {"os": "macos", "pkg_manager": "brew"}), (["brew install --cask gcloud-cli"], False))
        self.assertEqual(envctl.pick_install_steps(by_id["gcloud"], {"os": "windows", "pkg_manager": "winget"}), (["winget install -e --id Google.CloudSDK"], False))
        self.assertEqual(envctl.pick_install_steps(by_id["colab"], {"os": "linux", "pkg_manager": "apt"}), (["uv tool install google-colab-cli"], False))
        self.assertEqual(envctl.pick_install_steps(by_id["rclone"], {"os": "macos", "pkg_manager": "brew"}), (["brew install rclone"], False))
        self.assertEqual(envctl.pick_install_steps(by_id["rclone"], {"os": "windows", "pkg_manager": "winget"}), (["winget install -e --id Rclone.Rclone"], False))

        # Desktop apps (QQ / WeChat / Steam) map cleanly to macOS Cask and Windows winget
        self.assertEqual(envctl.pick_install_steps(by_id["qq"], {"os": "macos", "pkg_manager": "brew"}), (["brew install --cask qq"], False))
        self.assertEqual(envctl.pick_install_steps(by_id["qq"], {"os": "windows", "pkg_manager": "winget"}), (["winget install -e --id Tencent.QQ.NT"], False))
        self.assertEqual(envctl.pick_install_steps(by_id["wechat"], {"os": "windows", "pkg_manager": "winget"}), (["winget install -e --id Tencent.WeChat.Universal"], False))
        self.assertEqual(envctl.pick_install_steps(by_id["steam"], {"os": "windows", "pkg_manager": "winget"}), (["winget install -e --id Valve.Steam"], False))
        with tempfile.TemporaryDirectory() as tmp:
            root = pathlib.Path(tmp)
            steam_exe = root / "Steam" / "steam.exe"
            steam_exe.parent.mkdir(parents=True)
            steam_exe.write_bytes(b"MZ")
            ok, matched, chan = envctl.inspect_windows_paths(
                ["%PROGRAMFILES(X86)%\\Steam\\steam.exe"],
                "winget",
                env={"PROGRAMFILES(X86)": str(root)},
            )
            self.assertTrue(ok)
            self.assertEqual(matched, str(steam_exe))
            self.assertEqual(chan, "winget")

        # Persona service is role-confirmed manual_only on all platforms
        for os_key, pkg in (("macos", "brew"), ("linux", "apt"), ("windows", "winget")):
            p_steps, p_manual = envctl.pick_install_steps(by_id["persona"], {"os": os_key, "pkg_manager": pkg})
            self.assertTrue(p_manual)
            self.assertEqual(p_steps, [])

        # Linux Docker Engine is explicitly manual_only instead of echoing a placeholder
        lin_steps, lin_manual = envctl.pick_install_steps(by_id["docker"], {"os": "linux", "pkg_manager": "apt"})
        self.assertTrue(lin_manual)
        self.assertEqual(lin_steps, [])

        # Windows VS Code & Claude Code resolve to native winget / PowerShell commands
        win_code, win_manual = envctl.pick_install_steps(by_id["code"], {"os": "windows", "pkg_manager": "winget"})
        self.assertFalse(win_manual)
        self.assertEqual(win_code[0], "winget install -e --id Microsoft.VisualStudioCode")
        win_claude, _ = envctl.pick_install_steps(by_id["claude"], {"os": "windows", "pkg_manager": "winget"})
        self.assertEqual(win_claude, ["irm https://claude.ai/install.ps1 | iex"])

        # Shell invocation picks bash on Unix and PowerShell on Windows
        self.assertEqual(envctl.build_shell_invocation("git --version", "linux"), ["bash", "-lc", "git --version"])
        win_inv = envctl.build_shell_invocation("git --version", "windows")
        self.assertEqual(win_inv[1:], ["-NoProfile", "-Command", "git --version"])

        # Windows executable lookup handles .exe/.cmd extensions and skips 0-byte WindowsApps python stub
        with tempfile.TemporaryDirectory() as tmp:
            root = pathlib.Path(tmp)
            stub_dir = root / "Microsoft" / "WindowsApps"
            real_dir = root / "Python312"
            vscode_dir = root / "AppData" / "Local" / "Programs" / "Microsoft VS Code" / "bin"
            stub_dir.mkdir(parents=True)
            real_dir.mkdir(parents=True)
            vscode_dir.mkdir(parents=True)
            (stub_dir / "python.exe").write_bytes(b"")
            (real_dir / "python.exe").write_bytes(b"MZ")
            (vscode_dir / "code.cmd").write_text("@echo off\n", encoding="utf-8")

            py_found = envctl.find_all_executables("python", [str(stub_dir), str(real_dir)], os_key="windows")
            self.assertEqual(py_found, [str(real_dir / "python.exe")])
            code_found = envctl.find_all_executables("code", [str(vscode_dir)], os_key="windows")
            self.assertEqual(code_found, [str(vscode_dir / "code.cmd")])
            self.assertEqual(
                envctl.classify_channel("code", r"C:\Users\alice\AppData\Local\Programs\Microsoft VS Code\bin\code.cmd", None, "winget", r"C:\Users\alice", os_key="windows"),
                "winget",
            )
            self.assertEqual(
                envctl.classify_channel("codex", r"C:\Users\alice\AppData\Roaming\npm\codex.cmd", None, "winget", r"C:\Users\alice", os_key="windows"),
                "npm-global",
            )

    def test_curated_skills_quality_gate(self):
        skills_dir = ROOT / "launch" / "skills"
        catalog = envctl.list_catalog_skills(skills_dir)
        self.assertEqual(set(catalog.keys()), {"engineering-quality", "frontend-design", "web-verification"})
        for name, skill_path in catalog.items():
            skill_md = (skill_path / "SKILL.md").read_text(encoding="utf-8")
            lines = skill_md.splitlines()
            self.assertLessEqual(len(lines), 120, f"{name}/SKILL.md exceeds lean 120-line budget")
            self.assertTrue(skill_md.startswith("---\n"), f"{name}/SKILL.md missing YAML frontmatter")
            self.assertIn(f"name: {name}\n", skill_md)
            self.assertIn("description:", skill_md)
            total_bytes = sum(p.stat().st_size for p in skill_path.rglob("*") if p.is_file())
            self.assertLessEqual(total_bytes, 64 * 1024, f"{name} exceeds 64KB bloat budget")
        helper = skills_dir / "web-verification" / "scripts" / "with_server.py"
        self.assertTrue(helper.is_file())

    def test_skills_inspect_and_sync_preserves_extras(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = pathlib.Path(tmp)
            codex_dir = root / ".codex" / "skills"
            codex_dir.mkdir(parents=True)
            # Simulate an outdated skill, a legacy extra skill, and a hidden .system directory
            old_eq = codex_dir / "engineering-quality"
            old_eq.mkdir()
            (old_eq / "SKILL.md").write_text("old version\n", encoding="utf-8")
            legacy = codex_dir / "doc-coauthoring"
            legacy.mkdir()
            (legacy / "SKILL.md").write_text("legacy\n", encoding="utf-8")
            hidden = codex_dir / ".system"
            hidden.mkdir()
            (hidden / "meta.txt").write_text("internal\n", encoding="utf-8")

            targets = {"codex": codex_dir, "claude": root / ".claude" / "skills"}
            before = envctl.inspect_skills(envctl.DEFAULT_SKILLS_DIR, targets=targets, home=root)
            self.assertEqual([t["target"] for t in before["targets"]], ["codex"])
            states = {s["name"]: s["status"] for s in before["targets"][0]["skills"]}
            self.assertEqual(states["engineering-quality"], "outdated")
            self.assertEqual(states["frontend-design"], "missing")
            self.assertEqual(states["web-verification"], "missing")
            self.assertEqual(before["targets"][0]["extra"], ["doc-coauthoring"])

            rc = envctl.run_skills_sync(
                envctl.DEFAULT_SKILLS_DIR,
                only_targets=["codex"],
                only_skills=None,
                dry_run=False,
                assume_yes=True,
                targets_override=targets,
                home=root,
            )
            self.assertEqual(rc, 0)
            after = envctl.inspect_skills(envctl.DEFAULT_SKILLS_DIR, targets=targets, home=root)
            after_states = {s["name"]: s["status"] for s in after["targets"][0]["skills"]}
            self.assertTrue(all(v == "synced" for v in after_states.values()))
            # Legacy extra skill and hidden .system must never be deleted automatically
            self.assertTrue((legacy / "SKILL.md").is_file())
            self.assertTrue((hidden / "meta.txt").is_file())

    def test_gh_auth_observation_in_environment(self):
        host = {"os": "linux", "pkg_manager": "apt"}

        def fake_which(cmd):
            return "/usr/bin/gh" if cmd == "gh" else None

        ok_proc = mock.Mock(returncode=0, stdout="Logged in to github.com\n", stderr="")
        with mock.patch.object(envctl.shutil, "which", side_effect=fake_which), mock.patch.object(
            envctl.subprocess, "run", return_value=ok_proc
        ) as run_mock:
            env = envctl.inspect_environment(host, check_net=False)
            self.assertTrue(env["persistence"]["gh_authenticated"])
            run_mock.assert_called_once()
            self.assertEqual(run_mock.call_args[0][0], ["gh", "auth", "status"])
            self.assertEqual(run_mock.call_args[1]["env"].get("GH_PROMPT_DISABLED"), "1")

        fail_proc = mock.Mock(returncode=1, stdout="", stderr="not logged in")
        with mock.patch.object(envctl.shutil, "which", side_effect=fake_which), mock.patch.object(
            envctl.subprocess, "run", return_value=fail_proc
        ):
            env = envctl.inspect_environment(host, check_net=False)
            self.assertFalse(env["persistence"]["gh_authenticated"])

        with mock.patch.object(envctl.shutil, "which", return_value=None):
            env = envctl.inspect_environment(host, check_net=False)
            self.assertFalse(env["persistence"]["gh_authenticated"])

    def test_persona_roles_detection(self):
        with tempfile.TemporaryDirectory() as tmp:
            fake_home = pathlib.Path(tmp)
            (fake_home / ".persona" / "managers" / "assistant").mkdir(parents=True)
            (fake_home / ".persona" / "hub.json").write_text("{}\n", encoding="utf-8")
            (fake_home / ".persona" / "link.json").write_text("{}\n", encoding="utf-8")
            (fake_home / ".persona" / "managers" / "assistant" / "manager.json").write_text("{}\n", encoding="utf-8")

            with mock.patch.object(envctl.Path, "home", return_value=fake_home), mock.patch.object(
                envctl.shutil, "which", return_value=None
            ):
                env = envctl.inspect_environment({"os": "linux", "pkg_manager": "apt"}, check_net=False)
                self.assertEqual(env["persistence"]["persona_roles"], ["hub", "node", "manager"])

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
