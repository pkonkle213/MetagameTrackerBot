# Discord Bot and Metagame Web App

A Python Discord bot with a separate React web app for the metagame experience.

## Run & Operate

- `python main.py` — run the Discord bot
- `pnpm --filter @workspace/metagame run dev` — run the standalone web app
- `python -m pytest` — run the bot's tests
- `pnpm --filter @workspace/api-server run dev` — run the workspace API server (port 8080)
- `pnpm run typecheck` — full typecheck across all packages
- The bot uses the existing `DATABASE_URL` and its current environment variables from Replit Secrets.

## Stack

- Discord bot: Python 3.12+, `discord.py`, PostgreSQL
- Web workspace: pnpm, Node.js 24, React, Vite, TypeScript
- Shared API scaffold: Express 5, OpenAPI, Drizzle

## Where things live

- `main.py`, `commands/`, `data/`, `services/` — Discord bot source
- `settings.py` — existing bot environment and database configuration
- `tests/` — bot tests
- `artifacts/metagame/` — standalone React app
- `artifacts/api-server/` — workspace API service scaffold
- `lib/api-spec/openapi.yaml` — workspace API contract

## Architecture decisions

- The Discord bot remains a Python application; the React site is a separate artifact.
- The `Discord Bot` workflow keeps its existing `python main.py` command.
- The web artifact runs independently and does not start the bot or connect to its database.

## Pointers

- See the `pnpm-workspace` skill for workspace structure, TypeScript setup, and package details
