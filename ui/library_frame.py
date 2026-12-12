"""The main library screen: game list, search, sorting, activity feed and friends."""

import tkinter as tk
from tkinter import font, messagebox, simpledialog

import database
from algorithms import binary_search, merge_sort
from config import (ACTIVITY_REFRESH_MS, CURRENT_GAME_POLL_MS,
                    FRIEND_ACTIVITY_POLL_MS, MAX_ACTIVITIES)
from ui.achievements_frame import AchievementsFrame
from ui.custom_game_window import CustomGameWindow
from utils import format_last_played, format_playtime, last_played_timestamp

SIDE_PANEL_COLOUR = "lightgray"


def by_name(game):
    return game["name"].lower()


def by_playtime(game):
    return game.get("playtime_forever", 0)


def by_last_played(game):
    return last_played_timestamp(game.get("rtime_last_played", 0))


class LibraryFrame(tk.Frame):
    def __init__(self, container, on_logout):
        super().__init__(container)
        self.container = container
        self.on_logout = on_logout

        # Set when a user logs in (see load)
        self.api = None
        self.steam_id = None
        self.username = "User"
        self.friend_ids = []

        self.all_games = []       # Steam games + custom games
        self.sorted_games = []    # all_games sorted by name, used for binary search
        self.display_order = []   # all_games in the order the user picked with Sort
        self.visible_games = []   # what the listbox is showing right now

        self.current_game = None
        self.friend_previous_games = {}
        self.timers = {}          # name -> Tkinter "after" id, so they can be cancelled
        self.sort_buttons_visible = False

        self.build_game_area()
        self.build_activity_panel()
        self.build_friends_panel()

    # ================= Building the screen =================

    def build_game_area(self):
        tk.Label(self, font=font.Font(size=30), text="Library").place(
            relx=0.5, rely=0.1, anchor="center")
        self.playtime_label = tk.Label(self, font=font.Font(size=16), text="Total Playtime: 0h 0m")
        self.playtime_label.place(relx=0.5, rely=0.15, anchor="center")
        self.achievements_label = tk.Label(self, font=font.Font(size=16), text="Total Achievements: 0")
        self.achievements_label.place(relx=0.5, rely=0.2, anchor="center")

        tk.Label(self, text="Search Game:").place(relx=0.5, rely=0.25, anchor="center")
        self.search_input = tk.Entry(self, width=30)
        self.search_input.place(relx=0.5, rely=0.28, anchor="center")
        self.search_input.bind("<KeyRelease>", lambda event: self.filter_games())

        self.game_listbox = tk.Listbox(self, width=80, height=20)
        self.game_listbox.place(relx=0.5, rely=0.5, anchor="center")
        self.game_listbox.bind("<<ListboxSelect>>", self.on_select)

        tk.Button(self, text="Add New Game", command=self.add_game).place(
            relx=0.5, rely=0.73, anchor="center")
        tk.Button(self, text="Sort", command=self.toggle_sort_options).place(
            relx=0.5, rely=0.77, anchor="center")

        sort_options = [
            ("Sort A-Z", by_name, False),
            ("Sort Z-A", by_name, True),
            ("Most Played", by_playtime, True),
            ("Least Played", by_playtime, False),
            ("Recently Played", by_last_played, True),
        ]
        self.sort_buttons = []
        for label, key, reverse in sort_options:
            button = tk.Button(self, text=label,
                               command=lambda k=key, r=reverse: self.sort_games(k, r))
            self.sort_buttons.append(button)

        tk.Button(self, text="Refresh", command=self.refresh_library).place(
            relx=0.5, rely=0.86, anchor="center")
        tk.Button(self, text="Logout", command=self.logout).place(
            relx=0.5, rely=0.9, anchor="center")

    def build_activity_panel(self):
        panel = tk.Frame(self, bg=SIDE_PANEL_COLOUR)
        panel.place(relx=0, rely=0, relwidth=0.2, relheight=1)
        tk.Label(panel, text="Recent Activities", font=font.Font(size=14),
                 bg=SIDE_PANEL_COLOUR).pack(pady=10)
        self.activity_labels = []
        for _ in range(MAX_ACTIVITIES):
            label = tk.Label(panel, text="", bg=SIDE_PANEL_COLOUR, anchor="w",
                             justify="left", wraplength=350)
            label.pack(fill="x", padx=5, pady=2)
            self.activity_labels.append(label)

    def build_friends_panel(self):
        panel = tk.Frame(self, bg=SIDE_PANEL_COLOUR)
        panel.place(relx=0.8, rely=0, relwidth=0.2, relheight=1)
        tk.Label(panel, text="Friends List", font=font.Font(size=14),
                 bg=SIDE_PANEL_COLOUR).pack(pady=10)

        holder = tk.Frame(panel, bg=SIDE_PANEL_COLOUR)
        holder.pack(fill="both", expand=True)
        canvas = tk.Canvas(holder, bg=SIDE_PANEL_COLOUR, highlightthickness=0)
        scrollbar = tk.Scrollbar(holder, orient="vertical", command=canvas.yview)
        self.friends_list = tk.Frame(canvas, bg=SIDE_PANEL_COLOUR)
        self.friends_list.bind(
            "<Configure>", lambda event: canvas.configure(scrollregion=canvas.bbox("all")))
        canvas.create_window((0, 0), window=self.friends_list, anchor="nw")
        canvas.configure(yscrollcommand=scrollbar.set)
        canvas.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")

    # ================= Logging in and out =================

    def load(self, api, steam_id):
        """Fill the screen with a user's data and start the background checks."""
        self.stop_timers()
        self.api = api
        self.steam_id = steam_id
        self.username = api.get_username(steam_id)
        self.friend_ids = api.get_friends(steam_id)
        self.current_game = None
        self.friend_previous_games = {}
        self.search_input.delete(0, tk.END)

        self.refresh_library()

        self.repeat("current_game", CURRENT_GAME_POLL_MS, self.check_current_game)
        self.repeat("friends", FRIEND_ACTIVITY_POLL_MS, self.check_friend_activities)
        self.repeat("activities", ACTIVITY_REFRESH_MS, self.refresh_activities)

    def logout(self):
        self.stop_timers()
        self.game_listbox.delete(0, tk.END)
        self.on_logout()

    # ================= Background checks =================

    def repeat(self, name, delay_ms, task):
        """Run task every delay_ms milliseconds until logout."""
        def run():
            try:
                task()
            except Exception as error:  # keep checking even if one check fails
                print(f"Error in {name} check: {error}")
            self.timers[name] = self.after(delay_ms, run)
        self.timers[name] = self.after(delay_ms, run)

    def stop_timers(self):
        for timer_id in self.timers.values():
            self.after_cancel(timer_id)
        self.timers.clear()

    def check_current_game(self):
        """Log when the user starts or stops playing a Steam game."""
        game = self.api.get_currently_playing_game(self.steam_id)
        if game == self.current_game:
            return
        if self.current_game:
            self.log_activity(f"Stopped playing: {self.current_game}")
        if game:
            self.log_activity(f"Started playing: {game}")
        self.current_game = game

    def check_friend_activities(self):
        """Log when a friend starts or stops playing a game."""
        for friend in self.api.get_player_summaries(self.friend_ids):
            friend_id = friend["steamid"]
            name = friend.get("personaname", "Unknown")
            game = friend.get("gameextrainfo")
            previous_game = self.friend_previous_games.get(friend_id)
            if game == previous_game:
                continue
            if game:
                self.log_activity(f"Friend {name} started playing {game}")
            elif previous_game:
                self.log_activity(f"Friend {name} stopped playing {previous_game}")
            self.friend_previous_games[friend_id] = game

    # ================= Activity feed and friends =================

    def log_activity(self, text):
        database.add_activity(self.steam_id, text)
        self.refresh_activities()

    def refresh_activities(self):
        activities = database.get_recent_activities(self.steam_id)
        for i, label in enumerate(self.activity_labels):
            if i < len(activities):
                activity, timestamp = activities[i]
                label.config(text=f"{self.username}: {activity} - {timestamp}")
            else:
                label.config(text="")

    def update_friends_list(self):
        for widget in self.friends_list.winfo_children():
            widget.destroy()

        online, offline = [], []
        for friend in self.api.get_player_summaries(self.friend_ids):
            name = friend.get("personaname", "Unknown")
            game = friend.get("gameextrainfo")
            if friend.get("personastate", 0) > 0:
                online.append(f"{name}: Playing {game}" if game else f"{name}: Online")
            else:
                offline.append(f"{name}: Offline")

        for text in online + offline:
            tk.Label(self.friends_list, text=text, bg=SIDE_PANEL_COLOUR, anchor="w").pack(
                fill="x", padx=5, pady=2)

    # ================= Games =================

    def refresh_library(self):
        """Reload everything from Steam and the database."""
        self.reload_games()
        self.update_total_achievements()
        self.update_friends_list()
        self.refresh_activities()

    def reload_games(self):
        """Reload the game list. Called after any change to custom games."""
        steam_games = self.api.get_owned_games(self.steam_id)
        custom_games = database.get_custom_games(self.steam_id)
        self.all_games = steam_games + custom_games
        self.sorted_games = merge_sort(self.all_games, key=by_name)
        self.display_order = self.sorted_games
        self.filter_games()
        self.update_total_playtime()

    def update_total_playtime(self):
        total_minutes = sum(by_playtime(game) for game in self.all_games)
        self.playtime_label.config(text=f"Total Playtime: {format_playtime(total_minutes)}")

    def update_total_achievements(self):
        total = (self.api.count_unlocked_achievements(self.steam_id, self.all_games)
                 + database.count_custom_achievements(self.steam_id))
        self.achievements_label.config(text=f"Total Achievements: {total}")

    def filter_games(self):
        search_term = self.search_input.get().strip()
        if search_term:
            games = binary_search(self.sorted_games, search_term, key=lambda game: game["name"])
        else:
            games = self.display_order
        self.show_games(games)

    def show_games(self, games):
        self.visible_games = games
        self.game_listbox.delete(0, tk.END)
        for game in games:
            playtime = format_playtime(game.get("playtime_forever", 0))
            last_played = format_last_played(game.get("rtime_last_played", 0))
            self.game_listbox.insert(
                tk.END, f"{game['name']} - Playtime: {playtime} - Last Played: {last_played}")

    def add_game(self):
        game_name = simpledialog.askstring("New Game", "Enter the name of your new game:")
        if game_name is None:
            return  # user pressed Cancel
        game_name = game_name.strip()
        if not game_name:
            messagebox.showerror("Error", "You must provide a name for the custom game!")
            return
        database.add_custom_game(self.steam_id, game_name)
        self.log_activity(f"Created game: {game_name}")
        self.reload_games()
        messagebox.showinfo("Success", f"Game '{game_name}' added to your library!")

    def on_select(self, event):
        selection = self.game_listbox.curselection()
        if not selection:
            return
        game = self.visible_games[selection[0]]
        if "appid" in game:
            self.show_steam_achievements(game)
        else:
            CustomGameWindow(self, self.steam_id, game["name"],
                             log_activity=self.log_activity, on_change=self.reload_games)

    def show_steam_achievements(self, game):
        app_id = game["appid"]
        unlocked = self.api.get_unlocked_achievements(self.steam_id, app_id)
        schema = self.api.get_game_schema(app_id)
        friends_with = self.api.get_friends_with_achievements(self.friend_ids, app_id, unlocked)

        # Swap friends' Steam IDs for their usernames
        involved_ids = list({fid for ids in friends_with.values() for fid in ids})
        names = {player["steamid"]: player.get("personaname", player["steamid"])
                 for player in self.api.get_player_summaries(involved_ids)}

        achievements = []
        for achievement_id in unlocked:
            details = schema.get(achievement_id, {})
            achievements.append({
                "name": details.get("displayName", achievement_id),
                "description": details.get("description", "No description available"),
                "friends": [names.get(fid, fid) for fid in friends_with.get(achievement_id, [])],
            })
        AchievementsFrame(self.container, game["name"], achievements)

    # ================= Sorting =================

    def toggle_sort_options(self):
        if self.sort_buttons_visible:
            for button in self.sort_buttons:
                button.place_forget()
        else:
            positions = [0.3, 0.4, 0.5, 0.6, 0.7]
            for button, x in zip(self.sort_buttons, positions):
                button.place(relx=x, rely=0.81, anchor="center")
        self.sort_buttons_visible = not self.sort_buttons_visible

    def sort_games(self, key, reverse):
        self.display_order = merge_sort(self.all_games, key=key, reverse=reverse)
        self.search_input.delete(0, tk.END)
        self.show_games(self.display_order)
