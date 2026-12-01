import { formatDateTime, formatDecimal, formatPercent } from "../formatters";
import type {
  AssetSummary,
  BacktestPoint,
  FrontierPoint,
  MarkowitzOptimizationResponse,
  PortfolioStrategySummary,
  StrategyKey,
} from "../types/api";

type PortfolioPageProps = {
  portfolio: MarkowitzOptimizationResponse | null;
  selectedStrategy: StrategyKey;
  onSelectStrategy: (strategy: StrategyKey) => void;
  loading: boolean;
  error: string | null;
  onRetry: () => void;
};

const CLUSTER_COLORS = ["#0f766e", "#b45309", "#1d4ed8", "#7c3aed", "#be123c"];

function getClusterColor(clusterId: number): string {
  return CLUSTER_COLORS[(clusterId - 1) % CLUSTER_COLORS.length] ?? "#0f766e";
}

function EfficientFrontierChart({
  frontier,
  assets,
  strategies,
  selectedStrategy,
}: {
  frontier: FrontierPoint[];
  assets: AssetSummary[];
  strategies: Record<StrategyKey, PortfolioStrategySummary>;
  selectedStrategy: StrategyKey;
}) {
  const width = 680;
  const height = 320;
  const padLeft = 58;
  const padRight = 24;
  const padTop = 20;
  const padBottom = 42;

  const allVols = [
    ...frontier.map((p) => p.volatility),
    ...assets.map((a) => a.annual_volatility),
    strategies.max_sharpe.volatility,
    strategies.min_volatility.volatility,
    strategies.equal_weight.volatility,
  ];
  const allRets = [
    ...frontier.map((p) => p.expected_return),
    ...assets.map((a) => a.annual_return),
    strategies.max_sharpe.expected_return,
    strategies.min_volatility.expected_return,
    strategies.equal_weight.expected_return,
  ];

  const minVol = Math.max(0, Math.min(...allVols) * 0.9);
  const maxVol = Math.max(...allVols) * 1.08;
  const minRet = Math.min(...allRets) * 1.05 - 0.02;
  const maxRet = Math.max(...allRets) * 1.08 + 0.02;

  const scaleX = (vol: number) =>
    padLeft + ((vol - minVol) / Math.max(maxVol - minVol, 1e-6)) * (width - padLeft - padRight);
  const scaleY = (ret: number) =>
    height - padBottom - ((ret - minRet) / Math.max(maxRet - minRet, 1e-6)) * (height - padTop - padBottom);

  const sortedFrontier = [...frontier].sort((a, b) => a.expected_return - b.expected_return);
  const pathData = sortedFrontier
    .map((point, idx) => `${idx === 0 ? "M" : "L"}${scaleX(point.volatility).toFixed(1)},${scaleY(point.expected_return).toFixed(1)}`)
    .join(" ");

  const strategyMarkers: Array<{ key: StrategyKey; color: string; shortLabel: string }> = [
    { key: "max_sharpe", color: "#0f766e", shortLabel: "Max Sharpe" },
    { key: "min_volatility", color: "#1d4ed8", shortLabel: "Min Vol" },
    { key: "equal_weight", color: "#b45309", shortLabel: "Equal Weight" },
  ];

  const yTicks = 4;
  const xTicks = 4;

  return (
    <div className="chart-frame">
      <svg viewBox={`0 0 ${width} ${height}`} className="svg-chart" role="img" aria-label="Đường biên hiệu quả Markowitz">
        {Array.from({ length: yTicks + 1 }).map((_, idx) => {
          const val = minRet + ((maxRet - minRet) * idx) / yTicks;
          const y = scaleY(val);
          return (
            <g key={`y-${idx}`}>
              <line x1={padLeft} y1={y} x2={width - padRight} y2={y} stroke="rgba(24,32,46,0.08)" strokeDasharray="4 4" />
              <text x={padLeft - 8} y={y + 4} textAnchor="end" fontSize="11" fill="#5f6875">
                {(val * 100).toFixed(1)}%
              </text>
            </g>
          );
        })}
        {Array.from({ length: xTicks + 1 }).map((_, idx) => {
          const val = minVol + ((maxVol - minVol) * idx) / xTicks;
          const x = scaleX(val);
          return (
            <g key={`x-${idx}`}>
              <line x1={x} y1={padTop} x2={x} y2={height - padBottom} stroke="rgba(24,32,46,0.08)" strokeDasharray="4 4" />
              <text x={x} y={height - padBottom + 18} textAnchor="middle" fontSize="11" fill="#5f6875">
                {(val * 100).toFixed(1)}%
              </text>
            </g>
          );
        })}

        <text x={width / 2} y={height - 6} textAnchor="middle" fontSize="11" fill="#5f6875">
          Độ biến động kỳ vọng / năm (σ)
        </text>

        {pathData ? <path d={pathData} fill="none" stroke="#0f766e" strokeWidth="2.5" /> : null}

        {assets.map((asset) => (
          <g key={asset.ticker}>
            <circle
              cx={scaleX(asset.annual_volatility)}
              cy={scaleY(asset.annual_return)}
              r="4.2"
              fill={getClusterColor(asset.cluster_id)}
              fillOpacity="0.65"
            >
              <title>
                {asset.ticker} ({asset.cluster_label}) — Lợi suất: {formatPercent(asset.annual_return)}, Rủi ro:{" "}
                {formatPercent(asset.annual_volatility)}
              </title>
            </circle>
          </g>
        ))}

        {strategyMarkers.map(({ key, color, shortLabel }) => {
          const strat = strategies[key];
          const cx = scaleX(strat.volatility);
          const cy = scaleY(strat.expected_return);
          const isSelected = key === selectedStrategy;
          return (
            <g key={key}>
              <circle
                cx={cx}
                cy={cy}
                r={isSelected ? 8.5 : 6.5}
                fill={color}
                stroke="#ffffff"
                strokeWidth="2.2"
              />
              <text x={cx + 10} y={cy - 6} fontSize="11" fontWeight="700" fill={color}>
                {shortLabel}
              </text>
            </g>
          );
        })}
      </svg>
      <div className="chart-legend">
        <span className="legend-item">
          <i className="legend-dot" style={{ background: "#0f766e" }} /> Max Sharpe
        </span>
        <span className="legend-item">
          <i className="legend-dot" style={{ background: "#1d4ed8" }} /> Min Volatility
        </span>
        <span className="legend-item">
          <i className="legend-dot" style={{ background: "#b45309" }} /> Equal Weight (VN30)
        </span>
        <span className="legend-item legend-item--muted">• Chấm nhỏ: 30 mã VN30 theo màu cụm tương quan</span>
      </div>
    </div>
  );
}

function BacktestGrowthChart({ series }: { series: BacktestPoint[] }) {
  if (!series.length) {
    return null;
  }

  const width = 680;
  const height = 280;
  const padLeft = 58;
  const padRight = 24;
  const padTop = 20;
  const padBottom = 38;

  const step = Math.max(1, Math.floor(series.length / 240));
  const sampled = series.filter((_, idx) => idx % step === 0 || idx === series.length - 1);

  const allVals = sampled.flatMap((p) => [p.max_sharpe, p.min_volatility, p.equal_weight]);
  const minVal = Math.min(...allVals) * 0.96;
  const maxVal = Math.max(...allVals) * 1.04;

  const scaleX = (idx: number) =>
    padLeft + (idx / Math.max(sampled.length - 1, 1)) * (width - padLeft - padRight);
  const scaleY = (val: number) =>
    height - padBottom - ((val - minVal) / Math.max(maxVal - minVal, 1e-6)) * (height - padTop - padBottom);

  const buildPath = (picker: (p: BacktestPoint) => number) =>
    sampled
      .map((p, idx) => `${idx === 0 ? "M" : "L"}${scaleX(idx).toFixed(1)},${scaleY(picker(p)).toFixed(1)}`)
      .join(" ");

  const latest = sampled[sampled.length - 1];

  return (
    <div className="chart-frame">
      <svg viewBox={`0 0 ${width} ${height}`} className="svg-chart" role="img" aria-label="Tăng trưởng tích lũy Backtest">
        {[0, 0.25, 0.5, 0.75, 1].map((ratio, idx) => {
          const val = minVal + (maxVal - minVal) * ratio;
          const y = scaleY(val);
          return (
            <g key={idx}>
              <line x1={padLeft} y1={y} x2={width - padRight} y2={y} stroke="rgba(24,32,46,0.08)" strokeDasharray="4 4" />
              <text x={padLeft - 8} y={y + 4} textAnchor="end" fontSize="11" fill="#5f6875">
                {val.toFixed(0)}
              </text>
            </g>
          );
        })}

        <path d={buildPath((p) => p.equal_weight)} fill="none" stroke="#b45309" strokeWidth="2" strokeDasharray="5 3" />
        <path d={buildPath((p) => p.min_volatility)} fill="none" stroke="#1d4ed8" strokeWidth="2" />
        <path d={buildPath((p) => p.max_sharpe)} fill="none" stroke="#0f766e" strokeWidth="2.5" />

        <text x={padLeft} y={height - 10} fontSize="11" fill="#5f6875">
          {sampled[0]?.time}
        </text>
        <text x={width - padRight} y={height - 10} textAnchor="end" fontSize="11" fill="#5f6875">
          {latest?.time}
        </text>
      </svg>
      <div className="chart-legend">
        <span className="legend-item">
          <i className="legend-dot" style={{ background: "#0f766e" }} /> Max Sharpe ({formatDecimal(latest?.max_sharpe)})
        </span>
        <span className="legend-item">
          <i className="legend-dot" style={{ background: "#1d4ed8" }} /> Min Volatility ({formatDecimal(latest?.min_volatility)})
        </span>
        <span className="legend-item">
          <i className="legend-dot" style={{ background: "#b45309" }} /> Equal Weight ({formatDecimal(latest?.equal_weight)})
        </span>
      </div>
    </div>
  );
}

export function PortfolioPage({
  portfolio,
  selectedStrategy,
  onSelectStrategy,
  loading,
  error,
  onRetry,
}: PortfolioPageProps) {
  if (loading && !portfolio) {
    return (
      <section className="panel">
        <div className="section-header">
          <div>
            <p className="eyebrow">Markowitz Portfolio Optimization</p>
            <h2>Đang tải dữ liệu tối ưu danh mục VN30...</h2>
          </div>
        </div>
      </section>
    );
  }

  if (error && !portfolio) {
    return (
      <section className="panel">
        <div className="notice notice--error">
          <div>
            <h3>Chưa tải được dữ liệu Markowitz</h3>
            <p>{error}</p>
          </div>
          <button type="button" className="action-button" onClick={onRetry}>
            Thử lại
          </button>
        </div>
      </section>
    );
  }

  if (!portfolio) {
    return null;
  }

  const activeStrategy = portfolio.strategies[selectedStrategy] ?? portfolio.highlighted_strategy;
  const nonZeroAllocations = activeStrategy.allocations.filter((item) => item.weight > 0.0005);

  const strategyOptions: Array<{ key: StrategyKey; title: string; subtitle: string }> = [
    { key: "max_sharpe", title: "Max Sharpe Ratio", subtitle: "Tối đa lợi suất / rủi ro" },
    { key: "min_volatility", title: "Min Volatility", subtitle: "Phòng thủ biến động thấp" },
    { key: "equal_weight", title: "Equal Weight", subtitle: "Phân bổ đều 30 mã VN30" },
  ];

  return (
    <div className="portfolio-stack">
      <section className="panel">
        <div className="section-header">
          <div>
            <p className="eyebrow">Modern Portfolio Theory &amp; Correlation Clustering</p>
            <h2>Tối ưu hóa Danh mục Đầu tư Markowitz (VN30)</h2>
          </div>
          <div className="strategy-pills" role="tablist" aria-label="Chọn chiến lược danh mục">
            {strategyOptions.map((opt) => (
              <button
                key={opt.key}
                type="button"
                role="tab"
                aria-selected={selectedStrategy === opt.key}
                className={`strategy-pill ${selectedStrategy === opt.key ? "strategy-pill--active" : ""}`}
                onClick={() => onSelectStrategy(opt.key)}
              >
                <strong>{opt.title}</strong>
                <span>{opt.subtitle}</span>
              </button>
            ))}
          </div>
        </div>

        <div className="metric-grid">
          <article className="metric-card metric-card--accent">
            <span className="metric-card__label">Lợi suất kỳ vọng / năm</span>
            <strong className="metric-card__value">{formatPercent(activeStrategy.expected_return)}</strong>
            <span className="metric-card__hint">Năm hóa {portfolio.trading_days_per_year} phiên</span>
          </article>
          <article className="metric-card">
            <span className="metric-card__label">Độ biến động / năm (σ)</span>
            <strong className="metric-card__value">{formatPercent(activeStrategy.volatility)}</strong>
            <span className="metric-card__hint">Trần tỷ trọng {formatPercent(portfolio.max_weight_cap)}/mã</span>
          </article>
          <article className="metric-card">
            <span className="metric-card__label">Hệ số Sharpe</span>
            <strong className="metric-card__value">{formatDecimal(activeStrategy.sharpe_ratio)}</strong>
            <span className="metric-card__hint">Lãi suất phi rủi ro {formatPercent(portfolio.risk_free_rate)}</span>
          </article>
          <article className="metric-card">
            <span className="metric-card__label">Số mã được chọn (&gt; 0.5%)</span>
            <strong className="metric-card__value">
              {activeStrategy.active_positions} / {portfolio.ticker_count}
            </strong>
            <span className="metric-card__hint">Cập nhật: {formatDateTime(portfolio.generated_at)}</span>
          </article>
        </div>
      </section>

      <div className="portfolio-grid">
        <section className="panel">
          <div className="section-header">
            <div>
              <p className="eyebrow">Efficient Frontier</p>
              <h3>Đường biên Hiệu quả &amp; 30 Mã VN30</h3>
            </div>
          </div>
          <EfficientFrontierChart
            frontier={portfolio.efficient_frontier}
            assets={portfolio.assets}
            strategies={portfolio.strategies}
            selectedStrategy={selectedStrategy}
          />
        </section>

        <section className="panel">
          <div className="section-header">
            <div>
              <p className="eyebrow">Historical Backtest (Base = 100)</p>
              <h3>Tăng trưởng Vốn Tích lũy Lịch sử</h3>
            </div>
          </div>
          <BacktestGrowthChart series={portfolio.backtest_series} />
        </section>
      </div>

      <section className="panel">
        <div className="section-header">
          <div>
            <p className="eyebrow">Capital Allocation &amp; Hierarchical Clusters</p>
            <h3>Phân bổ Tỷ trọng Vốn — {activeStrategy.label}</h3>
          </div>
          <div className="cluster-summary-row">
            {portfolio.clusters.map((cluster) => (
              <span
                key={cluster.cluster_id}
                className="cluster-badge"
                style={{ borderColor: getClusterColor(cluster.cluster_id), color: getClusterColor(cluster.cluster_id) }}
              >
                {cluster.cluster_label}: {cluster.tickers.length} mã (ρ̄={cluster.avg_correlation.toFixed(2)})
              </span>
            ))}
          </div>
        </div>

        <div className="allocation-table-wrap">
          <table className="ticker-table">
            <thead>
              <tr>
                <th>Mã CK</th>
                <th>Nhóm cụm tương quan</th>
                <th>Tỷ trọng phân bổ</th>
                <th>Thanh tỷ trọng</th>
                <th>Lợi suất năm</th>
                <th>Biến động năm</th>
              </tr>
            </thead>
            <tbody>
              {nonZeroAllocations.map((item) => {
                const barWidth = Math.min(100, Math.max(2, (item.weight / Math.max(portfolio.max_weight_cap, 0.25)) * 100));
                return (
                  <tr key={item.ticker}>
                    <td>
                      <strong>{item.ticker}</strong>
                    </td>
                    <td>
                      <span
                        className="cluster-badge"
                        style={{ borderColor: getClusterColor(item.cluster_id), color: getClusterColor(item.cluster_id) }}
                      >
                        {item.cluster_label}
                      </span>
                    </td>
                    <td>
                      <strong>{formatPercent(item.weight)}</strong>
                    </td>
                    <td style={{ minWidth: "160px" }}>
                      <div className="weight-bar-track">
                        <div
                          className="weight-bar-fill"
                          style={{
                            width: `${barWidth}%`,
                            backgroundColor: getClusterColor(item.cluster_id),
                          }}
                        />
                      </div>
                    </td>
                    <td>{formatPercent(item.annual_return)}</td>
                    <td>{formatPercent(item.annual_volatility)}</td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        </div>
      </section>
    </div>
  );
}

