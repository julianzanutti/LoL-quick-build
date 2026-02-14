"""OP.GG URL Generation Service for LoL-QuickBuild."""

from pathlib import Path
from typing import Optional
import json


class BuildUrlService:
    """Service to generate OP.GG build URLs based on champion name."""

    OP_GG_BASE_URL = "https://www.op.gg/lol/champion/{champion_name}/statistics"

    def __init__(self):
        self._champion_cache: dict = self._load_champion_cache()

    def _load_champion_cache(self) -> dict:
        cache_path = Path(__file__).parent / "champion_ids.json"

        if cache_path.exists():
            try:
                with open(cache_path, 'r', encoding='utf-8') as f:
                    return json.load(f)
            except (json.JSONDecodeError, IOError):
                return {"data": {}}

        return {"data": {}}

    def get_champion_name(self, champion_id: int) -> Optional[str]:
        data = self._champion_cache.get("data", {})

        for champ_data in data.values():
            if int(champ_data.get("key", -1)) == champion_id:
                return champ_data.get("id")

        return None

    def generate_url(self, champion_id: int, region: str = "na") -> str:
        champion_name = self.get_champion_name(champion_id)

        if not champion_name:
            return "https://www.op.gg/"

        return self.OP_GG_BASE_URL.format(champion_name=champion_name)
