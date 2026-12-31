"""Turns RunePixels API responses into lines of text for Discord."""

import html
import re
from datetime import datetime

from discord.utils import escape_markdown, format_dt

ARROW = "\u2192"
EMBED_DESCRIPTION_LIMIT = 4096

CLAN_RANKS = (
    "Recruit", "Corporal", "Sergeant", "Lieutenant", "Captain", "General",
    "Admin", "Organiser", "Coordinator", "Overseer", "Deputy Owner", "Owner",
)

# Values of "activityType" in clan events.
JOINED, LEFT, RANK_CHANGED, PLAYER_RENAMED, CLAN_RENAMED, NOT_FOUND = range(6)

# Values of "kind" in player achievements.
SKILL, PET = 1, 2
ACHIEVEMENT_LABELS = {3: "Drop", 4: "Killed", 5: "Quest completed", 6: "Clue scroll completed"}

# Value of "type" in competitions. Any other type counts minigame scores instead of xp.
XP_COMPETITION = 0


def clean(text):
    """Collapses the stray whitespace found in API text, and stops names from being read as Discord formatting."""
    return escape_markdown(" ".join(str(text).split()))


def strip_html(text):
    return html.unescape(re.sub(r"<[^>]+>", "", text)).strip()


def relative_time(timestamp):
    """Discord displays this as e.g. "2 hours ago" and keeps it up to date."""
    return format_dt(datetime.fromisoformat(timestamp), "R")


def clan_rank(rank):
    return CLAN_RANKS[rank] if isinstance(rank, int) and 0 <= rank < len(CLAN_RANKS) else "Unknown rank"


def fit_lines(lines, limit=EMBED_DESCRIPTION_LIMIT):
    """Joins lines together, leaving out the last ones if Discord would reject the message for being too long."""

    text = "\n".join(lines)
    if len(text) <= limit:
        return text

    note = "\n*Some results were left out because the message is too long.*"
    return text[:limit - len(note) + 1].rsplit("\n", 1)[0] + note


def format_hiscore(position, player):
    return f"**{position}.** {clean(player['name'])} {ARROW} Level {player['level']:,} {ARROW} {player['xp']:,} xp"


def format_xp_gain(position, player):
    return f"**{position}.** {clean(player['name'])} {ARROW} {player['xp']:,} xp"


def format_event(event):
    name = clean(event["name"])
    metadata = event.get("metadata") or {}
    event_type = event["activityType"]

    if event_type == JOINED:
        text = f"**{name}** joined the clan"
    elif event_type == LEFT:
        text = f"**{name}** left the clan"
    elif event_type == RANK_CHANGED:
        text = f"**{name}** changed rank: {clan_rank(metadata.get('from'))} {ARROW} {clan_rank(metadata.get('to'))}"
    elif event_type == PLAYER_RENAMED:
        text = f"**{clean(metadata.get('from', 'Unknown'))}** changed name to **{clean(metadata.get('to', name))}**"
    elif event_type == CLAN_RENAMED:
        text = f"The clan changed name from **{clean(metadata.get('from', 'Unknown'))}**"
    elif event_type == NOT_FOUND:
        text = f"**{name}** could not be found"
    else:
        text = f"**{name}** had an unrecognised event"

    return f"{text} {ARROW} {relative_time(event['createdAt'])}"


def describe_achievement(achievement):
    text, data, kind = clean(achievement["text"]), clean(achievement["data"]), achievement["kind"]

    if kind == SKILL and text.isdigit():
        return f"{int(text):,} xp in {data}"

    if kind == SKILL and text.startswith("Levelled up "):
        return f"Levelled up {data} to {text.removeprefix('Levelled up ')}"

    # Pets look like {"text": "Fishing pet", "data": "I found Bubbles,"}.
    if kind == PET and data:
        return f"{data.rstrip(',')} ({text})"

    if kind in ACHIEVEMENT_LABELS:
        text = f"{ACHIEVEMENT_LABELS[kind]}: {text}"

    return f"{text} ({data})" if data else text


def format_achievement(achievement):
    name = clean(achievement["name"])
    return f"**{name}** {ARROW} {describe_achievement(achievement)} {ARROW} {relative_time(achievement['date'])}"


def format_competition(competition):
    metrics = ", ".join(clean(metric).capitalize() for metric in competition["metrics"])
    return f"**{clean(competition['name'])}** {ARROW} {metrics}"


def format_competition_hiscores(competition, limit):
    """Returns the heading of a competition followed by its leading participants."""

    teams = competition["teams"]
    unit = " xp" if competition["type"] == XP_COMPETITION else ""

    participants = [(player, team["name"]) for team in teams for player in team["participants"] if player["total"] > 0]
    participants.sort(key=lambda participant: participant[0]["total"], reverse=True)

    lines = [format_competition(competition)]
    for position, (player, team_name) in enumerate(participants[:limit], start=1):
        team = f" ({clean(team_name)})" if len(teams) > 1 else ""
        lines.append(f"**{position}.** {clean(player['name'])}{team} {ARROW} {player['total']:,}{unit}")

    if not participants:
        lines.append("Nobody has gained anything yet.")

    return lines
