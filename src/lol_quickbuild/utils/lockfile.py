"""Lockfile Parser for LCU Authentication."""

from pathlib import Path
from dataclasses import dataclass
from typing import Optional


@dataclass
class LCUCredentials:
    port: int
    password: str
    protocol: str = "https"
    name: str = "riot"


def parse_lockfile(app_data: Optional[str] = None) -> LCUCredentials:
    base_path = Path(app_data) if app_data else Path.home()
    riot_path = base_path / "AppData/Local/Riot Games/League of Legends"
    lockfile_path = riot_path / "lockfile"

    if not lockfile_path.exists():
        raise FileNotFoundError("League of Legends lockfile not found")

    with open(lockfile_path, 'r') as f:
        content = f.read().strip()

    parts = content.split(':')

    if len(parts) < 5:
        raise ValueError("Invalid lockfile format")

    name, pid, port, password, protocol = parts[:5]

    return LCUCredentials(
        port=int(port),
        password=password,
        protocol=protocol,
        name=name
    )
