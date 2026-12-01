import {
  formatCount,
  formatDate,
  formatDateRange,
  formatDateTime,
  formatDecimal,
  formatMonthLabel,
  formatPercent,
  formatSignedDecimal,
  formatVolume,
} from "../formatters";
import type {
  CovarianceResponse,
  HealthResponse,
  MarketSnapshot,
  MetadataResponse,
  OverviewResponse,
  TickerDetailResponse,
  TickerListItem,
} from "../types/api";
import { TickerPage } from "./TickerPage";

type DashboardPageProps = {
  overview: OverviewResponse | null;
  tickers: TickerListItem[];
  selectedTicker: string;
  selectedTickerItem: TickerListItem | null;
  onSelectTicker: (ticker: string) => void;
  tickerDetail: TickerDetailResponse | null;
  covariance: CovarianceResponse | null;
  health: HealthResponse | null;
  metadata: MetadataResponse | null;
  initialError: string | null;
  initialLoading: boolean;
  tickerError: string | null;
  tickerLoading: boolean;
  covarianceError: string | null;
  covarianceLoading: boolean;
  provenanceError: string | null;
  provenanceLoading: boolean;
  onRetryInitial: () => void;
  onRetryTicker: () => void;
  onRetryCovariance: () => void;
  onRetryProvenance: () => void;
};

type NoticeProps = {
  title: string;
  description: string;
  tone?: "default" | "error";
  actionLabel?: string;
  onAction?: () => void;
};

type MetricCardProps = {
  label: string;
  value: string;
  hint: string;
  accent?: boolean;
};

type InsightCardProps = {
  label: string;
  value: string;
  detail: string;
};

type OverviewNarrative = {
  recentSeries: MarketSnapshot[];
  latest: MarketSnapshot | null;
  reference: MarketSnapshot | null;
  sevenSessionPriceDelta: number | null;
  recentAverageVolume: number | null;
  recentAverageReturn: number | null;
  minClose: number | null;
  maxClose: number | null;
};

function Notice({ title, description, tone = "default", actionLabel, onAction }: NoticeProps) {
  return (
    <div className={`notice ${tone === "error" ? "notice--error" : ""}`}>
      <div>
        <h3>{title}</h3>
        <p>{description}</p>
      </div>
      {actionLabel && onAction ? (
        <button type="button" className="action-button" onClick={onAction}>
          {actionLabel}
        </button>
      ) : null}
    </div>
  );
}

function MetricCard({ label, value, hint, accent = false }: MetricCardProps) {
  return (
    <article className={`metric-card ${accent ? "metric-card--accent" : ""}`}>
      <span className="metric-card__label">{label}</span>
      <strong className="metric-card__value">{value}</strong>
      <span className="metric-card__hint">{hint}</span>
    </article>
  );
}

function InsightCard({ label, value, detail }: InsightCardProps) {
  return (
    <article className="insight-card">
      <span className="insight-card__label">{label}</span>
      <strong className="insight-card__value">{value}</strong>
      <p>{detail}</p>
    </article>
  );
}

function MetricSkeletonGrid() {
  return (
    <div className="metric-grid">
      {Array.from({ length: 5 }).map((_, index) => (
        <article key={index} className="metric-card">
          <div className="skeleton skeleton--label" />
          <div className="skeleton skeleton--value" />
          <div className="skeleton skeleton--text" />
        </article>
      ))}
    </div>
  );
}

function buildOverviewNarrative(series: MarketSnapshot[]): OverviewNarrative {
  if (series.length === 0) {
    return {
      recentSeries: [],
      latest: null,
      reference: null,
      sevenSessionPriceDelta: null,
      recentAverageVolume: null,
      recentAverageReturn: null,
      minClose: null,
      maxClose: null,
    };
  }

  const recentSeries = series.slice(-30);
  const latest = recentSeries[recentSeries.length - 1] ?? null;
  const referenceIndex = recentSeries.length >= 8 ? recentSeries.length - 8 : 0;
  const reference = recentSeries[referenceIndex] ?? null;
  const minClose = recentSeries.reduce(
    (currentMin, point) => Math.min(currentMin, point.avg_close_price),
    recentSeries[0].avg_close_price,
  );
  const maxClose = recentSeries.reduce(
    (currentMax, point) => Math.max(currentMax, point.avg_close_price),
    recentSeries[0].avg_close_price,
  );
  const recentAverageVolume =
    recentSeries.reduce((sum, point) => sum + point.total_volume, 0) / recentSeries.length;
  const recentAverageReturn =
    recentSeries.reduce((sum, point) => sum + point.avg_daily_return, 0) / recentSeries.length;

  return {
    recentSeries,
    latest,
    reference,
    sevenSessionPriceDelta:
      latest && reference ? latest.avg_close_price - reference.avg_close_price : null,
    recentAverageVolume,
    recentAverageReturn,
    minClose,
    maxClose,
  };
}

function Sparkline({ series }: { series: MarketSnapshot[] }) {
  if (series.length < 2) {
    return (
      <div className="sparkline-empty">
        Chuỗi overview hiện chưa đủ dài để dựng xu hướng gần đây.
      </div>
    );
  }

  const width = 520;
  const height = 176;
  const padding = 12;
  const closes = series.map((point) => point.avg_close_price);
  const minClose = Math.min(...closes);
  const maxClose = Math.max(...closes);
  const range = maxClose - minClose || 1;

  const points = series
    .map((point, index) => {
      const x = padding + (index / (series.length - 1)) * (width - padding * 2);
      const y = height - padding - ((point.avg_close_price - minClose) / range) * (height - padding * 2);
      return `${x},${y}`;
    })
    .join(" ");

  const areaPoints = `${padding},${height - padding} ${points} ${width - padding},${height - padding}`;

  return (
    <div className="sparkline-panel">
      <svg viewBox={`0 0 ${width} ${height}`} className="sparkline" role="img" aria-label="Xu hướng 30 phiên gần nhất">
        <defs>
          <linearGradient id="sparkline-fill" x1="0" x2="0" y1="0" y2="1">
            <stop offset="0%" stopColor="rgba(15, 118, 110, 0.34)" />
            <stop offset="100%" stopColor="rgba(15, 118, 110, 0.02)" />
          </linearGradient>
        </defs>
        <polygon points={areaPoints} fill="url(#sparkline-fill)" />
        <polyline points={points} fill="none" stroke="#0f766e" strokeWidth="4" strokeLinejoin="round" strokeLinecap="round" />
      </svg>
      <div className="sparkline-axis">
        <span>{formatDate(series[0]?.time ?? null)}</span>
        <span>{formatDate(series[series.length - 1]?.time ?? null)}</span>
      </div>
    </div>
  );
}

export function DashboardPage({
  overview,
  tickers,
  selectedTicker,
  selectedTickerItem,
  onSelectTicker,
  tickerDetail,
  covariance,
  health,
  metadata,
  initialError,
  initialLoading,
  tickerError,
  tickerLoading,
  covarianceError,
  covarianceLoading,
  provenanceError,
  provenanceLoading,
  onRetryInitial,
  onRetryTicker,
  onRetryCovariance,
  onRetryProvenance,
}: DashboardPageProps) {
  const latestSnapshot = overview?.latest_snapshot ?? null;
  const hasInitialData = overview !== null || tickers.length > 0;
  const narrative = buildOverviewNarrative(overview?.series ?? []);
  const dataLatestDate = metadata?.latest_data_date ?? health?.latest_data_date ?? latestSnapshot?.time ?? null;
  const generatedAt = metadata?.generated_at ?? health?.generated_at ?? null;
  const tickerCount = metadata?.totals.ticker_count ?? health?.available_tickers.length ?? tickers.length;
  const backendStatusLabel = health?.status === "ok" ? "Backend sẵn sàng" : provenanceLoading ? "Đang xác nhận runtime" : "Chưa xác nhận đầy đủ";
  const provenanceToneClass =
    health?.status === "ok" ? "status-pill status-pill--ok" : provenanceLoading ? "status-pill status-pill--neutral" : "status-pill status-pill--warning";

  return (
    <main className="app-shell">
      <section className="hero">
        <div className="panel hero__copy">
          <div className="hero__copy-block">
            <span className="eyebrow">VN30 Dashboard</span>
            <h1>Sẵn sàng cho phần demo dữ liệu thị trường theo thời gian thực</h1>
            <p>
              Ứng dụng đang trình bày lại dữ liệu thật đã export từ Gold sang API, giúp người xem đi từ toàn cảnh thị trường
              đến từng mã và mối quan hệ covariance mà không phải đọc JSON thô.
            </p>
          </div>

          <div className="hero-summary">
            <div className="hero-summary__item">
              <span>Nguồn dữ liệu đang dùng</span>
              <strong>{metadata?.source_gold_root ? "Gold HDFS -> data/api -> backend" : "Backend API đã sẵn sàng"}</strong>
            </div>
            <div className="hero-summary__item">
              <span>Khoảng dữ liệu bao phủ</span>
              <strong>{formatDateRange(metadata?.date_range.start ?? null, metadata?.date_range.end ?? null)}</strong>
            </div>
          </div>
        </div>

        <div className="panel panel--accent hero__meta">
          <span className={provenanceToneClass}>{backendStatusLabel}</span>

          <div className="hero-meta-grid">
            <article className="hero-meta-card">
              <span>Ngày dữ liệu mới nhất</span>
              <strong>{formatDate(dataLatestDate)}</strong>
            </article>
            <article className="hero-meta-card">
              <span>Thời điểm export</span>
              <strong>{formatDateTime(generatedAt)}</strong>
            </article>
            <article className="hero-meta-card">
              <span>Số mã khả dụng</span>
              <strong>{formatCount(tickerCount)}</strong>
            </article>
            <article className="hero-meta-card">
              <span>Điểm overview</span>
              <strong>{formatCount(metadata?.totals.market_points ?? overview?.series.length ?? 0)}</strong>
            </article>
          </div>

          <div className="tag-row tag-row--light">
            <span className="tag tag--light">Tổng điểm daily return: {formatCount(metadata?.totals.daily_return_points ?? null)}</span>
            <span className="tag tag--light">Tổng điểm monthly: {formatCount(metadata?.totals.ticker_monthly_points ?? null)}</span>
          </div>

          <p className="provenance-note">
            Đây là phần xác nhận runtime phục vụ demo. Frontend chỉ đọc backend API, còn backend đang phục vụ dữ liệu đã materialize
            trong <code>data/api</code>.
          </p>
        </div>
      </section>

      {provenanceError ? (
        <Notice
          title="Thông tin provenance chưa đầy đủ"
          description={provenanceError}
          actionLabel="Xác nhận lại"
          onAction={onRetryProvenance}
        />
      ) : null}

      {initialError && !hasInitialData ? (
        <Notice
          tone="error"
          title="Không thể tải dữ liệu đầu trang"
          description={initialError}
          actionLabel="Tải lại"
          onAction={onRetryInitial}
        />
      ) : null}

      <section className="panel">
        <div className="section-header">
          <div>
            <span className="section-kicker">Overview</span>
            <h2>Toàn cảnh thị trường để mở đầu buổi demo</h2>
          </div>
          <p className="section-description">
            Vùng này không chỉ hiển thị snapshot mới nhất mà còn kể lại nhịp dịch chuyển gần đây của toàn bộ rổ dữ liệu để người
            xem nắm được xu hướng trước khi đi sâu vào từng mã.
          </p>
        </div>

        {initialLoading && !overview ? (
          <MetricSkeletonGrid />
        ) : latestSnapshot ? (
          <>
            <div className="metric-grid">
              <MetricCard
                accent
                label="Ngày dữ liệu mới nhất"
                value={formatDate(latestSnapshot.time)}
                hint={`${formatCount(overview?.series.length ?? 0)} điểm trong chuỗi tổng quan`}
              />
              <MetricCard
                label="Giá đóng cửa trung bình"
                value={formatDecimal(latestSnapshot.avg_close_price)}
                hint="Tính trên toàn bộ mã có dữ liệu ở ngày mới nhất"
              />
              <MetricCard
                label="Tổng khối lượng"
                value={formatVolume(latestSnapshot.total_volume)}
                hint="Tổng volume giao dịch của phiên mới nhất"
              />
              <MetricCard
                label="Lợi suất trung bình"
                value={formatPercent(latestSnapshot.avg_daily_return)}
                hint="Biến động bình quân của toàn thị trường trong ngày"
              />
              <MetricCard
                label="Số mã có dữ liệu"
                value={formatCount(latestSnapshot.ticker_count)}
                hint={`Danh sách ticker hiện sẵn sàng: ${formatCount(tickers.length)} mã`}
              />
            </div>

            <div className="overview-grid">
              <section className="subpanel trend-panel">
                <div className="subpanel__header">
                  <div>
                    <h3>Xu hướng 30 phiên gần nhất</h3>
                    <span>Nhìn nhanh phần diễn biến để mở màn phần trình bày</span>
                  </div>
                  <span>{formatDateRange(narrative.recentSeries[0]?.time ?? null, narrative.latest?.time ?? null)}</span>
                </div>

                <Sparkline series={narrative.recentSeries} />
              </section>

              <section className="insight-grid">
                <InsightCard
                  label="Biến động 7 phiên"
                  value={formatSignedDecimal(narrative.sevenSessionPriceDelta)}
                  detail={
                    narrative.sevenSessionPriceDelta === null
                      ? "Chuỗi dữ liệu chưa đủ dài để so với 7 phiên trước."
                      : `So với ${formatDate(narrative.reference?.time ?? null)}, giá đóng cửa bình quân đã dịch chuyển ${formatSignedDecimal(
                          narrative.sevenSessionPriceDelta,
                        )}.`
                  }
                />
                <InsightCard
                  label="Biên độ 30 phiên"
                  value={
                    narrative.minClose === null || narrative.maxClose === null
                      ? "Chưa có"
                      : `${formatDecimal(narrative.minClose)} - ${formatDecimal(narrative.maxClose)}`
                  }
                  detail="Khoảng dao động giá đóng cửa trung bình trong cửa sổ overview gần nhất."
                />
                <InsightCard
                  label="Lợi suất bình quân gần đây"
                  value={formatPercent(narrative.recentAverageReturn)}
                  detail={`Khối lượng giao dịch bình quân mỗi phiên đạt ${formatVolume(narrative.recentAverageVolume)}.`}
                />
              </section>
            </div>

            {initialError && hasInitialData ? (
              <div className="inline-message">
                <span>Dữ liệu gần nhất vẫn đang hiển thị. Có thể thử tải lại để đồng bộ phiên mới.</span>
                <button type="button" className="inline-button" onClick={onRetryInitial}>
                  Thử tải lại
                </button>
              </div>
            ) : null}
          </>
        ) : (
          <Notice
            title="Chưa có dữ liệu overview"
            description="Backend chưa trả về snapshot thị trường. Hãy kiểm tra bước export hoặc thử tải lại để lấy chuỗi tổng quan."
            actionLabel="Tải lại"
            onAction={onRetryInitial}
          />
        )}
      </section>

      <section className="panel">
        <div className="section-header">
          <div>
            <span className="section-kicker">Ticker</span>
            <h2>Chọn mã để chuyển sang phần giải thích chi tiết</h2>
          </div>
          <p className="section-description">
            Khi đổi mã, giao diện giữ shell ổn định và chỉ cập nhật những phần cần thiết để buổi demo không bị đứt mạch.
          </p>
        </div>

        {initialLoading && tickers.length === 0 ? (
          <div className="control-panel control-panel--loading">
            <div className="skeleton skeleton--field" />
            <div className="tag-row">
              <div className="skeleton skeleton--tag" />
              <div className="skeleton skeleton--tag" />
              <div className="skeleton skeleton--tag" />
            </div>
          </div>
        ) : tickers.length > 0 ? (
          <div className="control-panel">
            <label className="field">
              <span className="field__label">Mã cổ phiếu</span>
              <select
                className="select-field"
                value={selectedTicker}
                onChange={(event) => onSelectTicker(event.target.value)}
                disabled={initialLoading || tickerLoading}
              >
                {tickers.map((item) => (
                  <option key={item.ticker} value={item.ticker}>
                    {item.ticker}
                  </option>
                ))}
              </select>
              <span className="field__hint">
                {tickerLoading
                  ? `Đang cập nhật chi tiết và insight covariance cho mã ${selectedTicker}.`
                  : `Sẵn sàng trình bày dữ liệu chi tiết cho mã ${selectedTicker || "đang chọn"}.`}
              </span>
            </label>

            <div className="tag-row">
              <span className="tag">Cập nhật tháng: {formatMonthLabel(selectedTickerItem?.latest_month ?? null)}</span>
              <span className="tag">
                Khoảng dữ liệu:{" "}
                {formatDateRange(selectedTickerItem?.date_range.start ?? null, selectedTickerItem?.date_range.end ?? null)}
              </span>
              <span className="tag">
                Tổng hợp tháng: {formatCount(selectedTickerItem?.points.monthly_summary ?? 0)} mốc
              </span>
              <span className="tag">Lợi suất ngày: {formatCount(selectedTickerItem?.points.daily_returns ?? 0)} phiên</span>
            </div>
          </div>
        ) : (
          <Notice
            title="Danh sách ticker đang trống"
            description="Chưa có ticker khả dụng để hiển thị. Kiểm tra lại export của `data/api/tickers/list.json` rồi thử tải lại."
            actionLabel="Tải lại"
            onAction={onRetryInitial}
          />
        )}
      </section>

      <TickerPage
        selectedTicker={selectedTicker}
        detail={tickerDetail}
        detailLoading={tickerLoading}
        detailError={tickerError}
        covariance={covariance}
        covarianceLoading={covarianceLoading}
        covarianceError={covarianceError}
        onRetryDetail={onRetryTicker}
        onRetryCovariance={onRetryCovariance}
      />
    </main>
  );
}
