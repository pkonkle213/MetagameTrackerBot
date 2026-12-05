# Discord Bot

A Python Discord bot for managing tournament data, events, stores, and bot services.

## Run & Operate

- `python main.py` — run the Discord bot
- `python -m pytest` — run the bot's tests
- The bot uses the existing `DATABASE_URL` and its current environment variables from Replit Secrets.

## Stack

- Discord bot: Python 3.12+, `discord.py`, PostgreSQL

## Where things live

- `main.py`, `commands/`, `data/`, `services/` — Discord bot source
- `settings.py` — existing bot environment and database configuration
- `tests/` — bot tests

## Architecture decisions

- The `Discord Bot` workflow keeps its existing `python main.py` command.
