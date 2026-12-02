"""Arch/XFCE adapters: deterministic tests; no GUI, audio or power actions run."""
from __future__ import annotations

import asyncio
import os
from pathlib import Path
from unittest.mock import AsyncMock, patch

import pytest
import yaml

from backend.app import health_checks, linux_desktop
from backend.app.tools import pc_tools
from backend.app.voice.voice_system import VoiceSystem

ROOT = Path(__file__).resolve().parents[1]


@pytest.mark.parametrize("env,expected", [
    ({"XDG_CURRENT_DESKTOP": "XFCE"}, True),
    ({"XDG_CURRENT_DESKTOP": "X-Cinnamon:XFCE"}, True),
    ({"DESKTOP_SESSION": "xfce4"}, True),
    ({"XDG_SESSION_DESKTOP": "xfce"}, True),
    ({"XDG_CURRENT_DESKTOP": "GNOME"}, False),
    ({}, False),
])
def test_desktop_detection(env, expected):
    assert linux_desktop.is_xfce(env) is expected


@pytest.mark.parametrize("env,expected", [
    ({"XDG_SESSION_TYPE": "wayland", "DISPLAY": ":1"}, "wayland"),
    ({"WAYLAND_DISPLAY": "wayland-0", "DISPLAY": ":1"}, "wayland"),
    ({"DISPLAY": ":0"}, "x11"),
    ({}, "unknown"),
])
def test_session_detection(env, expected):
    assert linux_desktop.session_type(env) == expected


@pytest.mark.parametrize("name,preferred", [
    ("files", "thunar"), ("file manager", "thunar"),
    ("terminal", "xfce4-terminal"), ("settings", "xfce4-settings-manager"),
])
def test_xfce_generic_alias_prefers_installed_app(name, preferred):
    with patch.dict(os.environ, {"XDG_CURRENT_DESKTOP": "XFCE"}, clear=True), \
         patch.object(linux_desktop.shutil, "which", side_effect=lambda n: "/bin/" + n):
        assert linux_desktop.app_alias(name, "legacy") == preferred
        assert linux_desktop.app_alias("gnome-terminal", "gnome-terminal") == "gnome-terminal"


def test_missing_xfce_app_preserves_existing_fallback():
    with patch.dict(os.environ, {"XDG_CURRENT_DESKTOP": "XFCE"}, clear=True), \
         patch.object(linux_desktop.shutil, "which", return_value=None):
        assert linux_desktop.app_alias("files", "nautilus") == "nautilus"


def test_non_xfce_alias_unchanged():
    with patch.dict(os.environ, {"XDG_CURRENT_DESKTOP": "GNOME"}, clear=True):
        assert linux_desktop.app_alias("files", "nautilus") == "nautilus"


def test_xfce_apps_tool_uses_adapter_without_executing_shell():
    with patch.dict(os.environ, {"XDG_CURRENT_DESKTOP": "XFCE"}, clear=True), \
         patch.object(pc_tools, "IS_WINDOWS", False), \
         patch.object(pc_tools, "_linux_apps", return_value={}), \
         patch.object(linux_desktop.shutil, "which", side_effect=lambda n: "/usr/bin/" + n), \
         patch.object(pc_tools, "_spawn") as spawn:
        result = pc_tools.AppsTool._open("terminal")
    assert result["success"]
    spawn.assert_called_once_with(["/usr/bin/xfce4-terminal"])


def test_terminal_order_is_desktop_aware():
    with patch.dict(os.environ, {"XDG_CURRENT_DESKTOP": "XFCE"}, clear=True):
        assert linux_desktop.terminal_candidates()[0] == "xfce4-terminal"
    with patch.dict(os.environ, {"XDG_CURRENT_DESKTOP": "GNOME"}, clear=True):
        assert linux_desktop.terminal_candidates()[0] == "x-terminal-emulator"


def test_screenshot_xfce_and_wayland_routing():
    with patch.dict(os.environ, {"XDG_CURRENT_DESKTOP": "XFCE", "XDG_SESSION_TYPE": "x11"}, clear=True):
        assert linux_desktop.screenshot_plans("/tmp/image with spaces.png")[0] == [
            "xfce4-screenshooter", "--fullscreen", "--save", "/tmp/image with spaces.png"]
    with patch.dict(os.environ, {"XDG_CURRENT_DESKTOP": "XFCE", "XDG_SESSION_TYPE": "wayland"}, clear=True):
        assert linux_desktop.screenshot_plans("image.png") == [["grim", "image.png"]]


def test_screenshot_capture_uses_xfce_and_checks_output(tmp_path):
    async def capture(argv, **kwargs):
        Path(argv[-1]).write_bytes(b"mock screenshot")
        return 0, "", ""

    with patch.dict(os.environ, {"XDG_CURRENT_DESKTOP": "XFCE", "XDG_SESSION_TYPE": "x11"}, clear=True), \
         patch.object(pc_tools, "IS_WINDOWS", False), \
         patch("backend.app.security.path_locator.home_folder", return_value=tmp_path), \
         patch.object(pc_tools.shutil, "which", side_effect=lambda n: n if n == "xfce4-screenshooter" else None), \
         patch.object(pc_tools, "_run", side_effect=capture) as runner:
        result = asyncio.run(pc_tools.ScreenshotTool()._capture(False))
    assert result["success"]
    assert runner.call_args.args[0][0] == "xfce4-screenshooter"


def test_thunar_reveal_does_not_require_xdg_open(tmp_path):
    target = tmp_path / "a file.txt"
    target.write_text("example")
    with patch.dict(os.environ, {"XDG_CURRENT_DESKTOP": "XFCE"}, clear=True), \
         patch.object(pc_tools, "IS_WINDOWS", False), \
         patch.object(pc_tools.shutil, "which", side_effect=lambda n: "/bin/thunar" if n == "thunar" else None), \
         patch.object(pc_tools, "_spawn") as spawn:
        assert pc_tools.FileActionsTool._open(target, True)["success"]
    spawn.assert_called_once_with(["thunar", "--select", str(target)])


@pytest.mark.parametrize("action,value", [("volume", "40%"), ("mute", "1"), ("unmute", "0")])
def test_wireplumber_command_plans(action, value):
    with patch.object(pc_tools, "IS_WINDOWS", False):
        plans = pc_tools.PcControlTool._plans(action, 40)
    assert plans[0][0] == "wpctl"
    assert plans[0][-1] == value
    assert plans[0][2] == "@DEFAULT_AUDIO_SINK@"
    assert plans[1][0] == "pactl"


def test_volume_falls_back_if_wpctl_cannot_connect():
    runner = AsyncMock(side_effect=[(1, "", "no PipeWire connection"), (0, "", "")])
    with patch.object(pc_tools, "IS_WINDOWS", False), \
         patch.object(pc_tools.shutil, "which", side_effect=lambda n: "/bin/" + n), \
         patch.object(pc_tools, "_run", runner):
        result = asyncio.run(pc_tools.PcControlTool().execute(action="volume", level=40))
    assert result["success"]
    assert runner.call_args_list[0].args[0][0] == "wpctl"
    assert runner.call_args_list[1].args[0][0] == "pactl"


def test_xfce_lock_plan():
    with patch.dict(os.environ, {"XDG_CURRENT_DESKTOP": "XFCE"}, clear=True), \
         patch.object(pc_tools, "IS_WINDOWS", False):
        assert pc_tools.PcControlTool._plans("lock", None)[0] == ["xflock4"]


@pytest.mark.parametrize("name", ["xfwm4", "xfce4-panel", "xfce4-session", "xfdesktop", "xfsettingsd",
                                  "xfce4-power-manager", "xfce4-screensaver"])
def test_xfce_session_processes_are_protected(name):
    assert pc_tools._is_protected(name)


def test_user_terminal_is_not_protected():
    assert not pc_tools._is_protected("xfce4-terminal")


def test_capabilities_are_read_only_and_do_not_claim_working_access():
    with patch.dict(os.environ, {}, clear=True), \
         patch.object(linux_desktop.shutil, "which", return_value=None):
        info = linux_desktop.capabilities()
    assert info["session_type"] == "unknown"
    assert not info["display_available"]
    assert not any(info["commands"].values())
    assert "Availability only" in info["note"]


def test_doctor_reports_missing_desktop_prerequisites():
    with patch.dict(os.environ, {"XDG_CURRENT_DESKTOP": "XFCE"}, clear=True), \
         patch.object(health_checks.platform, "system", return_value="Linux"), \
         patch.object(linux_desktop.shutil, "which", return_value=None):
        rows = health_checks.check_linux_desktop()
    text = " ".join(str(row) for row in rows)
    assert "XFCE" in text
    assert "D-Bus" in text
    assert "volume-control" in text
    assert "desktop session" in text


def test_doctor_does_not_add_linux_checks_to_windows():
    with patch.object(health_checks.platform, "system", return_value="Windows"):
        assert health_checks.check_linux_desktop() == []


@pytest.mark.parametrize("personality,expected", [
    ("ultron", {"voice_id": "en-GB-RyanNeural", "rate": "-4%", "pitch": "-2Hz"}),
    ("zora", {"voice_id": "en-IN-NeerjaExpressiveNeural", "rate": "-2%", "pitch": "+1Hz"}),
])
def test_both_original_voice_settings_and_provider_arguments_are_preserved(personality, expected):
    config = yaml.safe_load((ROOT / "config.yaml").read_text())
    assert config["voice"][personality] == expected
    calls = []

    class FakeProvider:
        async def generate_speech(self, **kwargs):
            calls.append(kwargs)
            yield b"test audio"

    async def speak():
        voice = VoiceSystem(provider=FakeProvider())
        voice._config = config["voice"]
        return [chunk async for chunk in voice.speak("Good morning, Sir.", personality)]

    assert asyncio.run(speak()) == [b"test audio"]
    assert {key: calls[0][key] for key in expected} == expected


def test_ultron_keeps_english_as_default():
    prompt = (ROOT / "backend/app/personalities/ultron.md").read_text()
    assert "Reply and speak in English by default" in prompt
    assert "Match his language:" not in prompt
