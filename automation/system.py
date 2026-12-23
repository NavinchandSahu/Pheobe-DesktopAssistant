"""Windows system controls."""

import ctypes
import os
import subprocess
import time

from config import VOLUME_STEP, BRIGHTNESS_STEP

def take_screenshot():
    from PIL import ImageGrab

    timestamp = time.strftime("%Y%m%d_%H%M%S")
    path = os.path.join(
        os.path.expanduser("~/Pictures"),
        f"phoebe_screenshot_{timestamp}.png",
    )
    image = ImageGrab.grab()
    image.save(path)
    return path

def lock_computer():
    ctypes.windll.user32.LockWorkStation()

def shutdown_computer():
    subprocess.Popen(["shutdown", "/s", "/t", "10"])

def restart_computer():
    subprocess.Popen(["shutdown", "/r", "/t", "10"])

def cancel_shutdown():
    subprocess.Popen(["shutdown", "/a"])

# ============================================================
# Volume  (exact steps via Windows Core Audio; key-press fallback)
# ============================================================

def _endpoint_volume():
    """Master volume control of the default speakers (needs: pip install pycaw)."""
    from ctypes import POINTER, cast
    from comtypes import CLSCTX_ALL
    from pycaw.pycaw import AudioUtilities, IAudioEndpointVolume

    speakers = AudioUtilities.GetSpeakers()

    # newer pycaw versions expose the endpoint directly
    if hasattr(speakers, "EndpointVolume"):
        return speakers.EndpointVolume

    interface = speakers.Activate(IAudioEndpointVolume._iid_, CLSCTX_ALL, None)
    return cast(interface, POINTER(IAudioEndpointVolume))


def _change_volume_exact(delta_percent):
    """Move the master volume by delta_percent. Returns the new level (0-100)."""
    import comtypes

    # commands run on worker threads in the GUI, and COM must be set up per thread
    comtypes.CoInitialize()
    try:
        endpoint = _endpoint_volume()
        current = endpoint.GetMasterVolumeLevelScalar()
        new = max(0.0, min(1.0, current + delta_percent / 100.0))
        if delta_percent > 0:
            endpoint.SetMute(0, None)          # raising the volume also unmutes
        endpoint.SetMasterVolumeLevelScalar(new, None)
        return int(round(new * 100))
    finally:
        comtypes.CoUninitialize()


def _press_volume_key(char_code, presses):
    """Fallback: Windows changes volume by 2% per key press."""
    script = (
        "$w = New-Object -ComObject WScript.Shell; "
        f"1..{presses} | ForEach-Object {{ $w.SendKeys([char]{char_code}) }}"
    )
    subprocess.Popen(["powershell", "-NoProfile", "-Command", script])


def volume_up(step=None):
    """Raise volume by `step` percent (default VOLUME_STEP). Returns new % or None."""
    step = step or VOLUME_STEP
    try:
        return _change_volume_exact(+step)
    except Exception:
        _press_volume_key(175, max(1, round(step / 2)))
        return None


def volume_down(step=None):
    """Lower volume by `step` percent (default VOLUME_STEP). Returns new % or None."""
    step = step or VOLUME_STEP
    try:
        return _change_volume_exact(-step)
    except Exception:
        _press_volume_key(174, max(1, round(step / 2)))
        return None


# ============================================================
# Brightness  (screen_brightness_control, else Windows WMI)
# ============================================================

def _powershell(command):
    flags = getattr(subprocess, "CREATE_NO_WINDOW", 0)
    result = subprocess.run(
        ["powershell", "-NoProfile", "-Command", command],
        capture_output=True, text=True, timeout=15, creationflags=flags,
    )
    if result.returncode != 0:
        raise RuntimeError(result.stderr.strip() or "PowerShell failed")
    return result.stdout.strip()


def _get_brightness():
    try:
        import screen_brightness_control as sbc
        value = sbc.get_brightness()
        value = value[0] if isinstance(value, (list, tuple)) else value
        return int(value)
    except Exception:
        out = _powershell(
            "(Get-CimInstance -Namespace root/WMI "
            "-ClassName WmiMonitorBrightness).CurrentBrightness"
        )
        return int(out.splitlines()[0])


def _set_brightness(value):
    value = int(value)
    try:
        import screen_brightness_control as sbc
        sbc.set_brightness(value)
    except Exception:
        _powershell(
            "(Get-CimInstance -Namespace root/WMI "
            "-ClassName WmiMonitorBrightnessMethods)"
            f".WmiSetBrightness(1,{value})"
        )


def change_brightness(delta_percent):
    """Move screen brightness by delta_percent. Returns the new level (0-100).

    Raises RuntimeError if the display does not support software control.
    """
    try:
        current = _get_brightness()
        new = max(0, min(100, current + int(delta_percent)))
        _set_brightness(new)
        return new
    except Exception as exc:
        raise RuntimeError(str(exc))


def brightness_up(step=None):
    return change_brightness(+(step or BRIGHTNESS_STEP))


def brightness_down(step=None):
    return change_brightness(-(step or BRIGHTNESS_STEP))


# ============================================================
# Keyboard shortcuts  (tabs and windows)
# ============================================================
# Uses the Windows keybd_event API through ctypes - no extra library needed.
# Shortcuts go to whichever window has focus (Chrome, Edge, File Explorer ...).

_VK = {
    "ctrl": 0x11, "shift": 0x10, "alt": 0x12, "tab": 0x09,
    "t": 0x54, "n": 0x4E, "w": 0x57,
}
_KEYUP = 0x0002


def _pheobe_has_focus():
    """True when Pheobe's own window is the one in front (GUI buttons / typed commands)."""
    try:
        user32 = ctypes.windll.user32
        hwnd = user32.GetForegroundWindow()
        pid = ctypes.c_ulong()
        user32.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
        return pid.value == os.getpid()
    except Exception:
        return False


def _hotkey(*keys):
    """Press keys together (e.g. 'ctrl', 'tab'), then release them in reverse."""
    user32 = ctypes.windll.user32
    codes = [_VK[k] for k in keys]
    for code in codes:
        user32.keybd_event(code, 0, 0, 0)
        time.sleep(0.03)
    for code in reversed(codes):
        user32.keybd_event(code, 0, _KEYUP, 0)
        time.sleep(0.03)


def _shortcut(*keys, leave_pheobe=True):
    """
    Send a shortcut to the app the user was working in.

    If Pheobe's own window is in front (you clicked a button or typed the
    command), Alt+Tab first hands focus back to the previous window so the
    shortcut does not land inside Pheobe.
    """
    if leave_pheobe and _pheobe_has_focus():
        _hotkey("alt", "tab")
        time.sleep(0.5)
    _hotkey(*keys)


def next_tab():
    _shortcut("ctrl", "tab")


def previous_tab():
    _shortcut("ctrl", "shift", "tab")


def new_tab():
    _shortcut("ctrl", "t")


def new_window():
    _shortcut("ctrl", "n")


def close_tab():
    _shortcut("ctrl", "w")


def switch_window():
    _shortcut("alt", "tab", leave_pheobe=False)
