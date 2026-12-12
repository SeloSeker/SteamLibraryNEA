"""The login screen: asks for a Steam API key and Steam ID."""

import tkinter as tk
import webbrowser
from tkinter import font, messagebox

import database
from steam_api import SteamAPI, SteamAPIError
from utils import hash_api_key, verify_api_key

STEAM_KEY_PAGE = "https://steamcommunity.com/dev"


class LoginFrame(tk.Frame):
    def __init__(self, container, on_login):
        """on_login(api, steam_id) is called once the user has logged in."""
        super().__init__(container)
        self.on_login = on_login

        tk.Label(self, font=font.Font(size=30), text="Steam Login").place(
            relx=0.5, rely=0.4, anchor="center")

        tk.Label(self, font=font.Font(size=12), text="Enter your Steam API Key:").place(
            relx=0.5, rely=0.5, anchor="center")
        self.api_key_input = tk.Entry(self, width=34, show="*")
        self.api_key_input.place(relx=0.5, rely=0.52, anchor="center")

        tk.Label(self, font=font.Font(size=12), text="Enter your SteamID:").place(
            relx=0.5, rely=0.55, anchor="center")
        self.steam_id_input = tk.Entry(self, width=34)
        self.steam_id_input.place(relx=0.5, rely=0.57, anchor="center")

        tk.Button(self, text="Login", command=self.login, width=10).place(
            relx=0.5, rely=0.625, anchor="center")

        key_link = tk.Label(self, text="Get a Steam API key", fg="blue", cursor="hand2")
        key_link.place(relx=1.0, rely=1.0, anchor="se", x=-10, y=-10)
        key_link.bind("<Button-1>", lambda event: webbrowser.open(STEAM_KEY_PAGE))

    def login(self):
        api_key = self.api_key_input.get().strip()
        steam_id = self.steam_id_input.get().strip()
        if not api_key or not steam_id:
            messagebox.showerror("Error", "Please enter both Steam API Key and SteamID")
            return

        api = SteamAPI(api_key)
        stored = database.get_user_credentials(steam_id)
        known_key = stored is not None and verify_api_key(api_key, *stored)

        if not known_key:
            # New user, or a different key from last time: check it with Steam first
            try:
                api.validate_key(steam_id)
            except SteamAPIError as error:
                messagebox.showerror("Error", f"Invalid API key. {error}")
                return
            salt, hashed_key = hash_api_key(api_key)
            database.save_user_credentials(steam_id, salt, hashed_key)

        self.on_login(api, steam_id)
