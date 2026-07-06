import platform
import subprocess
import threading
import time

SYSTEM = platform.system()


def get_active_window_title():
    
    try:
        if SYSTEM == "Windows":
            return _get_active_window_windows()
        elif SYSTEM == "Darwin":
            return _get_active_window_mac()
        elif SYSTEM == "Linux":
            return _get_active_window_linux()
    except Exception:
        pass
    return "Unknown"


def _get_active_window_windows():
    import ctypes

    user32 = ctypes.windll.user32
    handle = user32.GetForegroundWindow()
    length = user32.GetWindowTextLengthW(handle)
    buffer = ctypes.create_unicode_buffer(length + 1)
    user32.GetWindowTextW(handle, buffer, length + 1)
    return buffer.value or "Unknown"


def _get_active_window_mac():
    script = 'tell application "System Events" to get name of first application process whose frontmost is true'
    result = subprocess.run(["osascript", "-e", script], capture_output=True, text=True, timeout=2)
    return result.stdout.strip() or "Unknown"


def _get_active_window_linux():
    # Requires xdotool to be installed - this is a known limitation, not a bug.
    result = subprocess.run(["xdotool", "getactivewindow", "getwindowname"],
                             capture_output=True, text=True, timeout=2)
    return result.stdout.strip() or "Unknown"


class AppTracker:
    

    def __init__(self, blocked_apps=None, poll_interval=2):
        self.blocked_apps = set(a.lower() for a in (blocked_apps or []))
        self.poll_interval = poll_interval
        self.usage = {}  # app_name -> seconds
        self.distraction_seconds = 0
        self._running = False
        self._thread = None
        self.on_distraction = None  # optional callback(app_name)

    def start(self):
        self._running = True
        self._thread = threading.Thread(target=self._loop, daemon=True)
        self._thread.start()

    def stop(self):
        self._running = False
        if self._thread:
            self._thread.join(timeout=2)

    def _loop(self):
        while self._running:
            app_name = get_active_window_title()
            self.usage[app_name] = self.usage.get(app_name, 0) + self.poll_interval

            if self._is_distraction(app_name):
                self.distraction_seconds += self.poll_interval
                if self.on_distraction:
                    self.on_distraction(app_name)

            time.sleep(self.poll_interval)

    def _is_distraction(self, app_name):
        app_lower = app_name.lower()
        return any(blocked in app_lower for blocked in self.blocked_apps)

    def get_summary(self):
        """Return usage sorted by time spent, most-used first."""
        return sorted(self.usage.items(), key=lambda item: item[1], reverse=True)
