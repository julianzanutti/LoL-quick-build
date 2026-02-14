"""LCU Session Handler for LoL-QuickBuild."""

import requests
from typing import Optional

from lol_quickbuild.utils.lockfile import LCUCredentials


class LCUSession:
    """Session handler for League Client Update API."""

    DDRAGON_CHAMPION_URL = "https://ddragon.leagueoflegends.com/cdn/14.2.1/data/en_US/champion.json"

    def __init__(self, credentials: LCUCredentials):
        self.creds = credentials
        self.session = requests.Session()
        self.session.verify = False
        self.session.auth = ("riot", credentials.password)
        self._champion_names: dict = self._load_ddragon_data()

    def _load_ddragon_data(self) -> dict:
        try:
            response = requests.get(self.DDRAGON_CHAMPION_URL, timeout=5)
            if response.status_code == 200:
                return response.json().get("data", {})
        except requests.RequestException:
            pass
        return {}

    def get_champion_name(self, champion_id: int) -> Optional[str]:
        for name, data in self._champion_names.items():
            if int(data.get("key", -1)) == champion_id:
                return name
        return None

    def get_champ_select(self) -> Optional[dict]:
        url = f"https://127.0.0.1:{self.creds.port}/lol-champ-select/v1/session"

        try:
            response = self.session.get(url, timeout=1)
            if response.status_code == 200:
                return response.json()
            return None
        except requests.RequestException:
            return None

    def get_current_champion(self) -> Optional[int]:
        session = self.get_champ_select()
        if not session:
            return None

        my_team = session.get("myTeam", [])
        for cell in my_team:
            if cell.get("cellId") == 0:
                return cell.get("championId")

        return None
