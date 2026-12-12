"""Start the Steam Library app: python main.py"""

import tkinter as tk

import database
from ui.library_frame import LibraryFrame
from ui.login_frame import LoginFrame


class SteamLibraryApp(tk.Tk):
    """The main window. It holds two screens stacked on top of each other
    and raises whichever one should be visible."""

    def __init__(self):
        super().__init__()
        self.title("Steam Library")
        self.geometry("1600x900")
        database.create_database()

        self.grid_rowconfigure(0, weight=1)
        self.grid_columnconfigure(0, weight=1)

        self.login_frame = LoginFrame(self, on_login=self.show_library)
        self.library_frame = LibraryFrame(self, on_logout=self.show_login)
        for frame in (self.login_frame, self.library_frame):
            frame.grid(row=0, column=0, sticky="nsew")

        self.show_login()

    def show_login(self):
        self.login_frame.tkraise()

    def show_library(self, api, steam_id):
        self.library_frame.load(api, steam_id)
        self.library_frame.tkraise()


if __name__ == "__main__":
    SteamLibraryApp().mainloop()
