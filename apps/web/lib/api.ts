import type {
  Alert,
  InstrumentDetail,
  MarketStatusResponse,
  PaperOrder,
  PaperPortfolio,
  ResearchOverview,
  SignalCard,
  SignalDetail,
  SignalFilters,
  UniverseResponse,
  Watchlist,
} from "@/lib/types";

const API_BASE_URL =
  process.env.NEXT_PUBLIC_API_BASE_URL ?? "http://localhost:8000/api/v1";

async function apiFetch<T>(path: string, init?: RequestInit): Promise<T> {
  const response = await fetch(`${API_BASE_URL}${path}`, {
    ...init,
    headers: {
      "Content-Type": "application/json",
      ...(init?.headers ?? {}),
    },
    cache: "no-store",
  });

  if (!response.ok) {
    throw new Error(`API ${response.status}: ${await response.text()}`);
  }

  return response.json() as Promise<T>;
}

function buildQuery(params: Record<string, string | undefined>) {
  const query = new URLSearchParams();
  Object.entries(params).forEach(([key, value]) => {
    if (value) {
      query.set(key, value);
    }
  });
  const search = query.toString();
  return search ? `?${search}` : "";
}

export function getMarketStatuses() {
  return apiFetch<MarketStatusResponse>("/markets/status");
}

export function getUniverse(market?: string, kind?: string, query?: string) {
  return apiFetch<UniverseResponse>(`/universe${buildQuery({ market, kind, query })}`);
}

export function getSignals(filters: SignalFilters = {}) {
  return apiFetch<SignalCard[]>(
    `/signals${buildQuery({
      market: filters.market,
      symbol: filters.symbol,
      horizon: filters.horizon,
      action: filters.action,
      risk_level: filters.risk_level,
    })}`,
  );
}

export function getSignalDetail(signalId: string) {
  return apiFetch<SignalDetail>(`/signals/${signalId}`);
}

export function getInstrument(symbol: string) {
  return apiFetch<InstrumentDetail>(`/instruments/${symbol}`);
}

export function getResearchOverview(market?: string) {
  return apiFetch<ResearchOverview>(
    `/research/overview${buildQuery({ market })}`,
  );
}

export function getWatchlists() {
  return apiFetch<Watchlist[]>("/watchlists");
}

export function createWatchlist(payload: {
  name: string;
  note: string;
  symbols: string[];
}) {
  return apiFetch<Watchlist>("/watchlists", {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

export function getAlerts() {
  return apiFetch<Alert[]>("/alerts");
}

export function createAlert(payload: {
  symbol: string;
  rule_type: "signal_change" | "price_breakout" | "risk_escalation";
  threshold: string;
}) {
  return apiFetch<Alert>("/alerts", {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

export function getPaperPortfolio() {
  return apiFetch<PaperPortfolio>("/paper-orders");
}

export function createPaperOrder(payload: {
  symbol: string;
  side: "buy" | "sell";
  quantity: number;
  note: string;
}) {
  return apiFetch<PaperOrder>("/paper-orders", {
    method: "POST",
    body: JSON.stringify(payload),
  });
}
