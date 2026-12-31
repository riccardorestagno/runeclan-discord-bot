RunePixels Discord Bot
=====================

Description
===========

A discord bot that gathers clan information from https://runepixels.com and posts the requested information 
on the chat channel that the command was sent to.

RunePixels pages are built in the browser by JavaScript, so their HTML has no data to scrape. The bot reads the same public
JSON API that the website uses (https://api.runepixels.com) instead. The API is undocumented, so it may change without notice. 
All calls to it are in `runeclanbot/runepixels.py`.


Dependencies
=================
Supported Python versions: 3.11+ 

- aiohttp (https://pypi.org/project/aiohttp/)
- discord.py 2.4+ (https://pypi.org/project/discord.py/) 


Usage
=======

Add the bot to your discord server: https://discord.com/oauth2/authorize?client_id=292458395280080907&scope=bot+applications.commands&permissions=0

To run the bot yourself, set the `RUNECLANBOT_TOKEN` environment variable to your bot's token, then:

```
pip install -r requirements.txt
cd runeclanbot
python runeclanbot.py
```

Or with Docker, put `RUNECLANBOT_TOKEN=<token>` in a `.env` file, then:

- `scripts/start.ps1` updates the bot to the latest published image and starts it. `scripts/stop.ps1` stops it.
- `docker-compose up -d --build` builds and starts the bot from the code in this folder.
- `docker-compose build` followed by `docker-compose push` publishes a new image.


List of Commands
=================

`/help`: Lists the commands below. 

&nbsp;

`/setclan [clan]`: Sets the clan you wish to search for on RunePixels.

`/removeclan`: Removes the clan association from the Discord server.

&nbsp;

`/hiscores [top] [skill]`: Shows the clan's hiscores. (default: top 15, overall)

`/todays-hiscores [top] [skill]`: Shows who gained the most xp today. (default: top 10, overall)

`/competitions list`: Lists the clan's active competitions.

`/competitions hiscores [top]`: Shows the leaders of every active competition. (default: top 5 for each competition) 

`/competitions time`: Shows when the active competitions end.

`/clan-info`: Shows the clan's profile.

`/key-ranks`: Lists the clan's highest ranked members.

`/events [top]`: Shows who recently joined, left or changed rank. (default: 10 most recent)

`/achievements [top]`: Shows the members' most recent achievements. (default: 10 most recent)

&nbsp;
#### Things to note:
  1. The `top` and `skill` options are optional, and the default value is used if not entered.
  2. Apart from `/help`, the commands do not work in private chat.
  3. A RunePixels day starts at 05:00 UTC, which is when today's hiscores reset.

  
Author
==============
Rick Restagno
