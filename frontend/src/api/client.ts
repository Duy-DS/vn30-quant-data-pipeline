import type {
  CovarianceResponse,
  HealthResponse,
  MarkowitzOptimizationResponse,
  MetadataResponse,
  OverviewResponse,
  StrategyKey,
  TickerDetailResponse,
  TickerListItem,
} from "../types/api";

const API_BASE_URL = import.meta.env.VITE_API_BASE_URL ?? "http://localhost:8000";

export class ApiRequestError extends Error {
  status: number;
  detail?: string;

  constructor(status: number, statusText: string, detail?: string) {
    super(detail ?? `API request failed: ${status} ${statusText}`);
    this.name = "ApiRequestError";
    this.status = status;
    this.detail = detail;
  }
}

async function buildRequestError(response: Response): Promise<ApiRequestError> {
  let detail: string | undefined;
  const contentType = response.headers.get("content-type") ?? "";

  try {
    if (contentType.includes("application/json")) {
      const payload = (await response.json()) as { detail?: unknown };
      if (typeof payload.detail === "string" && payload.detail.trim()) {
        detail = payload.detail;
      }
    } else {
      const text = await response.text();
      if (text.trim()) {
        detail = text.trim();
      }
    }
  } catch {
    detail = undefined;
  }

  return new ApiRequestError(response.status, response.statusText, detail);
}

async function requestJson<T>(path: string): Promise<T> {
  const response = await fetch(`${API_BASE_URL}${path}`);
  if (!response.ok) {
    throw await buildRequestError(response);
  }
  return (await response.json()) as T;
}

export function getHealth(): Promise<HealthResponse> {
  return requestJson<HealthResponse>("/health");
}

export function getMeta(): Promise<MetadataResponse> {
  return requestJson<MetadataResponse>("/api/v1/meta");
}

export function getOverview(): Promise<OverviewResponse> {
  return requestJson<OverviewResponse>("/api/v1/overview");
}

export function listTickers(): Promise<TickerListItem[]> {
  return requestJson<TickerListItem[]>("/api/v1/tickers");
}

export function getTickerDetail(ticker: string): Promise<TickerDetailResponse> {
  return requestJson<TickerDetailResponse>(`/api/v1/tickers/${ticker}`);
}

export function getCovariance(tickers?: string[]): Promise<CovarianceResponse> {
  const query = tickers && tickers.length ? `?tickers=${tickers.join(",")}` : "";
  return requestJson<CovarianceResponse>(`/api/v1/covariance${query}`);
}

export function fetchPortfolioOptimization(
  strategy: StrategyKey = "max_sharpe",
): Promise<MarkowitzOptimizationResponse> {
  return requestJson<MarkowitzOptimizationResponse>(`/api/v1/portfolio/optimize?strategy=${strategy}`);
}
