"""Pop-up windows for a custom (non-Steam) game: achievements, stopwatch, remove."""

import tkinter as tk
from datetime import datetime
from tkinter import font, messagebox

import database
from algorithms import binary_search, merge_sort
from utils import CUSTOM_DATE_FORMAT


class CustomGameWindow(tk.Toplevel):
    def __init__(self, master, steam_id, game_name, log_activity, on_change):
        """log_activity(text) records an activity; on_change() reloads the library."""
        super().__init__(master)
        self.steam_id = steam_id
        self.game_name = game_name
        self.log_activity = log_activity
        self.on_change = on_change

        self.title(f"Custom Game Options - {game_name}")
        tk.Button(self, text="Remove Game", command=self.remove_game).pack(pady=10)
        tk.Button(self, text="Create Achievement", command=self.open_create_achievement).pack(pady=10)
        tk.Button(self, text="View Achievements", command=self.open_view_achievements).pack(pady=10)
        tk.Button(self, text="Start Stopwatch", command=self.open_stopwatch).pack(pady=10)

    # ---------- Remove ----------

    def remove_game(self):
        if not messagebox.askyesno("Remove Game", f"Remove '{self.game_name}' from your library?"):
            return
        database.remove_custom_game(self.steam_id, self.game_name)
        self.log_activity(f"Removed game: {self.game_name}")
        self.on_change()
        messagebox.showinfo("Success", f"Game '{self.game_name}' removed from your library!")
        self.destroy()

    # ---------- Achievements ----------

    def open_create_achievement(self):
        window = tk.Toplevel(self)
        window.title("Create Achievement")

        tk.Label(window, text="Achievement Name:").pack(pady=5)
        name_entry = tk.Entry(window, width=30)
        name_entry.pack(pady=5)

        tk.Label(window, text="Achievement Description:").pack(pady=5)
        description_entry = tk.Entry(window, width=30)
        description_entry.pack(pady=5)

        def create():
            name = name_entry.get().strip()
            description = description_entry.get().strip()
            if not name:
                messagebox.showerror("Error", "Achievement name cannot be empty!")
                return
            database.add_custom_achievement(self.steam_id, self.game_name, name, description)
            self.log_activity(f"Created achievement for {self.game_name}: {name}")
            self.on_change()
            messagebox.showinfo("Success", "Achievement created successfully!")
            window.destroy()

        tk.Button(window, text="Create", command=create).pack(pady=10)

    def open_view_achievements(self):
        rows = database.get_custom_achievements(self.steam_id, self.game_name)
        achievements = merge_sort(rows, key=lambda row: row[0].lower())

        window = tk.Toplevel(self)
        window.title(f"View Achievements - {self.game_name}")
        tk.Label(window, font=font.Font(size=16),
                 text=f"Total Achievements: {len(achievements)}").pack(pady=10)
        tk.Label(window, text="Search Achievements:").pack(pady=5)
        search_entry = tk.Entry(window, width=30)
        search_entry.pack(pady=5)
        list_frame = tk.Frame(window)
        list_frame.pack(pady=10)

        def show(search_term=""):
            for widget in list_frame.winfo_children():
                widget.destroy()
            if search_term:
                shown = binary_search(achievements, search_term, key=lambda row: row[0])
            else:
                shown = achievements
            for name, description in shown:
                tk.Label(list_frame, text=f"{name}: {description}", wraplength=300,
                         justify="left").pack(anchor="w", pady=5, padx=10)

        search_entry.bind("<KeyRelease>", lambda event: show(search_entry.get().strip()))
        show()

    # ---------- Stopwatch ----------

    def open_stopwatch(self):
        StopwatchWindow(self, self.game_name, on_stop=self.save_session,
                        on_start=lambda: self.log_activity(f"Started playing: {self.game_name}"))

    def save_session(self, elapsed_seconds):
        last_played = datetime.now().strftime(CUSTOM_DATE_FORMAT)
        database.add_custom_playtime(self.steam_id, self.game_name, elapsed_seconds // 60, last_played)
        self.log_activity(f"Stopped playing: {self.game_name}")
        self.on_change()


class StopwatchWindow(tk.Toplevel):
    """Times a play session. on_stop(elapsed_seconds) is called when Stop is pressed."""

    def __init__(self, master, game_name, on_start, on_stop):
        super().__init__(master)
        self.title(f"Stopwatch - {game_name}")
        self.on_start = on_start
        self.on_stop = on_stop
        self.start_time = None  # None means the stopwatch isn't running

        self.time_label = tk.Label(self, font=font.Font(size=14), text="Elapsed time: 00:00")
        self.time_label.pack(pady=20)
        tk.Button(self, text="Start", command=self.start).pack(pady=5)
        tk.Button(self, text="Stop", command=self.stop).pack(pady=5)
        tk.Button(self, text="Reset", command=self.reset).pack(pady=5)

    def elapsed_seconds(self):
        return int((datetime.now() - self.start_time).total_seconds())

    def start(self):
        if self.start_time is None:
            self.start_time = datetime.now()
            self.on_start()
            self.tick()

    def stop(self):
        if self.start_time is not None:
            seconds = self.elapsed_seconds()
            self.start_time = None
            self.on_stop(seconds)
            self.destroy()

    def reset(self):
        self.time_label.config(text="Elapsed time: 00:00")
        if self.start_time is not None:
            self.start_time = datetime.now()

    def tick(self):
        """Update the label once a second while running."""
        if self.start_time is not None:
            minutes, seconds = divmod(self.elapsed_seconds(), 60)
            self.time_label.config(text=f"Elapsed time: {minutes:02}:{seconds:02}")
            self.after(1000, self.tick)
