# everything that talks to the steam web api
# each endpoint is just a url, send a GET with the key + params and get json back

import requests

from config import REQUEST_TIMEOUT, STEAM_API_URL

MAX_IDS_PER_REQUEST = 100  # steam only lets you do 100 ids at once


class SteamAPIError(Exception):
    pass


class SteamAPI:
    def __init__(self, api_key):
        self.api_key = api_key

    def _get(self, endpoint, **params):
        params["key"] = self.api_key
        try:
            response = requests.get(
                f"{STEAM_API_URL}/{endpoint}", params=params, timeout=REQUEST_TIMEOUT
            )
        except requests.RequestException as error:
            raise SteamAPIError(f"Could not reach Steam: {error}") from error

        # 401/403 = bad key
        if response.status_code in (401, 403):
            raise SteamAPIError("Steam rejected the request (check the API key).")
        if not response.ok:
            raise SteamAPIError(f"Steam returned HTTP {response.status_code}.")
        try:
            return response.json()
        except ValueError as error:
            raise SteamAPIError("Steam sent back data that isn't valid JSON.") from error

    # --- account ---

    def validate_key(self, steam_id):
        # just try a request, _get raises if the key is wrong
        self._get("IPlayerService/GetOwnedGames/v1/", steamid=steam_id)

    # --- players ---

    def get_player_summaries(self, steam_ids):
        players = []
        # split into batches of 100
        for start in range(0, len(steam_ids), MAX_IDS_PER_REQUEST):
            batch = steam_ids[start:start + MAX_IDS_PER_REQUEST]
            try:
                data = self._get("ISteamUser/GetPlayerSummaries/v2/", steamids=",".join(batch))
            except SteamAPIError:
                continue
            players.extend(data.get("response", {}).get("players", []))
        return players

    def get_username(self, steam_id):
        summaries = self.get_player_summaries([steam_id])
        return summaries[0].get("personaname", "User") if summaries else "User"

    def get_currently_playing_game(self, steam_id):
        # None if theyre not in a game
        summaries = self.get_player_summaries([steam_id])
        return summaries[0].get("gameextrainfo") if summaries else None

    def get_friends(self, steam_id):
        try:
            data = self._get(
                "ISteamUser/GetFriendList/v1/", steamid=steam_id, relationship="friend"
            )
        except SteamAPIError:
            return []  # friends list is probably private
        return [friend["steamid"] for friend in data.get("friendslist", {}).get("friends", [])]

    # --- games ---

    def get_owned_games(self, steam_id):
        try:
            data = self._get(
                "IPlayerService/GetOwnedGames/v1/",
                steamid=steam_id,
                include_appinfo="true",
                include_played_free_games="true",
            )
        except SteamAPIError:
            return []
        return data.get("response", {}).get("games", [])

    # --- achievements ---

    def get_player_achievements(self, steam_id, app_id):
        try:
            data = self._get(
                "ISteamUserStats/GetPlayerAchievements/v1/", steamid=steam_id, appid=app_id
            )
        except SteamAPIError:
            return []  # game has no achievements or profile is private
        return data.get("playerstats", {}).get("achievements", [])

    def get_unlocked_achievements(self, steam_id, app_id):
        # set of achievement ids (apiname) the player has unlocked
        return {
            achievement["apiname"]
            for achievement in self.get_player_achievements(steam_id, app_id)
            if achievement.get("achieved") == 1
        }

    def get_game_schema(self, app_id):
        # {achievement id: info}, info has the proper display name + description
        try:
            data = self._get("ISteamUserStats/GetSchemaForGame/v2/", appid=app_id)
        except SteamAPIError:
            return {}
        achievements = data.get("game", {}).get("availableGameStats", {}).get("achievements", [])
        return {achievement["name"]: achievement for achievement in achievements}

    def count_unlocked_achievements(self, steam_id, games):
        # one request per game so this is kinda slow with big libarys
        return sum(
            len(self.get_unlocked_achievements(steam_id, game["appid"]))
            for game in games
            if "appid" in game
        )

    def get_friends_with_achievements(self, friend_ids, app_id, achievement_ids):
        # {achievement id: [friends who also have it]}
        friends_with = {achievement_id: [] for achievement_id in achievement_ids}
        for friend_id in friend_ids:
            for achievement_id in self.get_unlocked_achievements(friend_id, app_id):
                if achievement_id in friends_with:
                    friends_with[achievement_id].append(friend_id)
        return friends_with
