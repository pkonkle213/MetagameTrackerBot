"""Discord bot process entry point.

Application construction and event wiring live in :mod:`bot_runtime`; keeping
this module as a composition root makes importing the bot safe for tests.
"""

from bot_runtime import create_bot, register_bot_events
from settings import DISCORDTOKEN


bot = create_bot()
register_bot_events(bot)


if __name__ == "__main__":
    bot.run(DISCORDTOKEN)
