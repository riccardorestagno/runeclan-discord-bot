"""Remembers which clan each Discord server has chosen, in a csv file."""

import csv
import os
from pathlib import Path


CLAN_SERVER_MAPPING_FILE = Path(__file__).resolve().parent / "clanfile" / "clan_server_mapping.csv"


def get_clan_server_dict():
    """Reads clan server mapping file and returns its contents as a dictionary."""

    try:
        with open(CLAN_SERVER_MAPPING_FILE, encoding="utf-8", newline="") as file:
            return dict(filter(None, csv.reader(file)))
    except FileNotFoundError:
        return {}


def set_clan_server_file(clan_server_dict):
    """Writes the dictionary to the clan-server mapping file, creating the file if it doesn't exist yet."""

    CLAN_SERVER_MAPPING_FILE.parent.mkdir(parents=True, exist_ok=True)

    # The file is replaced in one step, so that a crash while writing can't lose every server's clan.
    temporary_file = CLAN_SERVER_MAPPING_FILE.with_suffix(".tmp")
    with open(temporary_file, "w", encoding="utf-8", newline="") as file:
        csv.writer(file, lineterminator="\n").writerows(clan_server_dict.items())

    os.replace(temporary_file, CLAN_SERVER_MAPPING_FILE)


def get_clan(discord_server_id):
    """Returns the name of the clan associated to this Discord server, or None if there isn't one."""

    return get_clan_server_dict().get(str(discord_server_id))


def set_clan(discord_server_id, clan_name):
    """Associates a clan to this Discord server, replacing the previous one if any."""

    clan_server_dict = get_clan_server_dict()
    clan_server_dict[str(discord_server_id)] = clan_name
    set_clan_server_file(clan_server_dict)


def remove_clan(discord_server_id):
    """Removes this Discord server's clan. Returns False if it didn't have one."""

    clan_server_dict = get_clan_server_dict()
    if clan_server_dict.pop(str(discord_server_id), None) is None:
        return False

    set_clan_server_file(clan_server_dict)
    return True
