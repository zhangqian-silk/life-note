#!/usr/bin/env python3
"""
envctl - Lightweight local environment observer & official-channel installer/upgrader.

Design goals (high ROI, zero external dependencies):
- Read-only local inspection of installed tools, command entrypoints, real binary paths,
  channel ownership, multi-source conflicts, and baseline versions.
- Clean terminal table, redacted JSON output (for Persona dashboards), and optional
  local-only read-only web dashboard (127.0.0.1, no background daemon).
- Official-channel install & upgrade dispatcher that respects each tool's actual channel
  and fails closed on multi-source conflicts or missing manual approvals.
"""

from __future__ import annotations

import argparse
import hashlib
import html
import http.server
import json
import os
import platform
import plistlib
import re
import shutil
import socket
import subprocess
import sys
import tempfile
import urllib.error
import urllib.request
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


SCRIPT_DIR = Path(__file__).resolve().parent
REPO_ROOT = SCRIPT_DIR.parent.parent
DEFAULT_MANIFEST = SCRIPT_DIR.parent / "config" / "tools.json"
DEFAULT_SKILLS_DIR = SCRIPT_DIR.parent / "skills"
VERSION_RE = re.compile(r"(\d+)\.(\d+)(?:\.(\d+))?")

NET_ENDPOINTS = [
    ("GitHub", "https://github.com"),
    ("Google", "https://www.gstatic.com/generate_204"),
    ("OpenAI", "https://api.openai.com/v1/models"),
    ("Anthropic", "https://api.anthropic.com"),
]

CATEGORY_LABELS = {
    "base": "底座工具",
    "runtime": "运行时",
    "cli": "通用 CLI",
    "google": "Google 生态 CLI",
    "terminal": "桌面终端",
    "editor": "桌面编辑器",
    "apple": "Apple / Xcode",
    "desktop_app": "桌面常用应用",
    "ai": "AI CLI",
    "persona": "Persona 服务",
    "container": "容器",
    "gateway": "模型网关",
    "proxy": "代理",
}

STATUS_BADGE = {
    "ok": ("OK", "\033[32m"),
    "warn": ("WARN", "\033[33m"),
    "conflict": ("CONFLICT", "\033[31m"),
    "outdated": ("BELOW_MIN", "\033[33m"),
    "missing": ("MISSING", "\033[31m"),
    "optional_missing": ("SKIPPED", "\033[90m"),
}
RESET = "\033[0m"


def use_color() -> bool:
    return sys.stdout.isatty() and os.environ.get("NO_COLOR") is None


def colorize(text: str, ansi: str) -> str:
    if not use_color():
        return text
    return f"{ansi}{text}{RESET}"


def detect_host() -> dict[str, Any]:
    sys_name = platform.system()
    os_key = "macos" if sys_name == "Darwin" else ("linux" if sys_name == "Linux" else sys_name.lower())
    distro = ""
    pkg_mgr = "unknown"

    if os_key == "macos":
        pkg_mgr = "brew" if (shutil.which("brew") or Path("/opt/homebrew/bin/brew").exists() or Path("/usr/local/bin/brew").exists()) else "none"
    elif os_key == "windows":
        pkg_mgr = "winget" if shutil.which("winget") else "none"
    elif os_key == "linux":
        os_release = Path("/etc/os-release")
        if os_release.is_file():
            for line in os_release.read_text(encoding="utf-8", errors="replace").splitlines():
                if line.startswith("PRETTY_NAME="):
                    distro = line.split("=", 1)[1].strip().strip('"')
                    break
        if shutil.which("apt-get"):
            pkg_mgr = "apt"
        elif shutil.which("dnf"):
            pkg_mgr = "dnf"
        elif shutil.which("pacman"):
            pkg_mgr = "pacman"

    return {
        "os": os_key,
        "system": sys_name,
        "arch": platform.machine(),
        "distro": distro or (f"macOS {platform.mac_ver()[0]}" if os_key == "macos" else sys_name),
        "pkg_manager": pkg_mgr,
        "shell": os.environ.get("SHELL", ""),
        "checked_at": datetime.now(timezone.utc).astimezone().isoformat(timespec="seconds"),
    }


def parse_semver(raw: str | None) -> tuple[int, int, int] | None:
    if not raw:
        return None
    m = VERSION_RE.search(raw)
    if not m:
        return None
    return (int(m.group(1)), int(m.group(2)), int(m.group(3) or 0))


def version_meets(actual: str | None, minimum: str | None) -> bool:
    if not minimum:
        return True
    a = parse_semver(actual)
    b = parse_semver(minimum)
    if not a or not b:
        return True
    return a >= b


def search_path_entries(extra_dirs: list[str] | None = None) -> list[str]:
    raw_entries = [p for p in os.environ.get("PATH", "").split(os.pathsep) if p]
    if extra_dirs:
        raw_entries.extend(extra_dirs)
    seen: set[str] = set()
    result: list[str] = []
    for item in raw_entries:
        norm = os.path.normpath(os.path.expanduser(item))
        if norm not in seen:
            seen.add(norm)
            result.append(norm)
    return result


def is_windows_store_stub(candidate: str, binary: str) -> bool:
    if binary.lower() not in ("python", "python3"):
        return False
    norm = candidate.replace("/", "\\").lower()
    if "\\microsoft\\windowsapps\\" not in norm:
        return False
    try:
        return os.path.getsize(candidate) == 0
    except OSError:
        return True


def find_all_executables(
    binary: str,
    path_entries: list[str] | None = None,
    os_key: str | None = None,
    pathext: str | None = None,
) -> list[str]:
    entries = path_entries if path_entries is not None else search_path_entries()
    target_os = os_key or ("windows" if platform.system() == "Windows" else platform.system().lower())
    found: list[str] = []
    seen_real: set[str] = set()

    if target_os == "windows":
        raw_exts = pathext if pathext is not None else os.environ.get("PATHEXT", ".COM;.EXE;.BAT;.CMD")
        exts = [e.strip() for e in raw_exts.split(";") if e.strip()]
        has_ext = os.path.splitext(binary)[1].lower() in {e.lower() for e in exts}
        if has_ext:
            names = [binary]
        else:
            seen_names: set[str] = set()
            names = []
            for ext in exts:
                for variant in (ext.lower(), ext):
                    cand = f"{binary}{variant}"
                    if cand not in seen_names:
                        seen_names.add(cand)
                        names.append(cand)
            names.append(binary)
    else:
        names = [binary]

    for directory in entries:
        for name in names:
            candidate = os.path.join(directory, name)
            if not os.path.isfile(candidate):
                continue
            if target_os == "windows":
                if is_windows_store_stub(candidate, binary):
                    continue
            elif not os.access(candidate, os.X_OK):
                continue
            real = os.path.realpath(candidate)
            # Deduplicate identical symlinks pointing to the exact same resolved binary
            # while still preserving distinct installations in different directories.
            if real not in seen_real:
                seen_real.add(real)
                found.append(candidate)
                if target_os == "windows":
                    break
    return found


def classify_channel(
    tool_id: str,
    entrypoint: str | None,
    real_binary: str | None,
    host_pkg_mgr: str,
    home: str | None = None,
    real_home: str | None = None,
    os_key: str | None = None,
) -> str:
    if not entrypoint:
        return "missing"

    home_dir = os.path.normpath(home or str(Path.home()))
    real_home_dir = os.path.normpath(real_home or os.path.realpath(home_dir))
    home_variants = {home_dir, real_home_dir}
    ep = os.path.normpath(entrypoint)
    rb = os.path.normpath(real_binary or entrypoint)
    combined = f"{ep} {rb}"
    combined_posix = combined.replace("\\", "/")
    rb_posix = rb.replace("\\", "/")
    ep_posix = ep.replace("\\", "/")
    is_win = (os_key == "windows") or (len(ep) >= 2 and ep[1] == ":") or ("\\" in entrypoint)

    def has_sub(sub: str, target: str = combined_posix) -> bool:
        return any(f"{h.replace(chr(92), '/')}/{sub}" in target for h in home_variants)

    if has_sub(".local/bootstrap-node"):
        return "bootstrap-node"
    if has_sub(".local/share/mise"):
        return "mise"
    if "/node_modules/" in rb_posix or "/appdata/roaming/npm/" in combined_posix.lower():
        return "npm-global"
    if has_sub(".nvm"):
        return "nvm"
    if is_win:
        low = combined_posix.lower()
        if "/.local/bin/" in low or "/appdata/local/claude/" in low or "/.claude/" in low:
            return "official-native"
        if "/microsoft/winget/" in low or "/program files/" in low or "/program files (x86)/" in low or "/appdata/local/programs/" in low:
            return "winget" if host_pkg_mgr == "winget" else "windows-installer"
        return "custom"
    if "/Caskroom/" in rb_posix:
        return "homebrew-cask"
    if ".app/Contents/" in rb_posix:
        if ep_posix.startswith(("/opt/homebrew/bin/", "/usr/local/bin/")):
            return "homebrew-cask"
        return "app-bundle"
    if "/opt/homebrew/" in combined_posix or "/usr/local/Cellar/" in rb_posix or "/usr/local/opt/" in combined_posix:
        return "homebrew-formula"
    if has_sub(".local/share/uv/tools", rb_posix):
        return "uv-tool"
    if has_sub(".local/google-cloud-sdk"):
        return "official-standalone"
    if has_sub(".persona/bin"):
        return "official-native"
    if has_sub(".local/share/claude/versions", rb_posix):
        return "official-native"
    if has_sub(".codex/packages/standalone", rb_posix):
        return "official-native"
    if has_sub(".fzf/"):
        return "official-git"
    if has_sub(".local/share/pnpm"):
        return "official-standalone"
    if "/usr/local/go/" in combined_posix:
        return "official-tarball"
    if any(ep_posix.startswith(f"{h.replace(chr(92), '/')}/.local/bin/") for h in home_variants):
        if tool_id in ("claude", "codex", "magpie"):
            return "official-native"
        return "official-standalone"
    if ep_posix.startswith(("/usr/bin/", "/bin/", "/usr/sbin/")) or rb_posix.startswith(("/usr/bin/", "/bin/", "/usr/sbin/")):
        if host_pkg_mgr == "apt":
            return "system-pkg-apt"
        if host_pkg_mgr == "dnf":
            return "system-pkg-dnf"
        return "system-pkg"
    return "custom"


def run_version_cmd(cmd: list[str], entrypoint: str) -> str | None:
    exec_cmd = [entrypoint] + cmd[1:]
    try:
        proc = subprocess.run(
            exec_cmd,
            capture_output=True,
            text=True,
            timeout=5,
            check=False,
        )
        output = (proc.stdout or proc.stderr or "").strip()
        if not output:
            return None
        first_line = output.splitlines()[0].strip()
        return first_line[:80]
    except (OSError, subprocess.TimeoutExpired):
        return None


def normalize_commands(raw: str | list[str] | None, repo_root: Path = REPO_ROOT) -> list[str]:
    if not raw:
        return []
    items = [raw] if isinstance(raw, str) else list(raw)
    root_str = str(repo_root)
    return [step.replace("{repo_root}", root_str) for step in items if step and step.strip()]


def pick_install_steps(tool: dict[str, Any], host: dict[str, Any]) -> tuple[list[str], bool]:
    os_key = host["os"]
    pkg_mgr = host["pkg_manager"]
    manual_only = tool.get("manual_only") or []
    if os_key in manual_only or pkg_mgr in manual_only:
        return [], True
    install_map = tool.get("install", {})
    raw: str | list[str] | None
    if os_key == "macos":
        raw = install_map.get("macos")
    elif os_key == "linux":
        raw = install_map.get(pkg_mgr) or install_map.get("linux")
    else:
        raw = install_map.get(os_key)
    return normalize_commands(raw), False


def pick_upgrade_steps(tool: dict[str, Any], channel: str) -> list[str]:
    return normalize_commands(tool.get("upgrade", {}).get(channel))


def format_steps_display(steps: list[str], os_key: str) -> str | None:
    if not steps:
        return None
    sep = "; " if os_key == "windows" else " && "
    return sep.join(steps)


def build_shell_invocation(step: str, os_key: str) -> list[str]:
    if os_key == "windows":
        pwsh = shutil.which("pwsh") or shutil.which("powershell") or "powershell"
        return [pwsh, "-NoProfile", "-Command", step]
    return ["bash", "-lc", step]


def redact_path(path_str: str | None, home: str, real_home: str | None = None) -> str | None:
    if not path_str:
        return path_str
    candidates = [os.path.normpath(home)]
    rh = os.path.normpath(real_home or os.path.realpath(home))
    if rh not in candidates:
        candidates.append(rh)
    # Match longest prefix first so /data00/home/u matches cleanly before shorter prefixes.
    for prefix in sorted(candidates, key=len, reverse=True):
        if path_str == prefix:
            return "~"
        if path_str.startswith(prefix + os.sep):
            return "~" + path_str[len(prefix):]
    return path_str


def inspect_app_bundle(
    app_path: str,
    cask_token: str | None = None,
    caskroom_dirs: tuple[str, ...] = ("/opt/homebrew/Caskroom", "/usr/local/Caskroom"),
) -> tuple[bool, str | None, str]:
    bundle = Path(app_path)
    if not bundle.is_dir():
        return False, None, "missing"

    version_raw: str | None = None
    info_plist = bundle / "Contents" / "Info.plist"
    if info_plist.is_file():
        try:
            with info_plist.open("rb") as f:
                data = plistlib.load(f)
            raw = data.get("CFBundleShortVersionString") or data.get("CFBundleVersion")
            if isinstance(raw, str) and raw.strip():
                version_raw = raw.strip()
        except Exception:
            version_raw = None

    channel = "app-bundle"
    if cask_token:
        for base in caskroom_dirs:
            if (Path(base) / cask_token).exists():
                channel = "homebrew-cask"
                break
    return True, version_raw, channel


def inspect_windows_paths(
    patterns: list[str],
    host_pkg_mgr: str,
    env: dict[str, str] | None = None,
) -> tuple[bool, str | None, str]:
    env_map = env if env is not None else dict(os.environ)

    def expand_win_env(raw: str) -> str:
        def repl(match: re.Match[str]) -> str:
            key = match.group(1)
            for k, v in env_map.items():
                if k.lower() == key.lower():
                    return v
            return match.group(0)

        return re.sub(r"%([^%]+)%", repl, raw)

    for raw in patterns:
        expanded = expand_win_env(raw)
        if "%" in expanded:
            continue
        candidate = Path(expanded.replace("\\", os.sep))
        if candidate.is_file():
            channel = "winget" if host_pkg_mgr == "winget" else "windows-installer"
            return True, str(candidate), channel
    return False, None, "missing"


def inspect_tools(manifest: dict[str, Any], host: dict[str, Any]) -> list[dict[str, Any]]:
    home = str(Path.home())
    real_home = os.path.realpath(home)
    path_entries = search_path_entries()
    results: list[dict[str, Any]] = []

    for tool in manifest.get("tools", []):
        platforms = tool.get("platforms")
        if platforms and host["os"] not in platforms:
            continue

        if not tool.get("binary") and (tool.get("app_path") or tool.get("windows_paths")):
            if host["os"] == "windows" and tool.get("windows_paths"):
                installed, matched_path, channel = inspect_windows_paths(tool["windows_paths"], host["pkg_manager"])
                version_raw = None
                all_paths = [matched_path] if installed and matched_path else []
                entrypoint = matched_path if installed else None
                real_binary = matched_path if installed else None
            elif tool.get("app_path"):
                app_path = tool["app_path"]
                installed, version_raw, channel = inspect_app_bundle(app_path, tool.get("cask_token"))
                all_paths = [app_path] if installed else []
                entrypoint = app_path if installed else None
                real_binary = os.path.realpath(app_path) if installed else None
            else:
                installed, version_raw, channel = False, None, "missing"
                all_paths, entrypoint, real_binary = [], None, None
        else:
            binary_name = (tool.get("binary_by_os") or {}).get(host["os"], tool["binary"])
            extra_dirs = tool.get("extra_dirs") or []
            tool_paths = search_path_entries(extra_dirs) if extra_dirs else path_entries
            all_paths = find_all_executables(binary_name, tool_paths, os_key=host["os"])
            installed = len(all_paths) > 0
            entrypoint = all_paths[0] if installed else None
            real_binary = os.path.realpath(entrypoint) if entrypoint else None
            channel = classify_channel(
                tool["id"],
                entrypoint,
                real_binary,
                host["pkg_manager"],
                home,
                real_home,
                os_key=host["os"],
            )
            version_raw = run_version_cmd(tool["version_cmd"], entrypoint) if installed and entrypoint else None
        semver = parse_semver(version_raw)
        version_short = ".".join(str(x) for x in semver) if semver else (version_raw or "")

        warnings: list[str] = []
        status = "ok"

        if not installed:
            status = "optional_missing" if tool.get("optional") else "missing"
        else:
            if channel == "bootstrap-node":
                status = "conflict"
                warnings.append("命中临时 ~/.local/bootstrap-node，应切回正式渠道并清理")
            if len(all_paths) > 1:
                distinct_channels = {
                    classify_channel(
                        tool["id"],
                        p,
                        os.path.realpath(p),
                        host["pkg_manager"],
                        home,
                        real_home,
                        os_key=host["os"],
                    )
                    for p in all_paths
                }
                if tool.get("single_source_strict") or len(distinct_channels) > 1:
                    status = "conflict"
                    warnings.append(f"检测到 {len(all_paths)} 处不同来源副本，存在 PATH 冲突")
            if status == "ok" and tool.get("min_version") and not version_meets(version_raw, tool["min_version"]):
                status = "outdated"
                warnings.append(f"低于基线版本 {tool['min_version']}")
            if status == "ok" and tool.get("target_major") and semver and semver[0] < tool["target_major"]:
                status = "warn"
                warnings.append(f"建议升级到主版本 {tool['target_major']} LTS")

        install_steps, is_manual_only = pick_install_steps(tool, host)
        upgrade_steps = pick_upgrade_steps(tool, channel) if installed else []
        install_cmd = format_steps_display(install_steps, host["os"])
        upgrade_cmd = format_steps_display(upgrade_steps, host["os"])

        results.append(
            {
                "id": tool["id"],
                "name": tool["name"],
                "category": tool["category"],
                "optional": bool(tool.get("optional")),
                "installed": installed,
                "status": status,
                "channel": channel,
                "version": version_short or ("-" if not installed else "unknown"),
                "version_raw": version_raw,
                "entrypoint": redact_path(entrypoint, home, real_home),
                "real_binary": redact_path(real_binary, home, real_home),
                "all_paths": [redact_path(p, home, real_home) for p in all_paths],
                "install_steps": install_steps,
                "upgrade_steps": upgrade_steps,
                "manual_only": is_manual_only,
                "install_cmd": install_cmd,
                "upgrade_cmd": upgrade_cmd,
                "manual_hint": tool.get("manual_hint"),
                "warnings": warnings,
            }
        )

    return results


def inspect_environment(host: dict[str, Any], check_net: bool = False) -> dict[str, Any]:
    home = Path.home()
    checks: dict[str, Any] = {}

    # 1. Bootstrap residue
    checks["bootstrap_node_clean"] = not (home / ".local" / "bootstrap-node").exists()

    # 2. Zsh ecosystem presence
    omz_dir = home / ".oh-my-zsh"
    custom_dir = omz_dir / "custom"
    checks["zsh_ecosystem"] = {
        "oh_my_zsh": omz_dir.is_dir(),
        "powerlevel10k": (custom_dir / "themes" / "powerlevel10k").is_dir(),
        "p10k_config": (home / ".p10k.zsh").is_file(),
        "plugins": {
            "zsh-autosuggestions": (custom_dir / "plugins" / "zsh-autosuggestions").is_dir(),
            "zsh-syntax-highlighting": (custom_dir / "plugins" / "zsh-syntax-highlighting").is_dir(),
            "zsh-completions": (custom_dir / "plugins" / "zsh-completions").is_dir(),
        },
        "zshenv_exists": (home / ".zshenv").is_file(),
        "zshrc_exists": (home / ".zshrc").is_file(),
    }

    # 3. Non-interactive zsh PATH check
    noninteractive_found: dict[str, bool] = {}
    if shutil.which("zsh"):
        probe_tools = ["node", "python3", "uv", "fzf", "zoxide", "gh", "codex", "claude"]
        script = " ; ".join(f'command -v {t} >/dev/null 2>&1 && echo "{t}=1" || echo "{t}=0"' for t in probe_tools)
        try:
            proc = subprocess.run(["zsh", "-c", script], capture_output=True, text=True, timeout=5, check=False)
            for line in proc.stdout.splitlines():
                if "=" in line:
                    k, v = line.split("=", 1)
                    noninteractive_found[k] = v.strip() == "1"
        except (OSError, subprocess.TimeoutExpired):
            pass
    checks["noninteractive_zsh_path"] = noninteractive_found

    # 4. Persistence checks
    persona_home = home / ".persona"
    persona_roles: list[str] = []
    if (persona_home / "hub.json").is_file():
        persona_roles.append("hub")
    if (persona_home / "link.json").is_file():
        persona_roles.append("node")
    managers_dir = persona_home / "managers"
    if managers_dir.is_dir() and any(
        (child / "manager.json").is_file() for child in managers_dir.iterdir() if child.is_dir()
    ):
        persona_roles.append("manager")

    persistence: dict[str, Any] = {
        "git_identity_set": False,
        "git_lfs_initialized": False,
        "git_core_editor": "",
        "shell_editor": os.environ.get("EDITOR", ""),
        "ssh_ed25519_exists": (home / ".ssh" / "id_ed25519").exists(),
        "gh_authenticated": False,
        "persona_roles": persona_roles,
        "tmux_conf_exists": (home / ".tmux.conf").is_file(),
        "proxy_env_exists": (home / ".config" / "silk-hub" / "proxy.env").is_file(),
    }
    if shutil.which("git"):
        try:
            u_name = subprocess.run(["git", "config", "--global", "--get", "user.name"], capture_output=True, text=True, timeout=3, check=False).stdout.strip()
            u_email = subprocess.run(["git", "config", "--global", "--get", "user.email"], capture_output=True, text=True, timeout=3, check=False).stdout.strip()
            lfs_proc = subprocess.run(["git", "config", "--global", "--get", "filter.lfs.process"], capture_output=True, text=True, timeout=3, check=False).stdout.strip()
            core_editor = subprocess.run(["git", "config", "--global", "--get", "core.editor"], capture_output=True, text=True, timeout=3, check=False).stdout.strip()
            persistence["git_identity_set"] = bool(u_name and u_email)
            persistence["git_lfs_initialized"] = bool(lfs_proc)
            persistence["git_core_editor"] = core_editor
        except (OSError, subprocess.TimeoutExpired):
            pass
    if shutil.which("gh"):
        try:
            gh_env = dict(os.environ)
            gh_env["GH_PROMPT_DISABLED"] = "1"
            gh_proc = subprocess.run(
                ["gh", "auth", "status"],
                capture_output=True,
                text=True,
                timeout=5,
                check=False,
                env=gh_env,
            )
            persistence["gh_authenticated"] = gh_proc.returncode == 0
        except (OSError, subprocess.TimeoutExpired):
            pass

    if host["os"] == "linux":
        linger_state = "unknown"
        if shutil.which("loginctl"):
            try:
                user = os.environ.get("USER") or ""
                if user:
                    proc = subprocess.run(
                        ["loginctl", "show-user", user, "-p", "Linger"],
                        capture_output=True,
                        text=True,
                        timeout=3,
                        check=False,
                    )
                    if "Linger=yes" in proc.stdout:
                        linger_state = "yes"
                    elif "Linger=no" in proc.stdout:
                        linger_state = "no"
            except (OSError, subprocess.TimeoutExpired):
                pass
        persistence["linux_linger"] = linger_state
        persistence["environment_d_proxy"] = (home / ".config" / "environment.d" / "80-silk-hub-proxy.conf").is_file()
    elif host["os"] == "macos":
        persistence["zprofile_exists"] = (home / ".zprofile").is_file()
        persistence["iterm2_profile_ready"] = (
            home / "Library" / "Application Support" / "iTerm2" / "DynamicProfiles" / "silk-hub.json"
        ).is_file()
        fonts_dir = home / "Library" / "Fonts"
        persistence["meslo_nerd_font_installed"] = any(
            (fonts_dir / fname).is_file()
            for fname in ("MesloLGSNerdFontMono-Regular.ttf", "MesloLGS NF Regular.ttf")
        )

    checks["persistence"] = persistence

    # 5. Optional 4-endpoint direct reachability check (explicitly network-layer only)
    if check_net:
        net_results = []
        reachable = 0
        for name, url in NET_ENDPOINTS:
            code = 0
            try:
                req = urllib.request.Request(url, method="HEAD", headers={"User-Agent": "envctl/1.0"})
                with urllib.request.urlopen(req, timeout=5) as resp:
                    code = resp.status
            except urllib.error.HTTPError as e:
                code = e.code
            except Exception:
                code = 0
            ok = code != 0
            if ok:
                reachable += 1
            net_results.append({"name": name, "reachable": ok, "http_code": code})
        checks["network_probe"] = {
            "note": "仅反映网络层可达性，不代表账号授权或真实模型请求成功",
            "reachable_count": reachable,
            "total": len(NET_ENDPOINTS),
            "endpoints": net_results,
        }

    return checks


def build_snapshot(manifest_path: Path, check_net: bool = False) -> dict[str, Any]:
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    host = detect_host()
    tools = inspect_tools(manifest, host)
    env = inspect_environment(host, check_net=check_net)

    summary = {
        "total": len(tools),
        "ok": sum(1 for t in tools if t["status"] == "ok"),
        "warn": sum(1 for t in tools if t["status"] in ("warn", "outdated")),
        "conflict": sum(1 for t in tools if t["status"] == "conflict"),
        "missing_required": sum(1 for t in tools if t["status"] == "missing"),
        "optional_skipped": sum(1 for t in tools if t["status"] == "optional_missing"),
    }

    return {
        "schema_version": 1,
        "host": host,
        "summary": summary,
        "tools": tools,
        "environment": env,
    }


def print_terminal_status(snapshot: dict[str, Any]) -> None:
    host = snapshot["host"]
    summary = snapshot["summary"]
    print(f"主机环境: {host['distro']} ({host['arch']}) | 包管理器: {host['pkg_manager']} | 采集时间: {host['checked_at']}")
    print(
        "状态汇总: "
        f"正常 {summary['ok']} / 告警 {summary['warn']} / 冲突 {summary['conflict']} / "
        f"必装缺失 {summary['missing_required']} / 可选跳过 {summary['optional_skipped']}"
    )
    print()

    header = f"{'工具':<10} {'状态':<10} {'渠道':<20} {'版本':<16} {'命令入口 -> 实际二进制'}"
    print(header)
    print("-" * 96)
    for t in snapshot["tools"]:
        label, ansi = STATUS_BADGE.get(t["status"], (t["status"].upper(), ""))
        badge = colorize(f"{label:<10}", ansi)
        ep = t["entrypoint"] or "-"
        rb = t["real_binary"] or "-"
        path_display = ep if ep == rb else f"{ep} -> {rb}"
        print(f"{t['id']:<10} {badge} {t['channel']:<20} {t['version']:<16} {path_display}")
        for w in t["warnings"]:
            print(colorize(f"           ! {w}", "\033[33m"))
            if len(t["all_paths"]) > 1:
                print(colorize(f"             all_paths: {', '.join(t['all_paths'])}", "\033[90m"))

    env = snapshot["environment"]
    print()
    print("环境与持久化检查:")
    if host["os"] != "windows":
        print(f"- bootstrap-node 残留清理: {'通过' if env['bootstrap_node_clean'] else '发现残留 (~/.local/bootstrap-node)'}")
        zsh_info = env["zsh_ecosystem"]
        plugins_ok = all(zsh_info["plugins"].values())
        print(
            f"- Zsh 生态: OMZ={'有' if zsh_info['oh_my_zsh'] else '无'} / "
            f"P10k={'有' if zsh_info['powerlevel10k'] else '无'} / "
            f"插件={'齐全' if plugins_ok else '缺失'} / "
            f".zshenv={'有' if zsh_info['zshenv_exists'] else '无'}"
        )
    pers = env["persistence"]
    editor_desc = pers.get("git_core_editor") or pers.get("shell_editor") or "未设"
    persona_desc = ",".join(pers.get("persona_roles") or []) or "未配置"
    if host["os"] == "linux":
        print(
            f"- 持久化: Linger={pers.get('linux_linger', 'unknown')} / "
            f"Git身份={'已设' if pers['git_identity_set'] else '未设'} / "
            f"GitLFS钩子={'已启用' if pers.get('git_lfs_initialized') else '未启用'} / "
            f"SSH密钥={'有' if pers['ssh_ed25519_exists'] else '无'} / "
            f"gh授权={'已登录' if pers.get('gh_authenticated') else '未登录'} / "
            f"Persona角色={persona_desc} / "
            f"tmux.conf={'有' if pers['tmux_conf_exists'] else '无'}"
        )
    elif host["os"] == "windows":
        print(
            f"- 持久化: Git身份={'已设' if pers['git_identity_set'] else '未设'} / "
            f"GitLFS钩子={'已启用' if pers.get('git_lfs_initialized') else '未启用'} / "
            f"默认编辑器={editor_desc} / "
            f"SSH密钥={'有' if pers['ssh_ed25519_exists'] else '无'} / "
            f"gh授权={'已登录' if pers.get('gh_authenticated') else '未登录'} / "
            f"Persona角色={persona_desc}"
        )
    else:
        iterm_extra = (
            f" / iTerm2主题={'已导入' if pers.get('iterm2_profile_ready') else '未导入'}"
            f" / Meslo字体={'有' if pers.get('meslo_nerd_font_installed') else '无'}"
        )
        print(
            f"- 持久化: .zprofile={'有' if pers.get('zprofile_exists') else '无'} / "
            f"Git身份={'已设' if pers['git_identity_set'] else '未设'} / "
            f"GitLFS钩子={'已启用' if pers.get('git_lfs_initialized') else '未启用'} / "
            f"默认编辑器={editor_desc}{iterm_extra} / "
            f"SSH密钥={'有' if pers['ssh_ed25519_exists'] else '无'} / "
            f"gh授权={'已登录' if pers.get('gh_authenticated') else '未登录'} / "
            f"Persona角色={persona_desc}"
        )
    if "network_probe" in env:
        np = env["network_probe"]
        items = ", ".join(f"{e['name']}:{'OK' if e['reachable'] else 'FAIL'}" for e in np["endpoints"])
        print(f"- 网络层可达探针 ({np['reachable_count']}/{np['total']}): {items}")


def render_dashboard_html(snapshot: dict[str, Any]) -> str:
    host = snapshot["host"]
    summary = snapshot["summary"]
    rows_html = []
    for t in snapshot["tools"]:
        ep = html.escape(t["entrypoint"] or "-")
        rb = html.escape(t["real_binary"] or "-")
        path_cell = ep if ep == rb else f"<div>{ep}</div><div class='sub'>→ {rb}</div>"
        action_cmd = t["upgrade_cmd"] if t["installed"] else t["install_cmd"]
        action_label = "升级命令" if t["installed"] else "安装命令"
        cmd_html = (
            f"<code class='cmd' title='{action_label}'>{html.escape(action_cmd)}</code>"
            if action_cmd
            else "<span class='sub'>手动/无对应命令</span>"
        )
        warn_html = "".join(f"<div class='warn-line'>⚠ {html.escape(w)}</div>" for w in t["warnings"])
        cat_label = html.escape(CATEGORY_LABELS.get(t["category"], t["category"]))
        rows_html.append(
            f"<tr data-status='{html.escape(t['status'])}'>"
            f"<td><strong>{html.escape(t['name'])}</strong><div class='sub'>{html.escape(t['id'])} · {cat_label}</div></td>"
            f"<td><span class='pill pill-{html.escape(t['status'])}'>{html.escape(t['status'].upper())}</span></td>"
            f"<td><code>{html.escape(t['channel'])}</code></td>"
            f"<td><code>{html.escape(t['version'])}</code></td>"
            f"<td>{path_cell}{warn_html}</td>"
            f"<td>{cmd_html}</td>"
            f"</tr>"
        )

    env = snapshot["environment"]
    zsh = env["zsh_ecosystem"]
    pers = env["persistence"]
    meta_items = [
        ("操作系统", f"{host['distro']} ({host['arch']})"),
        ("包管理器", host["pkg_manager"]),
    ]
    if host["os"] != "windows":
        meta_items.extend(
            [
                ("bootstrap-node 残留", "干净" if env["bootstrap_node_clean"] else "发现残留"),
                ("Zsh / P10k", f"OMZ {'✓' if zsh['oh_my_zsh'] else '✗'} · P10k {'✓' if zsh['powerlevel10k'] else '✗'} · .zshenv {'✓' if zsh['zshenv_exists'] else '✗'}"),
            ]
        )
    meta_items.extend(
        [
            ("Git / LFS / SSH / gh", f"Git {'✓' if pers['git_identity_set'] else '✗'} · LFS钩子 {'✓' if pers.get('git_lfs_initialized') else '✗'} · ed25519 {'✓' if pers['ssh_ed25519_exists'] else '✗'} · gh {'✓' if pers.get('gh_authenticated') else '✗'}"),
            ("Persona 服务角色", ",".join(pers.get("persona_roles") or []) or "未配置"),
            ("默认文本编辑器", pers.get("git_core_editor") or pers.get("shell_editor") or "未设置"),
        ]
    )
    if host["os"] == "linux":
        meta_items.append(("Linux Linger", str(pers.get("linux_linger", "unknown"))))
    elif host["os"] == "macos":
        meta_items.append(
            (
                "iTerm2 / 字体",
                f"Profile {'✓' if pers.get('iterm2_profile_ready') else '✗'} · Meslo {'✓' if pers.get('meslo_nerd_font_installed') else '✗'}",
            )
        )

    meta_html = "".join(
        f"<div class='meta-card'><div class='meta-k'>{html.escape(k)}</div><div class='meta-v'>{html.escape(v)}</div></div>"
        for k, v in meta_items
    )

    return f"""<!doctype html>
<html lang="zh-CN">
<head>
<meta charset="utf-8" />
<meta name="viewport" content="width=device-width,initial-scale=1" />
<title>envctl 本地环境看板</title>
<style>
  :root {{
    color-scheme: light dark;
    --bg: #f8fafc; --card: #ffffff; --text: #0f172a; --muted: #64748b; --border: #e2e8f0;
    --ok: #15803d; --ok-bg: #dcfce7; --warn: #b45309; --warn-bg: #fef3c7;
    --err: #b91c1c; --err-bg: #fee2e2; --skip: #475569; --skip-bg: #f1f5f9;
    --code-bg: #f1f5f9;
  }}
  @media (prefers-color-scheme: dark) {{
    :root {{
      --bg: #0b1120; --card: #111827; --text: #f1f5f9; --muted: #94a3b8; --border: #1f2937;
      --ok: #4ade80; --ok-bg: rgba(34,197,94,.16); --warn: #fbbf24; --warn-bg: rgba(245,158,11,.18);
      --err: #f87171; --err-bg: rgba(239,68,68,.18); --skip: #94a3b8; --skip-bg: rgba(148,163,184,.16);
      --code-bg: #1e293b;
    }}
  }}
  * {{ box-sizing: border-box; }}
  body {{ margin: 0; font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif; background: var(--bg); color: var(--text); padding: 24px; }}
  .wrap {{ max-width: 1200px; margin: 0 auto; }}
  header {{ display: flex; justify-content: space-between; align-items: baseline; flex-wrap: wrap; gap: 12px; margin-bottom: 18px; }}
  h1 {{ margin: 0; font-size: 22px; }}
  .sub {{ font-size: 12px; color: var(--muted); }}
  .stats {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(140px, 1fr)); gap: 12px; margin-bottom: 16px; }}
  .stat, .meta-card {{ background: var(--card); border: 1px solid var(--border); border-radius: 10px; padding: 12px 14px; }}
  .stat .num {{ font-size: 24px; font-weight: 700; margin-top: 4px; }}
  .meta-grid {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(180px, 1fr)); gap: 10px; margin-bottom: 18px; }}
  .meta-k {{ font-size: 12px; color: var(--muted); }}
  .meta-v {{ font-size: 14px; font-weight: 600; margin-top: 4px; }}
  .toolbar {{ display: flex; gap: 8px; flex-wrap: wrap; margin-bottom: 12px; align-items: center; }}
  button {{ border: 1px solid var(--border); background: var(--card); color: var(--text); border-radius: 8px; padding: 6px 12px; cursor: pointer; font-size: 13px; }}
  button.active {{ border-color: #3b82f6; color: #3b82f6; font-weight: 600; }}
  .table-wrap {{ overflow-x: auto; background: var(--card); border: 1px solid var(--border); border-radius: 10px; }}
  table {{ width: 100%; border-collapse: collapse; font-size: 13px; }}
  th, td {{ text-align: left; padding: 10px 12px; border-bottom: 1px solid var(--border); vertical-align: top; }}
  th {{ font-size: 12px; color: var(--muted); font-weight: 600; }}
  code {{ background: var(--code-bg); padding: 2px 6px; border-radius: 4px; font-size: 12px; word-break: break-all; }}
  .cmd {{ display: inline-block; max-width: 340px; cursor: pointer; }}
  .pill {{ display: inline-block; padding: 2px 8px; border-radius: 999px; font-size: 11px; font-weight: 700; }}
  .pill-ok {{ background: var(--ok-bg); color: var(--ok); }}
  .pill-warn, .pill-outdated {{ background: var(--warn-bg); color: var(--warn); }}
  .pill-conflict, .pill-missing {{ background: var(--err-bg); color: var(--err); }}
  .pill-optional_missing {{ background: var(--skip-bg); color: var(--skip); }}
  .warn-line {{ color: var(--warn); font-size: 12px; margin-top: 4px; }}
</style>
</head>
<body>
<div class="wrap">
  <header>
    <div>
      <h1>envctl 本地环境观测看板</h1>
      <div class="sub">仅监听 127.0.0.1 只读观测 · 不包含任何凭据或私钥 · 采集于 {html.escape(host['checked_at'])}</div>
    </div>
    <div><button onclick="location.reload()">刷新探测</button></div>
  </header>
  <div class="stats">
    <div class="stat"><div class="sub">正常</div><div class="num" style="color:var(--ok)">{summary['ok']}</div></div>
    <div class="stat"><div class="sub">告警/低于基线</div><div class="num" style="color:var(--warn)">{summary['warn']}</div></div>
    <div class="stat"><div class="sub">路径冲突</div><div class="num" style="color:var(--err)">{summary['conflict']}</div></div>
    <div class="stat"><div class="sub">必装缺失</div><div class="num" style="color:var(--err)">{summary['missing_required']}</div></div>
    <div class="stat"><div class="sub">可选未装</div><div class="num" style="color:var(--skip)">{summary['optional_skipped']}</div></div>
  </div>
  <div class="meta-grid">{meta_html}</div>
  <div class="toolbar">
    <button class="active" onclick="filterRows('all', this)">全部 ({summary['total']})</button>
    <button onclick="filterRows('issue', this)">仅看异常/缺失</button>
    <button onclick="filterRows('ok', this)">仅看正常</button>
    <span class="sub">点击右侧命令可复制到剪贴板</span>
  </div>
  <div class="table-wrap">
    <table>
      <thead>
        <tr>
          <th>工具</th><th>状态</th><th>安装渠道</th><th>版本</th><th>入口与实际二进制</th><th>官方安装 / 升级命令</th>
        </tr>
      </thead>
      <tbody>{''.join(rows_html)}</tbody>
    </table>
  </div>
</div>
<script>
function filterRows(mode, btn) {{
  document.querySelectorAll('.toolbar button').forEach(b => b.classList.remove('active'));
  btn.classList.add('active');
  document.querySelectorAll('tbody tr').forEach(tr => {{
    const st = tr.dataset.status;
    if (mode === 'all') tr.style.display = '';
    else if (mode === 'ok') tr.style.display = (st === 'ok') ? '' : 'none';
    else tr.style.display = (st === 'ok' || st === 'optional_missing') ? 'none' : '';
  }});
}}
document.querySelectorAll('code.cmd').forEach(el => {{
  el.addEventListener('click', () => {{
    if (navigator.clipboard) navigator.clipboard.writeText(el.textContent);
    const old = el.style.outline;
    el.style.outline = '2px solid #3b82f6';
    setTimeout(() => el.style.outline = old, 600);
  }});
}});
</script>
</body>
</html>"""


def run_dashboard_server(manifest_path: Path, port: int, check_net: bool) -> int:
    class Handler(http.server.BaseHTTPRequestHandler):
        def do_GET(self) -> None:  # noqa: N802
            snap = build_snapshot(manifest_path, check_net=check_net)
            if self.path == "/api/status":
                body = json.dumps(snap, ensure_ascii=False, indent=2).encode("utf-8")
                self.send_response(200)
                self.send_header("Content-Type", "application/json; charset=utf-8")
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)
                return
            if self.path in ("/", "/index.html"):
                body = render_dashboard_html(snap).encode("utf-8")
                self.send_response(200)
                self.send_header("Content-Type", "text/html; charset=utf-8")
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)
                return
            self.send_response(404)
            self.end_headers()

        def log_message(self, format: str, *args: Any) -> None:  # noqa: A002
            return

    server = http.server.ThreadingHTTPServer(("127.0.0.1", port), Handler)
    actual_port = server.server_address[1]
    print(f"本地只读看板已启动: http://127.0.0.1:{actual_port}/ （JSON 接口: /api/status，按 Ctrl+C 退出）")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\n看板已停止。")
    finally:
        server.server_close()
    return 0


def select_tools(tools: list[dict[str, Any]], only: list[str] | None, include_optional: bool) -> list[dict[str, Any]]:
    if only:
        wanted = set()
        for item in only:
            wanted.update(x.strip() for x in item.split(",") if x.strip())
        selected = [t for t in tools if t["id"] in wanted]
        missing_ids = sorted(wanted - {t["id"] for t in selected})
        if missing_ids:
            raise SystemExit(f"清单中未找到以下工具 ID: {', '.join(missing_ids)}")
        return selected
    return [t for t in tools if include_optional or not t["optional"]]


def confirm_action(prompt: str, assume_yes: bool) -> bool:
    if assume_yes:
        return True
    if not sys.stdin.isatty():
        print("当前为非交互终端，未传 --yes 时拒绝自动执行写入操作。", file=sys.stderr)
        return False
    ans = input(f"{prompt} [y/N]: ").strip().lower()
    return ans in ("y", "yes")


def run_install_or_upgrade(
    action: str,
    manifest_path: Path,
    only: list[str] | None,
    include_optional: bool,
    dry_run: bool,
    assume_yes: bool,
    force: bool = False,
) -> int:
    snap = build_snapshot(manifest_path, check_net=False)
    os_key = snap["host"]["os"]
    candidates = select_tools(snap["tools"], only, include_optional)
    plan: list[tuple[dict[str, Any], list[str]]] = []
    skipped: list[tuple[str, str]] = []
    manual: list[tuple[str, str]] = []
    blocked: list[tuple[str, str]] = []

    for t in candidates:
        if action == "install":
            if t["installed"] and not force:
                skipped.append((t["id"], f"已安装 ({t['channel']}, {t['version']})，默认复用"))
                continue
            steps = t.get("install_steps") or ([t["install_cmd"]] if t.get("install_cmd") else [])
            if t.get("manual_only") or not steps:
                manual.append((t["id"], t.get("manual_hint") or "当前平台需按文档手动安装"))
                continue
            plan.append((t, steps))
        else:  # upgrade
            if not t["installed"]:
                skipped.append((t["id"], "未安装，跳过升级"))
                continue
            if t["status"] == "conflict":
                blocked.append((t["id"], "存在多来源冲突或 bootstrap-node 残留，请先清理冲突后再升级"))
                continue
            steps = t.get("upgrade_steps") or ([t["upgrade_cmd"]] if t.get("upgrade_cmd") else [])
            if not steps:
                manual.append((t["id"], t.get("manual_hint") or f"当前渠道 {t['channel']} 暂无预设自动升级命令，请手动维护"))
                continue
            plan.append((t, steps))

    verb = "安装" if action == "install" else "升级"
    print(f"=== 官方渠道{verb}计划 ({snap['host']['distro']}) ===")
    for tid, reason in skipped:
        print(f"  [跳过] {tid:<10} {reason}")
    for tid, reason in manual:
        print(colorize(f"  [手动] {tid:<10} {reason}", "\033[33m"))
    for tid, reason in blocked:
        print(colorize(f"  [阻断] {tid:<10} {reason}", "\033[31m"))
    for t, steps in plan:
        if len(steps) == 1:
            print(colorize(f"  [执行] {t['id']:<10} -> {steps[0]}", "\033[36m"))
        else:
            print(colorize(f"  [执行] {t['id']:<10} ({len(steps)} 步):", "\033[36m"))
            for idx, step in enumerate(steps, 1):
                print(colorize(f"           {idx}. {step}", "\033[36m"))

    if not plan:
        print(f"\n没有需要自动{verb}的项目。")
        return 1 if blocked else 0

    if dry_run:
        print("\n当前为 --dry-run 预览模式，未执行任何变更。")
        return 0

    if not confirm_action(f"\n确认按以上官方渠道执行 {len(plan)} 项{verb}吗？", assume_yes):
        print("已取消。")
        return 1

    failed = 0
    for t, steps in plan:
        print(f"\n>>> 正在{verb} {t['name']} ({t['id']})...")
        tool_failed = False
        for idx, step in enumerate(steps, 1):
            if len(steps) > 1:
                print(f"    [{idx}/{len(steps)}] {step}")
            if "sudo " in step:
                print("    提示：此步骤需要 sudo 权限，请按终端提示输入密码。")
            proc = subprocess.run(build_shell_invocation(step, os_key), check=False)
            if proc.returncode != 0:
                tool_failed = True
                failed += 1
                print(colorize(f"<<< {t['id']} 第 {idx} 步{verb}失败 (exit {proc.returncode})，已中止该工具后续步骤", "\033[31m"))
                break
        if not tool_failed:
            print(colorize(f"<<< {t['id']} {verb}完成", "\033[32m"))
            if t.get("manual_hint") and action == "install":
                print(colorize(f"    提示：{t['manual_hint']}", "\033[33m"))

    print("\n执行完毕，建议运行 `envctl.py status` 复核版本与单来源状态。")
    return 1 if (failed or blocked) else 0


def default_skill_targets(home: Path | None = None) -> dict[str, Path]:
    base = home or Path.home()
    return {
        "claude": base / ".claude" / "skills",
        "codex": base / ".codex" / "skills",
        "agents": base / ".agents" / "skills",
        "antigravity": base / ".gemini" / "antigravity" / "skills",
    }


def dir_tree_digest(root: Path) -> dict[str, tuple[str, bool]]:
    if not root.is_dir():
        return {}
    snap: dict[str, tuple[str, bool]] = {}
    for item in sorted(root.rglob("*")):
        if not item.is_file():
            continue
        rel_parts = item.relative_to(root).parts
        if any(p == "__pycache__" or p == ".DS_Store" or p.startswith(".") for p in rel_parts):
            continue
        digest = hashlib.sha256(item.read_bytes()).hexdigest()
        is_exec = bool(item.stat().st_mode & 0o111)
        snap[item.relative_to(root).as_posix()] = (digest, is_exec)
    return snap


def list_catalog_skills(skills_dir: Path = DEFAULT_SKILLS_DIR) -> dict[str, Path]:
    if not skills_dir.is_dir():
        return {}
    return {
        entry.name: entry
        for entry in sorted(skills_dir.iterdir())
        if entry.is_dir() and not entry.name.startswith(".") and (entry / "SKILL.md").is_file()
    }


def inspect_skills(
    skills_dir: Path = DEFAULT_SKILLS_DIR,
    targets: dict[str, Path] | None = None,
    only_targets: list[str] | None = None,
    home: Path | None = None,
) -> dict[str, Any]:
    catalog = list_catalog_skills(skills_dir)
    catalog_digests = {name: dir_tree_digest(path) for name, path in catalog.items()}
    all_targets = targets if targets is not None else default_skill_targets(home)
    home_str = str(home or Path.home())
    real_home = os.path.realpath(home_str)

    if only_targets:
        wanted: list[str] = []
        for item in only_targets:
            wanted.extend(x.strip() for x in item.split(",") if x.strip())
        unknown = [t for t in wanted if t not in all_targets]
        if unknown:
            raise SystemExit(f"未知的 Skill 目标端: {', '.join(unknown)}（可选: {', '.join(all_targets)}）")
        active_targets = {name: all_targets[name] for name in wanted}
    else:
        active_targets = {
            name: path
            for name, path in all_targets.items()
            if path.is_dir() or path.parent.is_dir()
        }

    target_reports: list[dict[str, Any]] = []
    for target_name, target_dir in active_targets.items():
        installed_dirs = {}
        if target_dir.is_dir():
            installed_dirs = {
                entry.name: entry
                for entry in sorted(target_dir.iterdir())
                if entry.is_dir() and not entry.name.startswith(".")
            }
        skills_state: list[dict[str, Any]] = []
        for skill_name in catalog:
            dest = installed_dirs.get(skill_name)
            if not dest:
                state = "missing"
            elif dir_tree_digest(dest) == catalog_digests[skill_name]:
                state = "synced"
            else:
                state = "outdated"
            skills_state.append({"name": skill_name, "status": state})
        extras = sorted(name for name in installed_dirs if name not in catalog)
        target_reports.append(
            {
                "target": target_name,
                "path": redact_path(str(target_dir), home_str, real_home),
                "skills": skills_state,
                "extra": extras,
            }
        )

    return {
        "schema_version": 1,
        "catalog": sorted(catalog.keys()),
        "targets": target_reports,
    }


def print_skills_status(report: dict[str, Any]) -> None:
    print(f"仓库维护的 Skills ({len(report['catalog'])}): {', '.join(report['catalog'])}")
    if not report["targets"]:
        print("未检测到已初始化的 Agent 客户端目录（可通过 --target claude,codex 指定同步目标）。")
        return
    print()
    for t in report["targets"]:
        print(f"[{t['target']}] {t['path']}")
        for s in t["skills"]:
            st = s["status"]
            ansi = "\033[32m" if st == "synced" else ("\033[33m" if st == "outdated" else "\033[31m")
            print(f"  - {s['name']:<22} {colorize(st.upper(), ansi)}")
        if t["extra"]:
            print(colorize(f"  ! 该端保留的额外/旧版 Skill（同步不会自动删除）: {', '.join(t['extra'])}", "\033[90m"))


def replace_skill_dir(src: Path, dest: Path) -> None:
    dest.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix=f".{dest.name}-sync-", dir=dest.parent) as tmp:
        staged = Path(tmp) / "staged"
        backup = Path(tmp) / "backup"
        shutil.copytree(src, staged, ignore=shutil.ignore_patterns("__pycache__", "*.pyc", ".DS_Store"))
        had_old = dest.exists()
        try:
            if had_old:
                dest.rename(backup)
            staged.rename(dest)
        except Exception:
            if had_old and backup.exists() and not dest.exists():
                backup.rename(dest)
            raise


def run_skills_sync(
    skills_dir: Path,
    only_targets: list[str] | None,
    only_skills: list[str] | None,
    dry_run: bool,
    assume_yes: bool,
    targets_override: dict[str, Path] | None = None,
    home: Path | None = None,
) -> int:
    catalog = list_catalog_skills(skills_dir)
    if not catalog:
        print(f"未在 {skills_dir} 找到可同步的 Skill。", file=sys.stderr)
        return 2

    if only_skills:
        wanted_skills: set[str] = set()
        for item in only_skills:
            wanted_skills.update(x.strip() for x in item.split(",") if x.strip())
        unknown = sorted(wanted_skills - set(catalog))
        if unknown:
            raise SystemExit(f"仓库中未找到以下 Skill: {', '.join(unknown)}")
        selected_skills = sorted(wanted_skills)
    else:
        selected_skills = sorted(catalog.keys())

    all_targets = targets_override if targets_override is not None else default_skill_targets(home)
    report = inspect_skills(skills_dir, targets=all_targets, only_targets=only_targets, home=home)
    if not report["targets"]:
        print("未检测到可同步的 Agent 客户端目录，请用 --target claude,codex 指定目标。")
        return 1

    plan: list[tuple[str, Path, str, str]] = []
    skipped: list[tuple[str, str]] = []
    extras_note: list[tuple[str, list[str]]] = []

    for t in report["targets"]:
        target_name = t["target"]
        target_dir = all_targets[target_name]
        if t["extra"]:
            extras_note.append((target_name, t["extra"]))
        state_by_name = {s["name"]: s["status"] for s in t["skills"]}
        for skill_name in selected_skills:
            st = state_by_name.get(skill_name, "missing")
            if st == "synced":
                skipped.append((f"{target_name}:{skill_name}", "已与仓库一致"))
            else:
                plan.append((target_name, target_dir / skill_name, skill_name, st))

    print("=== Agent Skills 同步计划 ===")
    for label, reason in skipped:
        print(f"  [跳过] {label:<30} {reason}")
    for target_name, dest, skill_name, st in plan:
        action_word = "新增" if st == "missing" else "更新"
        print(colorize(f"  [{action_word}] {target_name}:{skill_name:<22} -> {dest}", "\033[36m"))
    for target_name, extras in extras_note:
        print(colorize(f"  [保留] {target_name} 额外/旧版 Skill（不自动删除）: {', '.join(extras)}", "\033[33m"))

    if not plan:
        print("\n所有目标端均已与仓库一致。")
        return 0
    if dry_run:
        print("\n当前为 --dry-run 预览模式，未修改任何目录。")
        return 0
    if not confirm_action(f"\n确认同步以上 {len(plan)} 项 Skill（不会删除任何额外/旧版 Skill）吗？", assume_yes):
        print("已取消。")
        return 1

    for target_name, dest, skill_name, _ in plan:
        replace_skill_dir(catalog[skill_name], dest)
        print(colorize(f"<<< 已同步 {target_name}:{skill_name}", "\033[32m"))
    print("\n同步完成，可运行 `envctl.py skills status` 复核。")
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="envctl",
        description="Lightweight local environment observer & official-channel installer/upgrader.",
    )
    parser.add_argument(
        "--manifest",
        type=Path,
        default=DEFAULT_MANIFEST,
        help="Path to tools.json manifest (default: launch/config/tools.json)",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    p_status = sub.add_parser("status", help="Inspect local tools, channels, paths, versions, and persistence")
    p_status.add_argument("--json", action="store_true", help="Output redacted JSON for Persona dashboards or scripts")
    p_status.add_argument("--net", action="store_true", help="Also run 4-endpoint direct network reachability probe")

    p_dash = sub.add_parser("dashboard", help="Serve a temporary local-only read-only web dashboard on 127.0.0.1")
    p_dash.add_argument("--port", type=int, default=8765, help="Local port on 127.0.0.1 (default: 8765)")
    p_dash.add_argument("--net", action="store_true", help="Include 4-endpoint network probe on each refresh")

    p_plan = sub.add_parser("plan", help="Preview official-channel install plan without modifying the system")
    p_plan.add_argument("--only", action="append", help="Comma-separated tool IDs (e.g. node,codex,claude)")
    p_plan.add_argument("--all", action="store_true", help="Include optional tools (go, docker, magpie, etc.)")

    p_install = sub.add_parser("install", help="Install missing tools via their official platform channels")
    p_install.add_argument("--only", action="append", help="Comma-separated tool IDs")
    p_install.add_argument("--all", action="store_true", help="Include optional tools")
    p_install.add_argument("--dry-run", action="store_true", help="Preview commands only")
    p_install.add_argument("--yes", action="store_true", help="Skip interactive confirmation prompt")
    p_install.add_argument("--force", action="store_true", help="Run install even if tool already exists")

    p_upgrade = sub.add_parser("upgrade", help="Upgrade installed tools via their detected official channels")
    p_upgrade.add_argument("--only", action="append", help="Comma-separated tool IDs")
    p_upgrade.add_argument("--all", action="store_true", default=True, help="Check all installed tools (default)")
    p_upgrade.add_argument("--dry-run", action="store_true", help="Preview commands only")
    p_upgrade.add_argument("--yes", action="store_true", help="Skip interactive confirmation prompt")

    p_skills = sub.add_parser("skills", help="Inspect or sync curated Agent Skills across local clients")
    skills_sub = p_skills.add_subparsers(dest="skills_command", required=True)
    p_sk_status = skills_sub.add_parser("status", help="Compare local Agent Skill directories against launch/skills/")
    p_sk_status.add_argument("--json", action="store_true", help="Output redacted JSON")
    p_sk_status.add_argument("--target", action="append", help="Comma-separated targets (claude,codex,agents,antigravity)")

    p_sk_sync = skills_sub.add_parser("sync", help="Copy curated Skills to local Agent directories (never deletes extras)")
    p_sk_sync.add_argument("--target", action="append", help="Comma-separated targets (claude,codex,agents,antigravity)")
    p_sk_sync.add_argument("--only", action="append", help="Comma-separated Skill names")
    p_sk_sync.add_argument("--dry-run", action="store_true", help="Preview sync plan only")
    p_sk_sync.add_argument("--yes", action="store_true", help="Skip interactive confirmation prompt")

    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    manifest_path = args.manifest.resolve()
    if not manifest_path.is_file():
        print(f"找不到工具清单文件: {manifest_path}", file=sys.stderr)
        return 2

    if args.command == "status":
        snap = build_snapshot(manifest_path, check_net=args.net)
        if args.json:
            print(json.dumps(snap, ensure_ascii=False, indent=2))
        else:
            print_terminal_status(snap)
        return 0

    if args.command == "dashboard":
        return run_dashboard_server(manifest_path, args.port, check_net=args.net)

    if args.command == "plan":
        return run_install_or_upgrade(
            action="install",
            manifest_path=manifest_path,
            only=args.only,
            include_optional=args.all,
            dry_run=True,
            assume_yes=False,
        )

    if args.command == "install":
        return run_install_or_upgrade(
            action="install",
            manifest_path=manifest_path,
            only=args.only,
            include_optional=args.all,
            dry_run=args.dry_run,
            assume_yes=args.yes,
            force=args.force,
        )

    if args.command == "upgrade":
        return run_install_or_upgrade(
            action="upgrade",
            manifest_path=manifest_path,
            only=args.only,
            include_optional=True,
            dry_run=args.dry_run,
            assume_yes=args.yes,
        )

    if args.command == "skills":
        if args.skills_command == "status":
            report = inspect_skills(DEFAULT_SKILLS_DIR, only_targets=args.target)
            if args.json:
                print(json.dumps(report, ensure_ascii=False, indent=2))
            else:
                print_skills_status(report)
            return 0
        if args.skills_command == "sync":
            return run_skills_sync(
                DEFAULT_SKILLS_DIR,
                only_targets=args.target,
                only_skills=args.only,
                dry_run=args.dry_run,
                assume_yes=args.yes,
            )

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
