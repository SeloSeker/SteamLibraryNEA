"""Full-screen view of a Steam game's unlocked achievements, with search."""

import tkinter as tk
from tkinter import font

from algorithms import binary_search, merge_sort


class AchievementsFrame(tk.Frame):
    def __init__(self, container, game_name, achievements):
        """achievements: list of {"name", "description", "friends": [friend names]}."""
        super().__init__(container)
        self.achievements = merge_sort(achievements, key=lambda a: a["name"].lower())
        self.place(relx=0, rely=0, relwidth=1, relheight=1)

        tk.Label(self, font=font.Font(size=30), text=f"Achievements for {game_name}").pack(pady=10)
        tk.Label(self, font=font.Font(size=16),
                 text=f"Achievements Unlocked: {len(achievements)}").pack(pady=10)

        tk.Label(self, text="Search Achievements:").pack(pady=5)
        self.search_entry = tk.Entry(self, width=30)
        self.search_entry.pack(pady=5)
        self.search_entry.bind("<KeyRelease>", lambda event: self.show_achievements())

        # A scrollable list: a frame inside a canvas, with a scrollbar on the side
        outer = tk.Frame(self)
        outer.pack(expand=True, fill="both", pady=10, padx=10)
        self.canvas = tk.Canvas(outer)
        scrollbar = tk.Scrollbar(outer, orient="vertical", command=self.canvas.yview)
        self.list_frame = tk.Frame(self.canvas)
        self.list_frame.bind(
            "<Configure>",
            lambda event: self.canvas.configure(scrollregion=self.canvas.bbox("all")))
        self.canvas.create_window((0, 0), window=self.list_frame, anchor="nw")
        self.canvas.configure(yscrollcommand=scrollbar.set)
        self.canvas.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")

        tk.Button(self, text="Close", command=self.destroy).pack(pady=10)

        self.tkraise()
        self.show_achievements()

    def show_achievements(self):
        for widget in self.list_frame.winfo_children():
            widget.destroy()

        search_term = self.search_entry.get().strip()
        if search_term:
            shown = binary_search(self.achievements, search_term, key=lambda a: a["name"])
        else:
            shown = self.achievements

        wrap = max(self.canvas.winfo_width() - 20, 300)
        for achievement in shown:
            text = f"{achievement['name']}: {achievement['description']}"
            if achievement["friends"]:
                text += f" (friends with it: {', '.join(achievement['friends'])})"
            tk.Label(self.list_frame, text=text, wraplength=wrap, justify="left").pack(
                anchor="w", pady=5, padx=10)
