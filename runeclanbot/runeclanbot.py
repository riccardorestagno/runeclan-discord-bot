"""Starts the bot. The commands themselves are in commands.py."""

import logging
from os import environ

import discord
from discord import app_commands

from commands import COMMANDS, ClanNotSet, InvalidSkill
from runepixels import ClanNotFound, RunePixels, RunePixelsError

log = logging.getLogger("runeclanbot")


class CommandTree(app_commands.CommandTree):

    async def on_error(self, interaction, error):
        """Tells the user what went wrong, and logs anything that isn't caused by what they entered."""

        error = getattr(error, "original", error)

        if isinstance(error, ClanNotSet):
            message = "This server has no clan yet. Use `/setclan` to choose one."
        elif isinstance(error, InvalidSkill):
            message = "That skill doesn't exist. Please pick one from the list that appears as you type."
        elif isinstance(error, ClanNotFound):
            message = ("RunePixels doesn't know that clan. Please check that its name is spelled correctly. "
                       "If it is, try opening the clan on <https://runepixels.com> first, so that the site starts tracking it.")
        elif isinstance(error, RunePixelsError):
            log.error("%s", error)
            message = "RunePixels isn't responding properly at the moment. Please try again later."
        else:
            log.error("Command failed", exc_info=error)
            message = "Something went wrong while running this command."

        if interaction.response.is_done():
            await interaction.followup.send(message, ephemeral=True)
        else:
            await interaction.response.send_message(message, ephemeral=True)


class RuneClanBot(discord.Client):

    def __init__(self):
        # Slash commands don't need any privileged intents.
        super().__init__(
            intents=discord.Intents(guilds=True),
            allowed_mentions=discord.AllowedMentions.none(),
        )
        self.runepixels = None
        self.tree = CommandTree(self)
        for command in COMMANDS:
            self.tree.add_command(command)

    async def setup_hook(self):
        self.runepixels = RunePixels()
        await self.tree.sync()

    async def close(self):
        await super().close()
        if self.runepixels:
            await self.runepixels.close()


if __name__ == '__main__':
    RuneClanBot().run(environ["RUNECLANBOT_TOKEN"], root_logger=True)
