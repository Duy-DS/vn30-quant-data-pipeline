import { afterEach, describe, expect, it, vi } from "vitest";

import {
  ApiRequestError,
  fetchPortfolioOptimization,
  getCovariance,
  getHealth,
  getMeta,
  getOverview,
  getTickerDetail,
  listTickers,
} from "./client";

function mockJsonResponse(body: unknown, status = 200, statusText = "OK"): Response {
  return {
    ok: status >= 200 && status < 300,
    status,
    statusText,
    headers: new Headers({ "content-type": "application/json" }),
    json: async () => body,
    text: async () => JSON.stringify(body),
  } as Response;
}

describe("api client", () => {
  afterEach(() => {
    vi.unstubAllGlobals();
    vi.restoreAllMocks();
  });

  it("calls all VN30 endpoints with expected URLs and returns parsed JSON", async () => {
    const fetchMock = vi.fn(async (input: RequestInfo | URL) => {
      const url = String(input);
      if (url.endsWith("/health")) {
        return mockJsonResponse({ status: "ok", latest_data_date: "2025-11-28", generated_at: "2026-01-01", available_tickers: ["ACB"] });
      }
      if (url.endsWith("/api/v1/meta")) {
        return mockJsonResponse({ generated_at: "2026-01-01" });
      }
      if (url.endsWith("/api/v1/overview")) {
        return mockJsonResponse({ latest_snapshot: null, series: [] });
      }
      if (url.endsWith("/api/v1/tickers")) {
        return mockJsonResponse([]);
      }
      if (url.includes("/api/v1/tickers/")) {
        return mockJsonResponse({ ticker: "acb", date_range: { start: null, end: null }, monthly_summary: [], daily_returns: [] });
      }
      if (url.includes("/api/v1/covariance")) {
        return mockJsonResponse({ tickers: ["VCB", "FPT"], matrix: [[1, 0], [0, 1]] });
      }
      if (url.includes("/api/v1/portfolio/optimize")) {
        return mockJsonResponse({ selected_strategy: "min_volatility" });
      }
      return mockJsonResponse({}, 404, "Not Found");
    });

    vi.stubGlobal("fetch", fetchMock);

    const health = await getHealth();
    expect(health.status).toBe("ok");

    await getMeta();
    await getOverview();
    await listTickers();
    await getTickerDetail("acb");
    await getCovariance(["VCB", "FPT"]);
    await getCovariance();
    await fetchPortfolioOptimization("min_volatility");

    const calledUrls = fetchMock.mock.calls.map(([arg]) => String(arg));
    expect(calledUrls).toEqual([
      "http://localhost:8000/health",
      "http://localhost:8000/api/v1/meta",
      "http://localhost:8000/api/v1/overview",
      "http://localhost:8000/api/v1/tickers",
      "http://localhost:8000/api/v1/tickers/acb",
      "http://localhost:8000/api/v1/covariance?tickers=VCB,FPT",
      "http://localhost:8000/api/v1/covariance",
      "http://localhost:8000/api/v1/portfolio/optimize?strategy=min_volatility",
    ]);
  });

  it("maps FastAPI 404 and 503 JSON error responses into ApiRequestError", async () => {
    vi.stubGlobal(
      "fetch",
      vi.fn(async () =>
        mockJsonResponse({ detail: "Export file not found: data/api/metadata.json" }, 503, "Service Unavailable"),
      ),
    );

    await expect(getMeta()).rejects.toMatchObject({
      name: "ApiRequestError",
      status: 503,
      detail: "Export file not found: data/api/metadata.json",
    });

    vi.stubGlobal(
      "fetch",
      vi.fn(async () => mockJsonResponse({ detail: "Export file not found: ZZZ.json" }, 404, "Not Found")),
    );

    try {
      await getTickerDetail("ZZZ");
      expect.unreachable("Expected ApiRequestError");
    } catch (error) {
      expect(error).toBeInstanceOf(ApiRequestError);
      expect((error as ApiRequestError).status).toBe(404);
      expect((error as ApiRequestError).detail).toBe("Export file not found: ZZZ.json");
    }
  });

  it("handles non-JSON error bodies and rejected network calls gracefully", async () => {
    vi.stubGlobal(
      "fetch",
      vi.fn(async () => ({
        ok: false,
        status: 502,
        statusText: "Bad Gateway",
        headers: new Headers({ "content-type": "text/plain" }),
        text: async () => "Upstream gateway timeout",
      } as Response)),
    );

    await expect(getOverview()).rejects.toMatchObject({
      name: "ApiRequestError",
      status: 502,
      detail: "Upstream gateway timeout",
    });

    vi.stubGlobal(
      "fetch",
      vi.fn(async () => {
        throw new TypeError("Failed to fetch");
      }),
    );

    await expect(getHealth()).rejects.toThrow("Failed to fetch");
  });
});

