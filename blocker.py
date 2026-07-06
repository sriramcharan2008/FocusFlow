import threading
import time

try:
    import psutil
except ImportError:
    psutil = None

try:
    from plyer import notification
    NOTIFICATIONS_AVAILABLE = True
except ImportError:
    NOTIFICATIONS_AVAILABLE = False

NOTIFICATION_COOLDOWN_SECONDS = 8 

class AppBlocker:
   

    def __init__(self, blocked_apps=None, check_interval=1, notify=True):
        
        self.blocked_apps = [a.lower().strip() for a in (blocked_apps or []) if a.strip()]
        self.check_interval = check_interval
        self.notify = notify and NOTIFICATIONS_AVAILABLE
        self._running = False
        self._thread = None
        self.closed_log = []       # every app name closed, in order
        self.block_count = 0       # total number of confirmed closes this session
        self.on_block = None       # optional callback(app_name) -> called from bg thread
        self._last_notified = {}   # app_name -> timestamp, used to prevent notification spam

    def is_available(self):
       
        return psutil is not None

    def start(self):
        if not self.is_available() or not self.blocked_apps:
            return
        self._running = True
        self._thread = threading.Thread(target=self._loop, daemon=True)
        self._thread.start()

    def stop(self):
        self._running = False
        if self._thread:
            self._thread.join(timeout=2)

    def _loop(self):
        while self._running:
            self._close_blocked_processes()
            time.sleep(self.check_interval)

    def _close_blocked_processes(self):
        if not self.blocked_apps or not self._running:
            return
        for proc in psutil.process_iter(["name"]):
            if not self._running:
                return
            try:
                name = proc.info["name"] or ""
                if any(blocked in name.lower() for blocked in self.blocked_apps):
                    closed = self._terminate_with_fallback(proc)
                    if closed:
                        self.block_count += 1
                        self.closed_log.append(name)
                        self._alert(name)
            except (psutil.NoSuchProcess, psutil.AccessDenied):
                continue

    def _terminate_with_fallback(self, proc):
       
        try:
            proc.terminate()
            proc.wait(timeout=0.3)
            return True
        except psutil.TimeoutExpired:
            try:
                proc.kill()
                proc.wait(timeout=0.3)
                return True
            except (psutil.NoSuchProcess, psutil.AccessDenied, psutil.TimeoutExpired):
                return False
        except psutil.NoSuchProcess:
            return True  # already gone - counts as success
        except psutil.AccessDenied:
            return False

    def _alert(self, app_name):
        now = time.time()
        last = self._last_notified.get(app_name, 0)
        if now - last < NOTIFICATION_COOLDOWN_SECONDS:
            # Still tell the UI counter about it, just skip the repeat popup.
            if self.on_block:
                self.on_block(app_name)
            return
        self._last_notified[app_name] = now

        if self.notify:
            try:
                notification.notify(
                    title="FocusFlow blocked a distraction",
                    message=f"Closed '{app_name}' to protect your focus session.",
                    timeout=3,
                )
            except Exception:
                pass  # notifications are a nice-to-have, never worth crashing over
        if self.on_block:
            self.on_block(app_name)

