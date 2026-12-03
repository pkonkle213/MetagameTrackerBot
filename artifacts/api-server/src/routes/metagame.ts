import { Router, type IRouter } from "express";
import {
  GetMetagameQueryParams,
  GetMetagameResponse,
  ListFormatsByGameParams,
  ListFormatsByGameResponse,
  ListGamesResponse,
} from "@workspace/api-zod";
import { pool } from "@workspace/db";

const router: IRouter = Router();

interface GameRow {
  id: number;
  gameName: string;
}

interface FormatRow {
  id: number;
  gameId: number;
  formatName: string;
  lastBanUpdate: string | Date | null;
}

interface MetagameRow {
  archetypePlayed: string;
  metagamePercent: number;
  winPercent: number;
}

const DATE_TIME_ZONE = "America/New_York";
const LOOKBACK_WEEKS = 8;

function dateInNewYork(): string {
  const parts = new Intl.DateTimeFormat("en-US", {
    timeZone: DATE_TIME_ZONE,
    year: "numeric",
    month: "2-digit",
    day: "2-digit",
  }).formatToParts(new Date());
  const part = (type: Intl.DateTimeFormatPartTypes) =>
    parts.find((item) => item.type === type)?.value ?? "";

  return `${part("year")}-${part("month")}-${part("day")}`;
}

function dateString(value: string | Date): string {
  return value instanceof Date ? value.toISOString().slice(0, 10) : value.slice(0, 10);
}

function getDateWindow(lastBanUpdate: string | Date | null) {
  const endDate = dateInNewYork();
  const start = new Date(`${endDate}T00:00:00.000Z`);
  const daysSinceMonday = (start.getUTCDay() + 6) % 7;
  start.setUTCDate(start.getUTCDate() - daysSinceMonday - LOOKBACK_WEEKS * 7);

  let startDate = start.toISOString().slice(0, 10);
  if (lastBanUpdate) {
    const banDate = dateString(lastBanUpdate);
    if (banDate > startDate) {
      startDate = banDate > endDate ? endDate : banDate;
    }
  }

  return { startDate, endDate };
}

function logRouteError(
  req: Parameters<Parameters<IRouter["get"]>[1]>[0],
  operation: string,
  error: unknown,
) {
  req.log.error({ err: error }, `${operation} failed`);
}

router.get("/games", async (req, res) => {
  try {
    const { rows } = await pool.query<GameRow>(`
      SELECT id, game_name AS "gameName"
      FROM games
      ORDER BY game_name
    `);
    const response = ListGamesResponse.parse(rows);
    res.json(response);
  } catch (error) {
    logRouteError(req, "Loading games", error);
    res.status(500).json({ error: "Unable to load games." });
  }
});

router.get("/games/:gameId/formats", async (req, res) => {
  const parsedParams = ListFormatsByGameParams.safeParse(req.params);
  if (!parsedParams.success) {
    res.status(400).json({ error: "The game id must be a positive integer." });
    return;
  }

  try {
    const { rows } = await pool.query<FormatRow>(
      `
        SELECT
          id,
          game_id AS "gameId",
          format_name AS "formatName",
          last_ban_update AS "lastBanUpdate"
        FROM formats
        WHERE game_id = $1
        ORDER BY format_name
      `,
      [parsedParams.data.gameId],
    );
    const response = rows.map((row) => ({
      id: row.id,
      formatName: row.formatName,
      lastBanUpdate: row.lastBanUpdate
        ? dateString(row.lastBanUpdate)
        : null,
    }));
    ListFormatsByGameResponse.parse(response);
    res.json(response);
  } catch (error) {
    logRouteError(req, "Loading game formats", error);
    res.status(500).json({ error: "Unable to load formats." });
  }
});

router.get("/metagame", async (req, res) => {
  const parsedQuery = GetMetagameQueryParams.safeParse(req.query);
  if (!parsedQuery.success) {
    res.status(400).json({
      error: "Game id and format id must be positive integers.",
    });
    return;
  }

  const { gameId, formatId } = parsedQuery.data;

  try {
    const formatResult = await pool.query<FormatRow>(
      `
        SELECT
          id,
          game_id AS "gameId",
          format_name AS "formatName",
          last_ban_update AS "lastBanUpdate"
        FROM formats
        WHERE id = $1 AND game_id = $2
        LIMIT 1
      `,
      [formatId, gameId],
    );
    const selectedFormat = formatResult.rows[0];
    if (!selectedFormat) {
      res.status(404).json({ error: "The selected game or format was not found." });
      return;
    }

    const { startDate, endDate } = getDateWindow(selectedFormat.lastBanUpdate);
    const { rows } = await pool.query<MetagameRow>(
      `
        WITH results AS (
          SELECT
            COALESCE(ua.archetype_played, 'Unknown') AS archetype_played,
            fs.wins,
            fs.losses,
            fs.draws
          FROM full_standings fs
          LEFT JOIN unique_archetypes ua
            ON fs.event_id = ua.event_id
            AND UPPER(fs.player_name) = UPPER(ua.player_name)
          INNER JOIN events e ON fs.event_id = e.id
          INNER JOIN stores_view s ON e.discord_id = s.discord_id
          WHERE e.event_date BETWEEN $3::date AND $4::date
            AND e.game_id = $1
            AND e.format_id = $2
            AND s.used_for_data = TRUE
        ),
        grouped AS (
          SELECT
            archetype_played,
            SUM(wins)::numeric
              / NULLIF(SUM(wins + losses + draws), 0) * 100 AS win_percent,
            COUNT(*)::numeric
              / NULLIF(SUM(COUNT(*)) OVER (), 0) * 100 AS metagame_percent
          FROM results
          GROUP BY archetype_played
        )
        SELECT
          archetype_played AS "archetypePlayed",
          ROUND(metagame_percent, 2)::double precision AS "metagamePercent",
          ROUND(win_percent, 2)::double precision AS "winPercent"
        FROM grouped
        WHERE metagame_percent >= 2 AND win_percent IS NOT NULL
        ORDER BY metagame_percent DESC, win_percent DESC
      `,
      [gameId, formatId, startDate, endDate],
    );

    const response = { startDate, endDate, results: rows };
    GetMetagameResponse.parse(response);
    res.json(response);
  } catch (error) {
    logRouteError(req, "Loading metagame data", error);
    res.status(500).json({ error: "Unable to load metagame data." });
  }
});

export default router;
