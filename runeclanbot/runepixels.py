"""
Client for the JSON API behind https://runepixels.com.

The site is a JavaScript app whose HTML pages contain no data, so there is nothing to scrape.
Everything it displays comes from this API, which is public and needs no key.
"""

import asyncio
import json
import time
from datetime import datetime, timedelta, timezone
from urllib.parse import quote

import aiohttp

API_URL = "https://api.runepixels.com/api/v1/"
SITE_URL = "https://runepixels.com"

# RunePixels starts a new tracking day at 05:00 UTC.
DAILY_RESET_HOUR_UTC = 5

COMPETITIONS_PAGE_SIZE = 100

REQUEST_TIMEOUT_SECONDS = 20

# Opening a connection takes longer than most requests, so keep it for as long as the server does (at least 55 seconds).
KEEPALIVE_SECONDS = 50

# Repeated commands share a response for this long. RunePixels itself usually updates a clan less often than this.
CACHE_SECONDS = 60

OVERALL = "overall"
SKILLS = (
    OVERALL, "attack", "defence", "strength", "constitution", "ranged", "prayer", "magic", "cooking", "woodcutting",
    "fletching", "fishing", "firemaking", "crafting", "smithing", "mining", "herblore", "agility", "thieving", "slayer",
    "farming", "runecrafting", "hunter", "construction", "summoning", "dungeoneering", "divination", "invention",
    "archaeology", "necromancy",
)


class RunePixelsError(Exception):
    """RunePixels could not be reached, or returned something unexpected."""

    def __init__(self, message, status=None):
        super().__init__(message)
        self.status = status


class ClanNotFound(RunePixelsError):
    """RunePixels does not know the requested clan."""


def tracking_day(now=None):
    """Returns the start and end of the current RunePixels tracking day."""

    now = now or datetime.now(timezone.utc)
    start = now.replace(hour=DAILY_RESET_HOUR_UTC, minute=0, second=0, microsecond=0)
    if now < start:
        start -= timedelta(days=1)

    return start, start + timedelta(days=1)


def clan_url(clan_name, page="clan"):
    """Returns the address of a clan's page on the RunePixels website."""

    return f"{SITE_URL}/clans/{quote(clan_name.lower().replace(' ', '-'), safe='')}/{page}"


class RunePixels:
    """Must be created while an event loop is running, and closed when it's no longer needed."""

    def __init__(self):
        self.session = aiohttp.ClientSession(
            connector=aiohttp.TCPConnector(keepalive_timeout=KEEPALIVE_SECONDS),
            timeout=aiohttp.ClientTimeout(total=REQUEST_TIMEOUT_SECONDS),
        )
        self.clan_ids = {}
        self.cache = {}

    async def close(self):
        await self.session.close()

    async def _request(self, method, path, **kwargs):
        """Returns the response to a request, reusing the previous one if it's recent. Callers must not modify it."""

        now = time.monotonic()
        self.cache = {key: entry for key, entry in self.cache.items() if entry[0] > now}

        key = json.dumps([method, path, kwargs], sort_keys=True)
        if key not in self.cache:
            self.cache[key] = now + CACHE_SECONDS, await self._send(method, path, **kwargs)

        return self.cache[key][1]

    async def _send(self, method, path, **kwargs):
        """Sends a request to the API and returns the decoded JSON response."""

        try:
            async with self.session.request(method, API_URL + path, **kwargs) as response:
                if response.status == 200:
                    return await response.json()

                error = await response.text()
        except (aiohttp.ClientError, asyncio.TimeoutError, ValueError) as exception:
            raise RunePixelsError(f"{method} {path} failed: {exception!r}") from exception

        raise RunePixelsError(f"{method} {path} returned {response.status}: {error[:300]}", response.status)

    async def get_clan(self, clan_name):
        """Returns a clan's profile. Spaces, underscores and hyphens in the name are interchangeable."""

        # Without this, a name made only of dots would be resolved as a relative path.
        if not clan_name.strip(". "):
            raise ClanNotFound(clan_name)

        try:
            clan = await self._request("GET", f"clans/{quote(clan_name, safe='')}")
        except RunePixelsError as error:
            # 404: not in RunePixels' database. 422: could never be a clan name, e.g. because it's too long.
            if error.status in (404, 422):
                raise ClanNotFound(clan_name) from error
            raise

        self.clan_ids[clan_name] = clan["id"]
        return clan

    async def _clan_path(self, clan_name, path):
        """Every clan resource other than the profile is looked up by ID instead of by name."""

        if clan_name not in self.clan_ids:
            await self.get_clan(clan_name)

        return f"clans/{self.clan_ids[clan_name]}/{path}"

    async def get_hiscores(self, clan_name, skill=OVERALL):
        """Returns the clan's top members by total xp in a skill."""

        path = await self._clan_path(clan_name, "players/hiscores")
        return (await self._request("POST", path, json={"skill": skill}))["ranking"]

    async def get_todays_hiscores(self, clan_name, skill=OVERALL):
        """Returns today's xp gains: the top members in "ranking", and the whole clan's gain in "xp"."""

        start, end = tracking_day()
        path = await self._clan_path(clan_name, "players/ranking")
        return await self._request("POST", path, json={"skill": skill, "from": start.isoformat(), "to": end.isoformat()})

    async def get_events(self, clan_name, limit):
        """Returns the most recent membership changes: joins, leaves, rank changes and renames."""

        path = await self._clan_path(clan_name, "activity")
        return await self._request("GET", path, params={"limit": limit})

    async def get_achievements(self, clan_name, limit):
        """Returns the most recent in-game achievements of the clan's members."""

        path = await self._clan_path(clan_name, "players/activity")
        return await self._request("POST", path, json={"limit": limit})

    async def get_active_competitions(self, clan_name):
        """Returns the clan's running competitions, soonest to end first."""

        path = await self._clan_path(clan_name, "competitions")
        competitions = []

        # The API lists competitions in no useful order, so active ones can be on any page.
        while True:
            page = await self._request("GET", path, params={"limit": COMPETITIONS_PAGE_SIZE, "offset": len(competitions)})
            competitions += page
            if len(page) < COMPETITIONS_PAGE_SIZE:
                break

        active = [competition for competition in competitions if competition["started"] and not competition["ended"]]
        return sorted(active, key=lambda competition: competition["endAt"])

    async def get_competition(self, competition_id):
        """Returns a competition including its teams and their participants."""

        return await self._request("GET", f"competitions/{competition_id}")
