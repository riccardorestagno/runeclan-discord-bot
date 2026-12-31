"""The bot's slash commands."""

import asyncio

import discord
from discord import app_commands

import clans
from formatting import (
    ARROW, clan_rank, clean, fit_lines, format_achievement, format_competition, format_competition_hiscores, format_event,
    format_hiscore, format_xp_gain, relative_time, strip_html,
)
from runepixels import OVERALL, SKILLS, clan_url

NO_COMPETITIONS = "There are no active competitions at this time."


class ClanNotSet(app_commands.AppCommandError):
    """The Discord server has no clan associated to it."""


class InvalidSkill(app_commands.AppCommandError):
    """The user typed a skill that doesn't exist."""


class SkillTransformer(app_commands.Transformer):
    """
    A command option that only accepts skills.

    Discord allows at most 25 fixed choices, which is fewer than there are skills, so they're suggested as the user types.
    """

    async def transform(self, interaction, value):
        skill = value.strip().lower()
        if skill not in SKILLS:
            raise InvalidSkill(value)

        return skill

    async def autocomplete(self, interaction, value):
        matches = [skill for skill in SKILLS if value.strip().lower() in skill]
        return [app_commands.Choice(name=skill.capitalize(), value=skill) for skill in matches[:25]]


Skill = app_commands.Transform[str, SkillTransformer]


async def start(interaction):
    """
    Returns the name of the clan associated to the Discord server the command was used on.

    Also tells Discord that a reply is coming, because it gives up on commands that don't respond within 3 seconds.
    """

    clan_name = clans.get_clan(interaction.guild_id)
    if not clan_name:
        raise ClanNotSet()

    await interaction.response.defer()

    # Clans set before the move to RunePixels were saved with underscores.
    return clan_name.replace("_", " ")


async def reply(interaction, title, url, lines, if_empty=""):
    description = fit_lines(lines) or if_empty
    embed = discord.Embed(title=title, url=url, description=description, colour=discord.Colour.gold())
    await interaction.followup.send(embed=embed)


@app_commands.command(name="help", description="Lists the bot's commands")
async def show_help(interaction: discord.Interaction):
    lines = [
        f"`/{command.qualified_name}`: {command.description}"
        for command in interaction.client.tree.walk_commands() if not isinstance(command, app_commands.Group)
    ]
    embed = discord.Embed(title="RunePixels bot commands", description="\n".join(lines), colour=discord.Colour.gold())
    await interaction.response.send_message(embed=embed, ephemeral=True)


@app_commands.command(name="setclan", description="Sets the clan this server looks up on RunePixels")
@app_commands.describe(clan="The clan's name, as written in RuneScape")
@app_commands.guild_only()
async def set_clan(interaction: discord.Interaction, clan: app_commands.Range[str, 1, 50]):
    await interaction.response.defer()

    clan_name = (await interaction.client.runepixels.get_clan(clan.strip()))["name"]
    clans.set_clan(interaction.guild_id, clan_name)

    await interaction.followup.send(f"This server is now using {clean(clan_name)}'s RunePixels page: <{clan_url(clan_name)}>")


@app_commands.command(name="removeclan", description="Removes the clan associated to this server")
@app_commands.guild_only()
async def remove_clan(interaction: discord.Interaction):
    if not clans.remove_clan(interaction.guild_id):
        raise ClanNotSet()

    await interaction.response.send_message("This server no longer has a clan associated to it.")


@app_commands.command(name="hiscores", description="Shows the clan's hiscores")
@app_commands.describe(top="How many members to show (default: 15)", skill="The skill to rank by (default: overall)")
@app_commands.guild_only()
async def hiscores(interaction: discord.Interaction, top: app_commands.Range[int, 1, 25] = 15, skill: Skill = OVERALL):
    clan_name = await start(interaction)

    ranking = await interaction.client.runepixels.get_hiscores(clan_name, skill)
    lines = [format_hiscore(position, player) for position, player in enumerate(ranking[:top], start=1)]

    await reply(interaction, f"{clan_name}'s {skill.capitalize()} Hiscores", clan_url(clan_name, "hiscores"),
                lines, if_empty="No hiscores were found.")


@app_commands.command(name="todays-hiscores", description="Shows who gained the most xp today")
@app_commands.describe(top="How many members to show (default: 10)", skill="The skill to rank by (default: overall)")
@app_commands.guild_only()
async def todays_hiscores(interaction: discord.Interaction, top: app_commands.Range[int, 1, 40] = 10, skill: Skill = OVERALL):
    clan_name = await start(interaction)

    gains = await interaction.client.runepixels.get_todays_hiscores(clan_name, skill)
    lines = [format_xp_gain(position, player) for position, player in enumerate(gains["ranking"][:top], start=1)]
    if lines:
        lines = [f"Clan total: {gains['xp']:,} xp", ""] + lines

    await reply(interaction, f"{clan_name}'s {skill.capitalize()} XP Today", clan_url(clan_name, "xp-tracker"),
                lines, if_empty="Nobody has gained any xp yet today.")


@app_commands.command(name="clan-info", description="Shows the clan's profile")
@app_commands.guild_only()
async def clan_info(interaction: discord.Interaction):
    clan_name = await start(interaction)

    clan = await interaction.client.runepixels.get_clan(clan_name)
    lines = [
        f"Members: {clan['totalMembers']:,}",
        f"Total xp: {clan['totalXp']:,}",
        f"Average total level: {clan['totalLevelAverage']:,}",
        f"Citadel level: {clan['citadelLevel']}",
        f"Kill/death ratio: {clan['killDeathRatio']}",
        f"Recruiting: {'Yes' if clan['isRecruiting'] else 'No'}",
    ]
    if clan["homeWorld"]:
        lines.append(f"Home world: {clan['homeWorld']}")
    if clan["lastTrack"]:
        lines.append(f"Last updated: {relative_time(clan['lastTrack'])}")

    motto = clean(strip_html(clan["descriptionTitle"] or ""))
    if motto:
        lines = [f"*{motto}*", ""] + lines

    await reply(interaction, clan["name"], clan_url(clan_name), lines)


@app_commands.command(name="key-ranks", description="Lists the clan's highest ranked members")
@app_commands.guild_only()
async def key_ranks(interaction: discord.Interaction):
    clan_name = await start(interaction)

    members = (await interaction.client.runepixels.get_clan(clan_name))["highestRanks"] or []
    lines = [f"**{clean(member['name'])}** {ARROW} {clan_rank(member['rank'])}" for member in members]

    await reply(interaction, f"{clan_name}'s Key Ranks", clan_url(clan_name),
                lines, if_empty="No key ranks were found.")


@app_commands.command(name="events", description="Shows who recently joined, left or changed rank")
@app_commands.describe(top="How many events to show (default: 10)")
@app_commands.guild_only()
async def events(interaction: discord.Interaction, top: app_commands.Range[int, 1, 40] = 10):
    clan_name = await start(interaction)

    recent_events = await interaction.client.runepixels.get_events(clan_name, top)

    await reply(interaction, f"{clan_name}'s Clan Events", clan_url(clan_name, "activity"),
                [format_event(event) for event in recent_events], if_empty="No events are currently recorded.")


@app_commands.command(name="achievements", description="Shows the members' most recent achievements")
@app_commands.describe(top="How many achievements to show (default: 10)")
@app_commands.guild_only()
async def achievements(interaction: discord.Interaction, top: app_commands.Range[int, 1, 40] = 10):
    clan_name = await start(interaction)

    recent_achievements = await interaction.client.runepixels.get_achievements(clan_name, top)

    await reply(interaction, f"{clan_name}'s Achievements", clan_url(clan_name, "player-activity"),
                [format_achievement(achievement) for achievement in recent_achievements],
                if_empty="No achievements are currently recorded.")


competitions = app_commands.Group(name="competitions", description="The clan's active competitions", guild_only=True)


@competitions.command(name="list", description="Lists the active competitions")
async def competitions_list(interaction: discord.Interaction):
    clan_name = await start(interaction)

    active = await interaction.client.runepixels.get_active_competitions(clan_name)

    await reply(interaction, f"{clan_name}'s Active Competitions", clan_url(clan_name, "competitions"),
                [format_competition(competition) for competition in active], if_empty=NO_COMPETITIONS)


@competitions.command(name="time", description="Shows when the active competitions end")
async def competitions_time(interaction: discord.Interaction):
    clan_name = await start(interaction)

    active = await interaction.client.runepixels.get_active_competitions(clan_name)
    lines = [f"{format_competition(competition)} {ARROW} ends {relative_time(competition['endAt'])}" for competition in active]

    await reply(interaction, f"{clan_name}'s Active Competitions", clan_url(clan_name, "competitions"),
                lines, if_empty=NO_COMPETITIONS)


@competitions.command(name="hiscores", description="Shows the leaders of every active competition")
@app_commands.describe(top="How many participants to show per competition (default: 5)")
async def competitions_hiscores(interaction: discord.Interaction, top: app_commands.Range[int, 1, 10] = 5):
    clan_name = await start(interaction)

    runepixels = interaction.client.runepixels
    active = await runepixels.get_active_competitions(clan_name)
    details = await asyncio.gather(*(runepixels.get_competition(competition["id"]) for competition in active))
    sections = ["\n".join(format_competition_hiscores(competition, top)) + "\n" for competition in details]

    await reply(interaction, f"{clan_name}'s Competition Hiscores", clan_url(clan_name, "competitions"),
                sections, if_empty=NO_COMPETITIONS)


# In the order that /help lists them.
COMMANDS = (
    show_help, set_clan, remove_clan, hiscores, todays_hiscores, competitions, clan_info, key_ranks, events, achievements,
)
