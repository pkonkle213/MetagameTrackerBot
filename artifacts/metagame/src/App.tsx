import { useEffect, useMemo, useRef, useState, type ReactNode } from 'react';
import { QueryClient, QueryClientProvider, useQueryClient } from '@tanstack/react-query';
import {
  getGetMetagameQueryKey,
  getListFormatsByGameQueryKey,
  getListGamesQueryKey,
  useGetMetagame,
  useListFormatsByGame,
  useListGames,
} from '@workspace/api-client-react';
import {
  Cell,
  Pie,
  PieChart,
  ResponsiveContainer,
  Tooltip,
} from 'recharts';
import {
  Activity,
  AlertCircle,
  Check,
  ChevronDown,
  Clock3,
  Download,
  Moon,
  Printer,
  RefreshCw,
  Sun,
  Swords,
} from 'lucide-react';
import { ErrorBoundary } from '@/components/error-boundary';
import { Toaster } from '@/components/ui/toaster';
import { TooltipProvider } from '@/components/ui/tooltip';
import NotFound from '@/pages/not-found';
import {
  Route,
  Switch,
  useLocation,
  Router as WouterRouter,
} from 'wouter';

const queryClient = new QueryClient({
  defaultOptions: {
    queries: {
      staleTime: 5 * 60 * 1000,
      refetchOnWindowFocus: false,
    },
  },
});

const OTHER_THRESHOLD_PERCENT = 2;
const REFRESH_OPTIONS = [
  { label: '5 minutes', ms: 5 * 60 * 1000 },
  { label: '15 minutes', ms: 15 * 60 * 1000 },
  { label: '1 hour', ms: 60 * 60 * 1000 },
  { label: '24 hours', ms: 24 * 60 * 60 * 1000 },
];

function percent(value: number) {
  return `${Number(value).toFixed(1)}%`;
}

function archetypeColor(index: number) {
  const hue = (index * 137.508) % 360;
  return `hsl(${hue.toFixed(1)} 50% 42%)`;
}

function readableDateRange(startDate: string, endDate: string) {
  const formatDate = (value: string) => {
    const [year, month, day] = value.slice(0, 10).split('-').map(Number);
    const parsed = new Date(year, month - 1, day);
    return Number.isNaN(parsed.getTime())
      ? value
      : parsed.toLocaleDateString('en-US', { month: 'short', day: 'numeric', year: 'numeric' });
  };
  return `${formatDate(startDate)} — ${formatDate(endDate)}`;
}

function exportCsv(rows: Array<{ archetypePlayed: string; metagamePercent: number; winPercent: number }>) {
  const quote = (value: string | number) => `"${String(value).replaceAll('"', '""')}"`;
  const csv = [
    ['Archetype', 'Metagame share (%)', 'Win rate (%)'].map(quote).join(','),
    ...rows.map((row) => [row.archetypePlayed, row.metagamePercent, row.winPercent].map(quote).join(',')),
  ].join('\r\n');
  const blob = new Blob([`\uFEFF${csv}`], { type: 'text/csv;charset=utf-8' });
  const url = URL.createObjectURL(blob);
  const link = document.createElement('a');
  link.href = url;
  link.download = 'recent-metagame.csv';
  document.body.appendChild(link);
  link.click();
  link.remove();
  URL.revokeObjectURL(url);
}

function Home() {
  const client = useQueryClient();
  const [gameId, setGameId] = useState<number | undefined>();
  const [formatId, setFormatId] = useState<number | undefined>();
  const [dark, setDark] = useState(false);
  const [autoRefresh, setAutoRefresh] = useState(false);
  const [refreshMs, setRefreshMs] = useState(REFRESH_OPTIONS[0].ms);
  const [menuOpen, setMenuOpen] = useState(false);
  const [spinning, setSpinning] = useState(false);
  const menuRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    const saved = window.localStorage.getItem('metagame-theme');
    setDark(saved === 'dark');
  }, []);
  useEffect(() => {
    document.documentElement.classList.toggle('dark', dark);
    window.localStorage.setItem('metagame-theme', dark ? 'dark' : 'light');
  }, [dark]);
  useEffect(() => {
    const closeOnOutside = (event: MouseEvent) => {
      if (menuRef.current && !menuRef.current.contains(event.target as Node)) setMenuOpen(false);
    };
    document.addEventListener('mousedown', closeOnOutside);
    return () => document.removeEventListener('mousedown', closeOnOutside);
  }, []);

  const gamesQuery = useListGames({
    query: {
      queryKey: getListGamesQueryKey(),
      staleTime: 5 * 60 * 1000,
      refetchOnWindowFocus: false,
    },
  });
  const games = gamesQuery.data ?? [];

  useEffect(() => {
    if (!gamesQuery.data) return;
    if (gameId !== undefined && games.some((game) => game.id === gameId)) return;
    const preferred = games.find((game) => game.gameName.toLowerCase() === 'magic');
    setGameId(preferred?.id ?? games[0]?.id);
    setFormatId(undefined);
  }, [gamesQuery.data, games, gameId]);

  const formatsQuery = useListFormatsByGame(gameId ?? 0, {
    query: {
      queryKey: getListFormatsByGameQueryKey(gameId ?? 0),
      enabled: gameId !== undefined,
      staleTime: 5 * 60 * 1000,
      refetchOnWindowFocus: false,
    },
  });
  const formats = formatsQuery.data ?? [];

  useEffect(() => {
    if (!gameId || !formatsQuery.data) return;
    if (formatId !== undefined && formats.some((format) => format.id === formatId)) return;
    const preferred = formats.find((format) => format.formatName.toLowerCase() === 'pauper');
    setFormatId(preferred?.id ?? formats[0]?.id);
  }, [gameId, formatsQuery.data, formats, formatId]);

  const metaParams = { gameId: gameId ?? 0, formatId: formatId ?? 0 };
  const metagameQuery = useGetMetagame(metaParams, {
    query: {
      queryKey: getGetMetagameQueryKey(metaParams),
      enabled: gameId !== undefined && formatId !== undefined,
      staleTime: 5 * 60 * 1000,
      refetchOnWindowFocus: false,
      refetchInterval: autoRefresh ? refreshMs : false,
    },
  });

  const data = metagameQuery.data;
  const allRows = useMemo(
    () => [...(data?.results ?? [])].sort((a, b) => b.metagamePercent - a.metagamePercent),
    [data?.results],
  );
  const chartRows = useMemo(() => {
    const featuredRows = allRows
      .filter((row) => row.metagamePercent > OTHER_THRESHOLD_PERCENT)
      .map((row, index) => ({
        ...row,
        name: row.archetypePlayed,
        color: archetypeColor(index),
      }));
    const otherRows = allRows.filter((row) => row.metagamePercent <= OTHER_THRESHOLD_PERCENT);
    if (otherRows.length === 0) return featuredRows;

    const otherShare = otherRows.reduce((sum, row) => sum + row.metagamePercent, 0);
    const weightedWins = otherRows.reduce((sum, row) => sum + row.metagamePercent * row.winPercent, 0);
    return [
      ...featuredRows,
      {
        archetypePlayed: 'Other',
        name: 'Other',
        metagamePercent: otherShare,
        winPercent: otherShare ? weightedWins / otherShare : 0,
        color: archetypeColor(featuredRows.length),
      },
    ];
  }, [allRows]);
  const totalShare = allRows.reduce((sum, row) => sum + row.metagamePercent, 0);
  const averageWin = totalShare
    ? allRows.reduce((sum, row) => sum + row.metagamePercent * row.winPercent, 0) / totalShare
    : 0;
  const currentGame = games.find((game) => game.id === gameId);
  const currentFormat = formats.find((format) => format.id === formatId);
  const isLoading = gamesQuery.isLoading || formatsQuery.isLoading || metagameQuery.isLoading;
  const isFetching = gamesQuery.isFetching || formatsQuery.isFetching || metagameQuery.isFetching;

  useEffect(() => {
    if (isFetching) {
      setSpinning(true);
      return undefined;
    }
    const timer = window.setTimeout(() => setSpinning(false), 550);
    return () => window.clearTimeout(timer);
  }, [isFetching]);

  const refresh = async () => {
    const requests: Array<Promise<unknown>> = [
      client.invalidateQueries({ queryKey: getListGamesQueryKey() }),
    ];
    if (gameId !== undefined) {
      requests.push(client.invalidateQueries({ queryKey: getListFormatsByGameQueryKey(gameId) }));
    }
    if (gameId !== undefined && formatId !== undefined) {
      requests.push(client.invalidateQueries({ queryKey: getGetMetagameQueryKey({ gameId, formatId }) }));
    }
    await Promise.all(requests);
  };

  const lastUpdated = metagameQuery.dataUpdatedAt
    ? new Date(metagameQuery.dataUpdatedAt).toLocaleTimeString('en-US', { hour: 'numeric', minute: '2-digit' })
    : null;

  return (
    <div className="page-grain min-h-[100dvh] bg-background text-foreground">
      <main className="relative z-10 mx-auto w-full max-w-[1440px] px-4 pb-12 pt-5 sm:px-7 sm:pt-8 lg:px-10">
        <header className="mb-8 flex flex-col justify-between gap-6 border-b border-border/80 pb-6 lg:flex-row lg:items-end">
          <div className="enter">
            <div className="mb-4 flex items-center gap-2 text-[11px] font-extrabold uppercase tracking-[.22em] text-primary">
              <span className="grid h-7 w-7 place-items-center rounded-lg bg-primary text-primary-foreground"><Swords size={15} /></span>
              Field notes <span className="text-muted-foreground">/</span> MTG metagame
            </div>
            <h1 className="max-w-3xl text-[clamp(2rem,5vw,4.2rem)] font-extrabold leading-[.99] tracking-[-.065em]">
              Know what’s<br className="hidden sm:block" /> across the table.
            </h1>
            <p className="mt-4 max-w-xl text-sm leading-6 text-muted-foreground sm:text-base">
              Recent overall archetype share and win rates, drawn from the selected game and format.
            </p>
            <div className="mt-4 flex flex-wrap items-center gap-x-4 gap-y-2 text-xs text-muted-foreground">
              {lastUpdated && <span className="inline-flex items-center gap-1.5"><Clock3 size={13} /> Updated {lastUpdated}</span>}
              {data && <span className="font-mono-data">{readableDateRange(data.startDate, data.endDate)}</span>}
              {isFetching && <span className="inline-flex items-center gap-1.5 text-primary"><Activity size={13} /> Syncing field</span>}
            </div>
          </div>
          <div className="print-hidden flex flex-wrap items-center gap-2">
            <div className="relative" ref={menuRef}>
              <div className="flex h-10 overflow-hidden rounded-xl border border-border bg-card shadow-sm">
                <button
                  type="button"
                  onClick={refresh}
                  disabled={isFetching}
                  className="flex items-center gap-2 px-3 text-sm font-bold transition-colors hover:bg-muted disabled:opacity-50"
                  data-testid="button-refresh"
                >
                  <RefreshCw size={15} className={spinning ? 'animate-spin' : ''} /> Refresh
                </button>
                <span className="my-2 w-px bg-border" />
                <button type="button" onClick={() => setMenuOpen((open) => !open)} className="px-3 text-muted-foreground hover:bg-muted" aria-label="Refresh settings" aria-expanded={menuOpen} data-testid="button-refresh-options">
                  <ChevronDown size={15} />
                </button>
              </div>
              {menuOpen && (
                <div className="absolute right-0 top-12 z-30 w-64 rounded-2xl border border-border bg-card p-3 shadow-xl">
                  <label className="flex cursor-pointer items-center justify-between gap-3 rounded-xl px-2 py-2.5 text-sm font-bold">
                    Auto-refresh
                    <input
                      type="checkbox"
                      checked={autoRefresh}
                      onChange={(event) => setAutoRefresh(event.target.checked)}
                      className="h-4 w-4 accent-[hsl(var(--primary))]"
                      data-testid="toggle-auto-refresh"
                    />
                  </label>
                  <p className="px-2 pb-2 text-xs text-muted-foreground">Update this field automatically</p>
                  <div className="border-t border-border pt-2">
                    {REFRESH_OPTIONS.map((option) => (
                      <button key={option.ms} type="button" onClick={() => { setRefreshMs(option.ms); setAutoRefresh(true); setMenuOpen(false); }} className="flex w-full items-center justify-between rounded-lg px-2 py-2 text-left text-sm hover:bg-muted" data-testid={`refresh-interval-${option.ms}`}>
                        {option.label}{refreshMs === option.ms && autoRefresh ? <Check size={15} className="text-primary" /> : null}
                      </button>
                    ))}
                  </div>
                </div>
              )}
            </div>
            <button type="button" onClick={() => window.print()} className="grid h-10 w-10 place-items-center rounded-xl border border-border bg-card text-muted-foreground transition-colors hover:bg-muted" aria-label="Print or save as PDF" data-testid="button-print"><Printer size={16} /></button>
            <button type="button" onClick={() => setDark((value) => !value)} className="grid h-10 w-10 place-items-center rounded-xl border border-border bg-card text-muted-foreground transition-colors hover:bg-muted" aria-label={dark ? 'Switch to light mode' : 'Switch to dark mode'} data-testid="button-theme">
              {dark ? <Sun size={16} /> : <Moon size={16} />}
            </button>
          </div>
        </header>

        <section className="mb-7 grid grid-cols-1 gap-3 sm:grid-cols-2 lg:max-w-[720px]" aria-label="Metagame filters">
          <label className="group relative rounded-2xl border border-border bg-card px-4 pb-3 pt-3 shadow-sm transition-colors focus-within:border-primary/60" data-testid="field-game">
            <span className="mb-1 block text-[10px] font-extrabold uppercase tracking-[.18em] text-muted-foreground">Game</span>
            <select
              value={gameId ?? ''}
              onChange={(event) => { setGameId(event.target.value ? Number(event.target.value) : undefined); setFormatId(undefined); }}
              disabled={gamesQuery.isLoading || games.length === 0}
              className="w-full cursor-pointer appearance-none bg-transparent pr-6 text-base font-extrabold outline-none disabled:cursor-wait"
              data-testid="select-game"
            >
              {games.length === 0 && <option value="">{gamesQuery.isLoading ? 'Loading games…' : 'No games available'}</option>}
              {games.map((game) => <option key={game.id} value={game.id}>{game.gameName}</option>)}
            </select>
            <ChevronDown className="pointer-events-none absolute right-4 top-[2.35rem] text-muted-foreground" size={15} />
          </label>
          <label className="group relative rounded-2xl border border-border bg-card px-4 pb-3 pt-3 shadow-sm transition-colors focus-within:border-primary/60" data-testid="field-format">
            <span className="mb-1 block text-[10px] font-extrabold uppercase tracking-[.18em] text-muted-foreground">Format</span>
            <select
              value={formatId ?? ''}
              onChange={(event) => setFormatId(event.target.value ? Number(event.target.value) : undefined)}
              disabled={gameId === undefined || formatsQuery.isLoading || formats.length === 0}
              className="w-full cursor-pointer appearance-none bg-transparent pr-6 text-base font-extrabold outline-none disabled:cursor-wait"
              data-testid="select-format"
            >
              {formats.length === 0 && <option value="">{formatsQuery.isLoading ? 'Loading formats…' : gameId === undefined ? 'Choose a game first' : 'No formats available'}</option>}
              {formats.map((format) => <option key={format.id} value={format.id}>{format.formatName}</option>)}
            </select>
            <ChevronDown className="pointer-events-none absolute right-4 top-[2.35rem] text-muted-foreground" size={15} />
          </label>
        </section>

        {gamesQuery.isError ? (
          <section className="rounded-3xl border border-destructive/30 bg-card p-8 text-center print-surface" role="alert">
            <AlertCircle className="mx-auto mb-3 text-destructive" />
            <h2 className="text-lg font-extrabold">Couldn’t load available games</h2>
            <p className="mt-2 text-sm text-muted-foreground">The game list request failed. Try again to reconnect to the metagame service.</p>
            <button type="button" onClick={() => gamesQuery.refetch()} className="mt-5 rounded-xl bg-primary px-4 py-2.5 text-sm font-bold text-primary-foreground" data-testid="button-retry-games">Try again</button>
          </section>
        ) : formatsQuery.isError ? (
          <section className="rounded-3xl border border-destructive/30 bg-card p-8 text-center print-surface" role="alert">
            <AlertCircle className="mx-auto mb-3 text-destructive" />
            <h2 className="text-lg font-extrabold">Couldn’t load formats</h2>
            <p className="mt-2 text-sm text-muted-foreground">Formats for {currentGame?.gameName ?? 'this game'} could not be retrieved.</p>
            <button type="button" onClick={() => formatsQuery.refetch()} className="mt-5 rounded-xl bg-primary px-4 py-2.5 text-sm font-bold text-primary-foreground" data-testid="button-retry-formats">Try again</button>
          </section>
        ) : !gameId || !formatId ? (
          <section className="rounded-3xl border border-dashed border-border bg-card/70 px-6 py-16 text-center print-surface">
            <Swords className="mx-auto mb-4 text-primary" size={28} />
            <h2 className="text-lg font-extrabold">Choose a game and format</h2>
            <p className="mt-2 text-sm text-muted-foreground">The metagame view will appear when both selections are ready.</p>
          </section>
        ) : metagameQuery.isError ? (
          <section className="rounded-3xl border border-destructive/30 bg-card p-8 text-center print-surface" role="alert">
            <AlertCircle className="mx-auto mb-3 text-destructive" />
            <h2 className="text-lg font-extrabold">Metagame data is unavailable</h2>
            <p className="mt-2 text-sm text-muted-foreground">The request for {currentGame?.gameName} · {currentFormat?.formatName} didn’t complete.</p>
            <button type="button" onClick={() => metagameQuery.refetch()} className="mt-5 rounded-xl bg-primary px-4 py-2.5 text-sm font-bold text-primary-foreground" data-testid="button-retry-metagame">Try again</button>
          </section>
        ) : isLoading ? (
          <section className="rounded-3xl border border-border bg-card p-5 sm:p-8 print-surface" aria-label="Loading metagame data" data-testid="status-loading">
            <div className="mb-7 flex items-center justify-between">
              <div className="space-y-2"><div className="h-3 w-28 animate-pulse rounded bg-muted" /><div className="h-7 w-52 animate-pulse rounded bg-muted" /></div>
              <div className="h-9 w-24 animate-pulse rounded-xl bg-muted" />
            </div>
            <div className="grid gap-6 lg:grid-cols-[1fr_minmax(320px,460px)_1fr]">
              <div className="space-y-3">{[0, 1, 2].map((item) => <div key={item} className="h-[72px] animate-pulse rounded-2xl bg-muted" />)}</div>
              <div className="mx-auto aspect-square w-full max-w-[420px] animate-pulse rounded-full bg-muted" />
              <div className="space-y-3">{[0, 1, 2].map((item) => <div key={item} className="h-[72px] animate-pulse rounded-2xl bg-muted" />)}</div>
            </div>
          </section>
        ) : !data || allRows.length === 0 ? (
          <section className="rounded-3xl border border-dashed border-border bg-card/70 px-6 py-16 text-center print-surface" data-testid="status-empty">
            <div className="mx-auto mb-4 grid h-14 w-14 place-items-center rounded-2xl bg-accent text-accent-foreground"><Activity size={24} /></div>
            <h2 className="text-lg font-extrabold">No metagame results in this window</h2>
            <p className="mx-auto mt-2 max-w-md text-sm leading-6 text-muted-foreground">There are no archetype results to chart for {currentGame?.gameName} · {currentFormat?.formatName}. Refresh later to check for new results.</p>
            <button type="button" onClick={refresh} className="mt-5 inline-flex items-center gap-2 rounded-xl border border-border bg-card px-4 py-2.5 text-sm font-bold hover:bg-muted" data-testid="button-refresh-empty"><RefreshCw size={14} /> Refresh data</button>
          </section>
        ) : (
          <>
            <section className="print-surface print-break-avoid overflow-hidden rounded-[28px] border border-border bg-card shadow-[0_18px_60px_-42px_rgba(28,49,45,.4)]">
              <div className="flex flex-col gap-5 border-b border-border/80 px-5 py-5 sm:flex-row sm:items-end sm:justify-between sm:px-8">
                <div>
                  <div className="mb-2 flex items-center gap-2 text-[10px] font-extrabold uppercase tracking-[.2em] text-primary">
                    <span className="h-1.5 w-1.5 rounded-full bg-primary" /> Overall field
                  </div>
                  <h2 className="text-2xl font-extrabold tracking-[-.045em] sm:text-3xl" data-testid="text-metagame-title">{currentGame?.gameName} / {currentFormat?.formatName}</h2>
                  <p className="mt-1.5 text-sm text-muted-foreground">Archetype share, with win rate for each deck</p>
                </div>
                <div className="print-hidden flex items-center gap-2">
                  <div className="mr-2 hidden text-right sm:block">
                    <p className="font-mono-data text-lg font-medium">{allRows.length}</p>
                    <p className="text-[10px] font-extrabold uppercase tracking-[.14em] text-muted-foreground">Archetypes</p>
                  </div>
                  <button type="button" onClick={() => exportCsv(allRows)} className="inline-flex h-10 items-center gap-2 rounded-xl border border-border bg-background px-3.5 text-sm font-bold transition-colors hover:bg-muted" data-testid="button-export-csv"><Download size={15} /> <span className="hidden sm:inline">Export CSV</span><span className="sm:hidden">CSV</span></button>
                </div>
              </div>

              <div className="px-4 py-5 sm:px-7 sm:py-7">
                <div className="grid items-center gap-3 lg:grid-cols-[minmax(0,1fr)_minmax(300px,440px)_minmax(0,1fr)] lg:gap-5">
                  <div className="order-2 grid grid-cols-1 gap-2 sm:grid-cols-2 lg:order-1 lg:grid-cols-1">
                    {chartRows.slice(0, Math.ceil(chartRows.length / 2)).map((row) => <ArchetypeCard key={row.name} row={row} />)}
                  </div>
                  <div className="relative order-1 mx-auto aspect-square w-full max-w-[440px] lg:order-2" role="img" aria-label={`Counter-clockwise pie chart showing metagame share for ${chartRows.length} chart segments`}>
                    <ResponsiveContainer width="100%" height="100%">
                      <PieChart>
                        <Pie
                          data={chartRows}
                          dataKey="metagamePercent"
                          nameKey="name"
                          cx="50%"
                          cy="50%"
                          outerRadius="91%"
                          innerRadius="49%"
                          startAngle={90}
                          endAngle={-270}
                          paddingAngle={1.4}
                          stroke="none"
                          isAnimationActive={false}
                        >
                          {chartRows.map((row) => <Cell key={row.name} fill={row.color} />)}
                        </Pie>
                        <Tooltip
                          content={({ active, payload }) => active && payload?.length ? (
                            <div className="rounded-xl border border-border bg-card px-3 py-2.5 text-sm shadow-xl">
                              <div className="mb-1 flex items-center gap-2 font-extrabold"><span className="h-2.5 w-2.5 rounded-sm" style={{ backgroundColor: payload[0].payload.color }} />{payload[0].payload.name}</div>
                              <div className="flex gap-4 text-xs text-muted-foreground"><span>Share <b className="text-foreground">{percent(Number(payload[0].value))}</b></span><span>Win <b className="text-foreground">{percent(Number(payload[0].payload.winPercent))}</b></span></div>
                            </div>
                          ) : null}
                        />
                      </PieChart>
                    </ResponsiveContainer>
                    <div className="pointer-events-none absolute inset-0 flex flex-col items-center justify-center text-center">
                      <span className="mb-1 text-[9px] font-extrabold uppercase tracking-[.2em] text-muted-foreground sm:text-[10px]">Field share</span>
                      <span className="font-mono-data text-3xl font-medium tracking-[-.08em] sm:text-5xl">{percent(totalShare)}</span>
                      <span className="mt-1 text-[10px] text-muted-foreground sm:text-xs">{allRows.length} archetypes tracked</span>
                    </div>
                  </div>
                  <div className="order-3 grid grid-cols-1 gap-2 sm:grid-cols-2 lg:grid-cols-1">
                    {chartRows.slice(Math.ceil(chartRows.length / 2)).map((row) => <ArchetypeCard key={row.name} row={row} />)}
                  </div>
                </div>
                <div className="mt-5 flex flex-wrap items-center justify-center gap-x-5 gap-y-2 border-t border-border/70 pt-4 text-xs text-muted-foreground">
                  <span className="inline-flex items-center gap-2"><span className="h-2 w-2 rounded-full bg-primary" /> Metagame share</span>
                  <span className="inline-flex items-center gap-2"><span className="h-2 w-2 rounded-full bg-secondary-foreground/50" /> Win percentage</span>
                  {data && <span className="font-mono-data">{readableDateRange(data.startDate, data.endDate)}</span>}
                </div>
              </div>
            </section>

            <section className="mt-6 print-break-avoid rounded-[24px] border border-border bg-card print-surface" aria-labelledby="all-archetypes-heading">
              <div className="flex items-end justify-between gap-4 border-b border-border/80 px-5 py-5 sm:px-7">
                <div>
                  <p className="mb-1 text-[10px] font-extrabold uppercase tracking-[.2em] text-muted-foreground">Full field</p>
                  <h2 id="all-archetypes-heading" className="text-xl font-extrabold tracking-[-.04em]">Every archetype</h2>
                </div>
                <span className="font-mono-data text-xs text-muted-foreground">{allRows.length} entries</span>
              </div>
              <div className="overflow-x-auto">
                <table className="w-full min-w-[520px] border-collapse text-left">
                  <thead>
                    <tr className="text-[10px] font-extrabold uppercase tracking-[.16em] text-muted-foreground">
                      <th className="px-5 py-3 sm:px-7">Archetype</th>
                      <th className="px-4 py-3 text-right">Metagame share</th>
                      <th className="px-5 py-3 text-right sm:px-7">Win rate</th>
                    </tr>
                  </thead>
                  <tbody>
                    {allRows.map((row, index) => (
                      <tr key={`${row.archetypePlayed}-${index}`} className="border-t border-border/70 transition-colors hover:bg-muted/50" data-testid={`row-archetype-${index}`}>
                        <td className="px-5 py-3.5 sm:px-7">
                          <div className="flex items-center gap-3">
                             <span className="h-3 w-3 shrink-0 rounded-[4px]" style={{ backgroundColor: archetypeColor(index) }} />
                            <span className="text-sm font-bold">{row.archetypePlayed}</span>
                          </div>
                        </td>
                        <td className="px-4 py-3.5 text-right font-mono-data text-sm">{percent(row.metagamePercent)}</td>
                        <td className="px-5 py-3.5 text-right font-mono-data text-sm font-medium sm:px-7">{percent(row.winPercent)}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
              <div className="flex flex-col gap-2 border-t border-border/70 px-5 py-4 text-xs text-muted-foreground sm:flex-row sm:items-center sm:justify-between sm:px-7">
                <span>Weighted field win rate</span>
                <span className="font-mono-data text-sm font-medium text-foreground">{percent(averageWin)}</span>
              </div>
            </section>
            <footer className="mt-6 flex flex-col justify-between gap-2 px-1 text-[11px] text-muted-foreground sm:flex-row sm:items-center">
              <span>Recent overall metagame · {currentGame?.gameName} / {currentFormat?.formatName}</span>
              <span>Chart shows archetypes above 2%; the rest are grouped into Other.</span>
            </footer>
          </>
        )}
      </main>
    </div>
  );
}

function ArchetypeCard({ row }: { row: { name: string; archetypePlayed: string; metagamePercent: number; winPercent: number; color: string } }) {
  return (
    <div className="flex min-h-[68px] items-center gap-3 rounded-2xl border border-border/80 bg-background/70 px-3 py-2.5 sm:px-3.5" data-testid={`card-chart-${row.name.toLowerCase().replace(/[^a-z0-9]+/g, '-')}`}>
      <span className="h-9 w-1.5 shrink-0 rounded-full" style={{ backgroundColor: row.color }} />
      <div className="min-w-0 flex-1">
        <p className="truncate text-xs font-extrabold sm:text-sm" title={row.name}>{row.name}</p>
        <p className="mt-1 text-[10px] text-muted-foreground sm:text-[11px]">
          <span className="font-mono-data">{percent(row.metagamePercent)}</span> of field
        </p>
      </div>
      <div className="shrink-0 text-right">
        <p className="font-mono-data text-sm font-medium sm:text-base">{percent(row.winPercent)}</p>
        <p className="text-[9px] font-extrabold uppercase tracking-[.12em] text-muted-foreground">Win rate</p>
      </div>
    </div>
  );
}

function Router() {
  return (
    // Keep a shared shell (sidebar, navbar) outside the boundary so it
    // survives a page crash.
    <RoutedErrorBoundary>
      <Switch>
        <Route path="/" component={Home} />
        <Route component={NotFound} />
      </Switch>
    </RoutedErrorBoundary>
  );
}

function RoutedErrorBoundary({ children }: { children: ReactNode }) {
  const [location] = useLocation();
  return <ErrorBoundary resetKey={location}>{children}</ErrorBoundary>;
}

function App() {
  return (
    <QueryClientProvider client={queryClient}>
      <TooltipProvider>
        <WouterRouter base={import.meta.env.BASE_URL.replace(/\/$/, '')}>
          <Router />
        </WouterRouter>
        <Toaster />
      </TooltipProvider>
    </QueryClientProvider>
  );
}

export default App;
