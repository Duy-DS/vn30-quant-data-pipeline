import { useEffect, useRef, useState } from "react";

import {
  ApiRequestError,
  fetchPortfolioOptimization,
  getCovariance,
  getHealth,
  getMeta,
  getOverview,
  getTickerDetail,
  listTickers,
} from "./api/client";
import { DashboardPage } from "./pages/DashboardPage";
import { PortfolioPage } from "./pages/PortfolioPage";
import type {
  CovarianceResponse,
  HealthResponse,
  MarkowitzOptimizationResponse,
  MetadataResponse,
  OverviewResponse,
  StrategyKey,
  TickerDetailResponse,
  TickerListItem,
} from "./types/api";

function buildErrorMessage(error: unknown, fallback: string): string {
  if (error instanceof ApiRequestError) {
    if (error.status === 503) {
      return "Backend chưa sẵn sàng phục vụ dữ liệu export. Hãy kiểm tra bước export rồi thử lại.";
    }

    if (error.status === 404) {
      return "Backend không tìm thấy dữ liệu tương ứng với yêu cầu hiện tại.";
    }

    if (error.detail) {
      return `${fallback} (${error.detail})`;
    }

    return `${fallback} (HTTP ${error.status})`;
  }

  if (error instanceof Error && error.message.trim()) {
    return `${fallback} (${error.message})`;
  }

  return fallback;
}

function App() {
  const [overview, setOverview] = useState<OverviewResponse | null>(null);
  const [tickers, setTickers] = useState<TickerListItem[]>([]);
  const [selectedTicker, setSelectedTicker] = useState<string>("");
  const [tickerDetail, setTickerDetail] = useState<TickerDetailResponse | null>(null);
  const [covariance, setCovariance] = useState<CovarianceResponse | null>(null);
  const [health, setHealth] = useState<HealthResponse | null>(null);
  const [metadata, setMetadata] = useState<MetadataResponse | null>(null);
  const [initialError, setInitialError] = useState<string | null>(null);
  const [tickerError, setTickerError] = useState<string | null>(null);
  const [covarianceError, setCovarianceError] = useState<string | null>(null);
  const [provenanceError, setProvenanceError] = useState<string | null>(null);
  const [initialLoading, setInitialLoading] = useState<boolean>(true);
  const [tickerLoading, setTickerLoading] = useState<boolean>(false);
  const [covarianceLoading, setCovarianceLoading] = useState<boolean>(true);
  const [provenanceLoading, setProvenanceLoading] = useState<boolean>(true);
  const [activeTab, setActiveTab] = useState<"dashboard" | "portfolio">("dashboard");
  const [selectedStrategy, setSelectedStrategy] = useState<StrategyKey>("max_sharpe");
  const [portfolio, setPortfolio] = useState<MarkowitzOptimizationResponse | null>(null);
  const [portfolioLoading, setPortfolioLoading] = useState<boolean>(true);
  const [portfolioError, setPortfolioError] = useState<string | null>(null);

  const initialRequestRef = useRef(0);
  const tickerRequestRef = useRef(0);
  const covarianceRequestRef = useRef(0);
  const provenanceRequestRef = useRef(0);
  const portfolioRequestRef = useRef(0);

  async function loadInitialData(): Promise<void> {
    const requestId = initialRequestRef.current + 1;
    initialRequestRef.current = requestId;

    setInitialLoading(true);
    setInitialError(null);

    try {
      const [overviewResponse, tickersResponse] = await Promise.all([getOverview(), listTickers()]);
      if (requestId !== initialRequestRef.current) {
        return;
      }

      setOverview(overviewResponse);
      setTickers(tickersResponse);
      setSelectedTicker((currentTicker) => {
        if (currentTicker && tickersResponse.some((item) => item.ticker === currentTicker)) {
          return currentTicker;
        }

        return tickersResponse[0]?.ticker ?? "";
      });
    } catch (requestError) {
      if (requestId !== initialRequestRef.current) {
        return;
      }

      setOverview(null);
      setTickers([]);
      setSelectedTicker("");
      setTickerDetail(null);
      setInitialError(
        buildErrorMessage(
          requestError,
          "Không thể tải dữ liệu tổng quan từ backend. Hãy kiểm tra dịch vụ rồi thử lại.",
        ),
      );
    } finally {
      if (requestId === initialRequestRef.current) {
        setInitialLoading(false);
      }
    }
  }

  async function loadTickerData(ticker: string): Promise<void> {
    const requestId = tickerRequestRef.current + 1;
    tickerRequestRef.current = requestId;

    setTickerLoading(true);
    setTickerError(null);

    try {
      const detailResponse = await getTickerDetail(ticker);
      if (requestId !== tickerRequestRef.current) {
        return;
      }

      setTickerDetail(detailResponse);
    } catch (requestError) {
      if (requestId !== tickerRequestRef.current) {
        return;
      }

      setTickerError(
        buildErrorMessage(requestError, `Không thể tải chi tiết cho mã ${ticker}. Vui lòng thử lại.`),
      );
    } finally {
      if (requestId === tickerRequestRef.current) {
        setTickerLoading(false);
      }
    }
  }

  async function loadCovarianceData(): Promise<void> {
    const requestId = covarianceRequestRef.current + 1;
    covarianceRequestRef.current = requestId;

    setCovarianceLoading(true);
    setCovarianceError(null);

    try {
      const covarianceResponse = await getCovariance();
      if (requestId !== covarianceRequestRef.current) {
        return;
      }

      setCovariance(covarianceResponse);
    } catch (requestError) {
      if (requestId !== covarianceRequestRef.current) {
        return;
      }

      setCovariance(null);
      setCovarianceError(
        buildErrorMessage(
          requestError,
          "Không thể tải dữ liệu covariance để hiển thị tương quan. Vui lòng thử lại.",
        ),
      );
    } finally {
      if (requestId === covarianceRequestRef.current) {
        setCovarianceLoading(false);
      }
    }
  }

  async function loadProvenanceData(): Promise<void> {
    const requestId = provenanceRequestRef.current + 1;
    provenanceRequestRef.current = requestId;

    setProvenanceLoading(true);
    setProvenanceError(null);

    const [healthResult, metadataResult] = await Promise.allSettled([getHealth(), getMeta()]);
    if (requestId !== provenanceRequestRef.current) {
      return;
    }

    if (healthResult.status === "fulfilled") {
      setHealth(healthResult.value);
    } else {
      setHealth(null);
    }

    if (metadataResult.status === "fulfilled") {
      setMetadata(metadataResult.value);
    } else {
      setMetadata(null);
    }

    if (healthResult.status === "rejected" && metadataResult.status === "rejected") {
      setProvenanceError(
        buildErrorMessage(
          healthResult.reason,
          "Không thể xác nhận thông tin provenance của lần export hiện tại.",
        ),
      );
    } else if (healthResult.status === "rejected" || metadataResult.status === "rejected") {
      setProvenanceError(
        "Một phần thông tin provenance chưa tải được. Dữ liệu chính vẫn đang hiển thị bình thường.",
      );
    }

    setProvenanceLoading(false);
  }

  async function loadPortfolioData(strategy: StrategyKey): Promise<void> {
    const requestId = portfolioRequestRef.current + 1;
    portfolioRequestRef.current = requestId;

    setPortfolioLoading(true);
    setPortfolioError(null);

    try {
      const response = await fetchPortfolioOptimization(strategy);
      if (requestId !== portfolioRequestRef.current) {
        return;
      }
      setPortfolio(response);
    } catch (requestError) {
      if (requestId !== portfolioRequestRef.current) {
        return;
      }
      setPortfolioError(
        buildErrorMessage(
          requestError,
          "Không thể tải dữ liệu tối ưu hóa danh mục Markowitz từ backend.",
        ),
      );
    } finally {
      if (requestId === portfolioRequestRef.current) {
        setPortfolioLoading(false);
      }
    }
  }

  useEffect(() => {
    void loadInitialData();
    void loadCovarianceData();
    void loadProvenanceData();
  }, []);

  useEffect(() => {
    void loadPortfolioData(selectedStrategy);
  }, [selectedStrategy]);

  useEffect(() => {
    if (!selectedTicker) {
      setTickerDetail(null);
      setTickerError(null);
      setTickerLoading(false);
      return;
    }

    void loadTickerData(selectedTicker);
  }, [selectedTicker]);

  const selectedTickerItem = tickers.find((item) => item.ticker === selectedTicker) ?? null;

  return (
    <div className="top-nav-wrapper">
      <nav className="app-nav" aria-label="Điều hướng chính">
        <button
          type="button"
          className={`app-nav__tab ${activeTab === "dashboard" ? "app-nav__tab--active" : ""}`}
          onClick={() => setActiveTab("dashboard")}
        >
          Tổng quan Thị trường &amp; Chi tiết Mã
        </button>
        <button
          type="button"
          className={`app-nav__tab ${activeTab === "portfolio" ? "app-nav__tab--active" : ""}`}
          onClick={() => setActiveTab("portfolio")}
        >
          Tối ưu Danh mục Markowitz
        </button>
      </nav>

      {activeTab === "dashboard" ? (
        <DashboardPage
          overview={overview}
          tickers={tickers}
          selectedTicker={selectedTicker}
          selectedTickerItem={selectedTickerItem}
          onSelectTicker={setSelectedTicker}
          tickerDetail={tickerDetail}
          covariance={covariance}
          health={health}
          metadata={metadata}
          initialError={initialError}
          initialLoading={initialLoading}
          tickerError={tickerError}
          tickerLoading={tickerLoading}
          covarianceError={covarianceError}
          covarianceLoading={covarianceLoading}
          provenanceError={provenanceError}
          provenanceLoading={provenanceLoading}
          onRetryInitial={() => {
            void loadInitialData();
          }}
          onRetryTicker={() => {
            if (selectedTicker) {
              void loadTickerData(selectedTicker);
            }
          }}
          onRetryCovariance={() => {
            void loadCovarianceData();
          }}
          onRetryProvenance={() => {
            void loadProvenanceData();
          }}
        />
      ) : (
        <main className="app-shell">
          <PortfolioPage
            portfolio={portfolio}
            selectedStrategy={selectedStrategy}
            onSelectStrategy={setSelectedStrategy}
            loading={portfolioLoading}
            error={portfolioError}
            onRetry={() => {
              void loadPortfolioData(selectedStrategy);
            }}
          />
        </main>
      )}
    </div>
  );
}

export default App;
