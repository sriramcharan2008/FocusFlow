import tkinter as tk
from tkinter import ttk, messagebox
import math
import os

import database
import algorithms
from tracker import AppTracker
from blocker import AppBlocker
from utils import today_str, format_minutes, format_seconds


BG_COLOR = "#f4f6fb"
CARD_COLOR = "#ffffff"
ACCENT_COLOR = "#3a6ea5"
ACCENT_SOFT = "#e7f0fa"
GOOD_COLOR = "#3aa66a"
WARN_COLOR = "#d98c2b"
TEXT_MUTED = "#6b7280"

FONT_NORMAL = ("Segoe UI", 11)
FONT_HEADER = ("Segoe UI", 16, "bold")
FONT_SMALL = ("Segoe UI", 9)


class FocusFlowApp:
    def __init__(self, root):
        self.root = root
        self.root.title("FocusFlow")
       

        BASE_DIR = os.path.dirname(os.path.abspath(__file__))
        ICON_PATH = os.path.join(BASE_DIR, "assets", "icon.ico")

        self.root.wm_iconbitmap(ICON_PATH)
        self.root.geometry("660x580")
        self.root.configure(bg=BG_COLOR)

        self._setup_style()

        self.session_id = None
        self.planned_minutes = 0
        self.seconds_elapsed = 0
        self.timer_running = False
        self.goal_reached = False
        self.tracker = None
        self.blocker = None
        self.auto_end_var = tk.BooleanVar(value=database.get_setting("auto_end_on_goal", "0") == "1")

        notebook = ttk.Notebook(self.root, style="FocusFlow.TNotebook")
        notebook.pack(fill="both", expand=True, padx=14, pady=14)

        self.timer_tab = ttk.Frame(notebook, style="Card.TFrame")
        self.stats_tab = ttk.Frame(notebook, style="Card.TFrame")
        self.settings_tab = ttk.Frame(notebook, style="Card.TFrame")

        notebook.add(self.timer_tab, text="  ⏱  Focus Timer  ")
        notebook.add(self.stats_tab, text="  📊  Statistics  ")
        notebook.add(self.settings_tab, text="  ⚙  Settings  ")

        self._build_timer_tab()
        self._build_stats_tab()
        self._build_settings_tab()

        
        self.root.after(250, self._check_for_recovery_plan)

    def _setup_style(self):
        style = ttk.Style()
        style.theme_use("clam")
        style.configure("FocusFlow.TNotebook", background=BG_COLOR, borderwidth=0)
        style.configure("FocusFlow.TNotebook.Tab", font=FONT_NORMAL, padding=(14, 8))
        style.map("FocusFlow.TNotebook.Tab", background=[("selected", ACCENT_SOFT)])
        style.configure("Card.TFrame", background=CARD_COLOR)
        style.configure("Momentum.Horizontal.TProgressbar", troughcolor=ACCENT_SOFT,
                         background=ACCENT_COLOR, thickness=18)

    

    def _build_timer_tab(self):
        frame = self.timer_tab

        tk.Label(frame, text="Focus Timer", font=FONT_HEADER, bg=CARD_COLOR).pack(pady=(18, 10))

        form = tk.Frame(frame, bg=CARD_COLOR)
        form.pack(pady=5)

        tk.Label(form, text="Task:", font=FONT_NORMAL, bg=CARD_COLOR).grid(row=0, column=0, padx=6, pady=4, sticky="e")
        self.task_entry = tk.Entry(form, width=28, font=FONT_NORMAL)
        self.task_entry.grid(row=0, column=1, padx=6, pady=4)

        tk.Label(form, text="Planned minutes:", font=FONT_NORMAL, bg=CARD_COLOR).grid(row=1, column=0, padx=6, pady=4, sticky="e")
        self.minutes_entry = tk.Entry(form, width=10, font=FONT_NORMAL)
        self.minutes_entry.insert(0, "25")
        self.minutes_entry.grid(row=1, column=1, padx=6, pady=4, sticky="w")

        # Circular progress ring drawn on a Canvas - plain tkinter, no extra libs.
        self.ring_size = 200
        self.canvas = tk.Canvas(frame, width=self.ring_size, height=self.ring_size,
                                 bg=CARD_COLOR, highlightthickness=0)
        self.canvas.pack(pady=15)
        self._draw_ring(0)

        button_frame = tk.Frame(frame, bg=CARD_COLOR)
        button_frame.pack(pady=(5, 5))
        self.start_button = tk.Button(button_frame, text="▶  Start Session", command=self.start_session,
                                       bg=ACCENT_COLOR, fg="white", font=FONT_NORMAL, width=15,
                                       relief="flat", padx=6, pady=4, cursor="hand2")
        self.start_button.grid(row=0, column=0, padx=5)
        self.stop_button = tk.Button(button_frame, text="■  End Session", command=self.stop_session,
                                      font=FONT_NORMAL, width=15, state="disabled",
                                      relief="flat", padx=6, pady=4)
        self.stop_button.grid(row=0, column=1, padx=5)
        self.pivot_button = tk.Button(button_frame, text="🔄  Check My Plan", command=self.check_pivot,
                                       font=FONT_NORMAL, width=15, state="disabled",
                                       relief="flat", padx=6, pady=4)
        self.pivot_button.grid(row=0, column=2, padx=5)

        self.block_counter_label = tk.Label(frame, text="", font=FONT_SMALL, bg=CARD_COLOR, fg=WARN_COLOR)
        self.block_counter_label.pack(pady=(6, 0))

        self.status_label = tk.Label(frame, text="", font=FONT_NORMAL, bg=CARD_COLOR,
                                      wraplength=580, justify="center")
        self.status_label.pack(pady=12)

    def _draw_ring(self, progress_fraction):
        """Draw a simple circular progress ring plus the mm:ss time in the middle."""
        self.canvas.delete("all")
        size = self.ring_size
        pad = 10
        progress_fraction = max(0.0, min(1.0, progress_fraction))
        ring_color = GOOD_COLOR if self.goal_reached else ACCENT_COLOR

        self.canvas.create_oval(pad, pad, size - pad, size - pad,
                                 outline=ACCENT_SOFT, width=12)

        if progress_fraction > 0:
            extent = -360 * progress_fraction
            self.canvas.create_arc(pad, pad, size - pad, size - pad,
                                    start=90, extent=extent,
                                    outline=ring_color, width=12, style="arc")

        time_text = format_seconds(self.seconds_elapsed) if self.timer_running or self.seconds_elapsed else "00:00"
        self.canvas.create_text(size / 2, size / 2 - 8, text=time_text,
                                 font=("Segoe UI", 26, "bold"), fill="#222222")

        if self.goal_reached:
            planned_seconds = self.planned_minutes * 60
            overtime = self.seconds_elapsed - planned_seconds
            sub_text = f"🎉 goal reached  (+{format_seconds(overtime)})" if overtime > 0 else "🎉 goal reached"
        elif self.planned_minutes:
            sub_text = f"of {self.planned_minutes} min"
        else:
            sub_text = "not started"
        self.canvas.create_text(size / 2, size / 2 + 22, text=sub_text,
                                 font=FONT_SMALL, fill=GOOD_COLOR if self.goal_reached else TEXT_MUTED)

    def start_session(self):
        task = self.task_entry.get().strip() or "Untitled task"
        try:
            self.planned_minutes = int(self.minutes_entry.get())
        except ValueError:
            messagebox.showerror("Invalid input", "Planned minutes must be a whole number.")
            return

        self.session_id = database.create_session(today_str(), task, self.planned_minutes)
        self.seconds_elapsed = 0
        self.timer_running = True
        self.goal_reached = False

        
        if self.tracker:
            self.tracker.stop()
        if self.blocker:
            self.blocker.stop()

        blocked_apps = database.get_blocked_apps()
        self.tracker = AppTracker(blocked_apps=blocked_apps)
        self.tracker.start()

        self.blocker = AppBlocker(blocked_apps=blocked_apps)
        self.blocker.on_block = self._on_app_blocked
        self.blocker.start()

        self.start_button.config(state="disabled")
        self.stop_button.config(state="normal")
        self.pivot_button.config(state="normal")
        self.status_label.config(text=f"Focusing on: {task}", fg="#222222")
        self.block_counter_label.config(text="Distractions blocked this session: 0")

        self._tick()

    def _on_app_blocked(self, app_name):
        # Called from the background blocker thread - hop back to the main thread safely.
        self.root.after(0, lambda: self.block_counter_label.config(
            text=f"Distractions blocked this session: {self.blocker.block_count} (last: {app_name})"
        ))

    def _tick(self):
        if not self.timer_running:
            return
        self.seconds_elapsed += 1
        planned_seconds = max(self.planned_minutes * 60, 1)

        if not self.goal_reached and self.seconds_elapsed >= planned_seconds:
            self._on_goal_reached()

        self._draw_ring(self.seconds_elapsed / planned_seconds)
        self.root.after(1000, self._tick)

    def _on_goal_reached(self):
        """Fires exactly once, the moment planned time is hit - the timer used to
        just silently keep counting past the goal with no feedback at all."""
        self.goal_reached = True
        self.status_label.config(
            text="🎉 Goal reached! You can stop now, or keep going if you're in the zone.",
            fg=GOOD_COLOR,
        )
        try:
            from plyer import notification
            notification.notify(
                title="FocusFlow",
                message="Your planned focus time is up. Great work!",
                timeout=3,
            )
        except Exception:
            pass  

        if self.auto_end_var.get():
            self.stop_session()

    def stop_session(self):
        if not self.session_id:
            return
        self.timer_running = False

        if self.tracker:
            self.tracker.stop()
            for app_name, seconds in self.tracker.usage.items():
                is_distraction = self.tracker._is_distraction(app_name)
                database.log_app_usage(self.session_id, app_name, seconds, is_distraction)
        if self.blocker:
            self.blocker.stop()

        completed_minutes = round(self.seconds_elapsed / 60)
        distraction_seconds = self.tracker.distraction_seconds if self.tracker else 0
        database.finish_session(self.session_id, completed_minutes, distraction_seconds)

        result = algorithms.calculate_momentum()
        self.status_label.config(
            text=f"Session saved: {format_minutes(completed_minutes)} focused. "
                 f"Momentum is now {result['score']}/100."
        )

        self.session_id = None
        self.planned_minutes = 0
        self.start_button.config(state="normal")
        self.stop_button.config(state="disabled")
        self.pivot_button.config(state="disabled")
        self._draw_ring(0)
        self._refresh_stats()

    def check_pivot(self):
        """Ask the Smart Pivot Engine whether today's plan still makes sense."""
        minutes_elapsed = self.seconds_elapsed / 60
        distraction_seconds = self.tracker.distraction_seconds if self.tracker else 0

        minutes_remaining_in_day = max(self.planned_minutes - minutes_elapsed + 15, 0)

        result = algorithms.evaluate_pivot(
            self.planned_minutes, minutes_elapsed, minutes_remaining_in_day, distraction_seconds
        )
        messagebox.showinfo("Smart Pivot", result["message"])

    

    def _build_stats_tab(self):
        frame = self.stats_tab
        tk.Label(frame, text="Statistics", font=FONT_HEADER, bg=CARD_COLOR).pack(pady=(18, 10))

        self.momentum_number_label = tk.Label(frame, text="", font=("Segoe UI", 28, "bold"),
                                               fg=ACCENT_COLOR, bg=CARD_COLOR)
        self.momentum_number_label.pack(pady=(0, 4))

        self.momentum_bar = ttk.Progressbar(frame, style="Momentum.Horizontal.TProgressbar",
                                             length=420, maximum=100)
        self.momentum_bar.pack(pady=5)

        self.reason_label = tk.Label(frame, text="", font=FONT_NORMAL, bg=CARD_COLOR,
                                      wraplength=580, justify="center", fg=TEXT_MUTED)
        self.reason_label.pack(pady=8)

        tk.Label(frame, text="Top Applications", font=("Segoe UI", 12, "bold"), bg=CARD_COLOR).pack(pady=(18, 5))
        self.apps_list = tk.Listbox(frame, width=64, height=10, font=FONT_NORMAL,
                                     relief="flat", highlightthickness=1, highlightbackground="#dfe3ea")
        self.apps_list.pack(pady=5)

        tk.Button(frame, text="Refresh", command=self._refresh_stats, font=FONT_NORMAL,
                  relief="flat", bg=ACCENT_SOFT, padx=10, pady=4, cursor="hand2").pack(pady=10)
        self._refresh_stats()

    def _refresh_stats(self):
        result = algorithms.calculate_momentum()
        self.momentum_number_label.config(text=f"{result['score']} / 100")
        self.momentum_bar["value"] = result["score"]
        self.reason_label.config(text=result["reason"])

        self.apps_list.delete(0, tk.END)
        for app in database.get_top_apps():
            tag = "  🚫 distraction" if app["is_distraction"] else ""
            minutes = round(app["total_seconds"] / 60, 1)
            self.apps_list.insert(tk.END, f"{app['app_name']}{tag} — {minutes} min")

    def _build_settings_tab(self):
        frame = self.settings_tab
        tk.Label(frame, text="Settings", font=FONT_HEADER, bg=CARD_COLOR).pack(pady=(18, 10))

        tk.Label(frame, text="Blocked / distracting apps (partial name is enough, e.g. 'discord'):",
                  font=FONT_NORMAL, bg=CARD_COLOR, wraplength=580).pack(pady=(10, 5))

        entry_frame = tk.Frame(frame, bg=CARD_COLOR)
        entry_frame.pack(pady=5)
        self.block_entry = tk.Entry(entry_frame, width=26, font=FONT_NORMAL)
        self.block_entry.grid(row=0, column=0, padx=5)
        tk.Button(entry_frame, text="Add", command=self._add_blocked_app, font=FONT_NORMAL,
                  relief="flat", bg=ACCENT_COLOR, fg="white", padx=8).grid(row=0, column=1, padx=5)
        tk.Button(entry_frame, text="Remove Selected", command=self._remove_blocked_app, font=FONT_NORMAL,
                  relief="flat", bg=ACCENT_SOFT, padx=8).grid(row=0, column=2, padx=5)

        self.blocked_list = tk.Listbox(frame, width=50, height=8, font=FONT_NORMAL,
                                        relief="flat", highlightthickness=1, highlightbackground="#dfe3ea")
        self.blocked_list.pack(pady=12)

        tk.Checkbutton(frame, text="Automatically end the session the moment the goal time is reached",
                       variable=self.auto_end_var, command=self._save_auto_end_setting,
                       font=FONT_NORMAL, bg=CARD_COLOR, activebackground=CARD_COLOR).pack(pady=(0, 10))

        note = (
            "HOW BLOCKING WORKS (please read):\n"
            "• FocusFlow checks every 1 second during a focus session and closes any running "
            "app whose process name matches your list. It can't stop an app from opening in the "
            "first place - only detect and close it right after - so it may flash briefly before "
            "closing. That's expected, not a bug. Works well for standalone apps like Discord, "
            "Steam, Spotify, or games.\n"
            "• It CANNOT block a single website or tab inside a shared browser (Chrome, Edge, "
            "Firefox) - the browser is one process for all tabs. Blocking 'chrome' will close "
            "the entire browser, which is blunt but effective if browsing itself is the problem.\n"
            "• This is a fast deterrent, not a guarantee - it doesn't use kernel-level or "
            "admin-level system controls, by design, to keep the project beginner-friendly and safe."
        )
        tk.Label(frame, text=note, font=FONT_SMALL, wraplength=580, fg=TEXT_MUTED,
                 bg=CARD_COLOR, justify="left").pack(pady=10, padx=10)

        self._refresh_blocked_list()

    def _refresh_blocked_list(self):
        self.blocked_list.delete(0, tk.END)
        for app in database.get_blocked_apps():
            self.blocked_list.insert(tk.END, app)

    def _add_blocked_app(self):
        app_name = self.block_entry.get().strip()
        if app_name:
            database.add_blocked_app(app_name)
            self.block_entry.delete(0, tk.END)
            self._refresh_blocked_list()

    def _remove_blocked_app(self):
        selection = self.blocked_list.curselection()
        if selection:
            app_name = self.blocked_list.get(selection[0])
            database.remove_blocked_app(app_name)
            self._refresh_blocked_list()

    def _save_auto_end_setting(self):
        database.set_setting("auto_end_on_goal", "1" if self.auto_end_var.get() else "0")

   

    def _check_for_recovery_plan(self):
        """On startup, gently offer a recovery plan if the user has been away."""
        if not algorithms.needs_recovery_plan():
            return

        sessions = database.get_all_sessions()
        if sessions:
            avg_minutes = sum(s["planned_minutes"] for s in sessions) / len(sessions)
        else:
            avg_minutes = 25

        plan = algorithms.generate_recovery_plan(
            missed_days=algorithms.days_since_last_session(),
            previous_average_minutes=avg_minutes,
        )
        plan_text = "\n".join(f"Day {p['day']}: {p['planned_minutes']} min - {p['note']}" for p in plan)

        messagebox.showinfo(
            "Welcome back",
            "It's been a few days since your last session. No streaks are broken - "
            "here's a gentle plan to ease back in:\n\n" + plan_text,
        )
        algorithms.mark_recovery_shown()
