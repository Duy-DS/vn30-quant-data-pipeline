import {
  formatCount,
  formatCovariance,
  formatDate,
  formatDateRange,
  formatDecimal,
  formatMonthFromParts,
  formatPercent,
  formatVolume,
} from "../formatters";
import type { CovarianceResponse, DailyReturnPoint, MonthlySummaryPoint, TickerDetailResponse } from "../types/api";

type TickerPageProps = {
  selectedTicker: string;
  detail: TickerDetailResponse | null;
  detailLoading: boolean;
  detailError: string | null;
  covariance: CovarianceResponse | null;
  covarianceLoading: boolean;
  covarianceError: string | null;
  onRetryDetail: () => void;
  onRetryCovariance: () => void;
};

type NoticeProps = {
  title: string;
  description: string;
  tone?: "default" | "error";
  actionLabel?: string;
  onAction?: () => void;
};

type HighlightRow = {
  ticker: string;
  value: number;
};

type CovarianceInsight = {
  strongest: HighlightRow[];
  weakest: HighlightRow[];
  ownVariance: number | null;
};

type Takeaway = {
  label: string;
  value: string;
  hint: string;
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

function SummaryCard({ label, value, hint }: { label: string; value: string; hint: string }) {
  return (
    <article className="summary-card">
      <span className="summary-card__label">{label}</span>
      <strong className="summary-card__value">{value}</strong>
      <span className="summary-card__hint">{hint}</span>
    </article>
  );
}

function TableSkeleton({ rows = 5 }: { rows?: number }) {
  return (
    <div className="table-shell">
      <div className="table-skeleton">
        {Array.from({ length: rows }).map((_, index) => (
          <div key={index} className="table-skeleton__row">
            <div className="skeleton skeleton--text" />
            <div className="skeleton skeleton--text" />
            <div className="skeleton skeleton--text" />
          </div>
        ))}
      </div>
    </div>
  );
}

function buildCovarianceInsight(selectedTicker: string, covariance: CovarianceResponse | null): CovarianceInsight {
  if (!covariance) {
    return {
      strongest: [],
      weakest: [],
      ownVariance: null,
    };
  }

  const rowIndex = covariance.tickers.indexOf(selectedTicker);
  if (rowIndex === -1) {
    return {
      strongest: [],
      weakest: [],
      ownVariance: null,
    };
  }

  const row = covariance.matrix[rowIndex] ?? [];
  const pairs = covariance.tickers
    .map((ticker, columnIndex) => ({
      ticker,
      value: row[columnIndex],
    }))
    .filter(
      (item): item is HighlightRow =>
        item.ticker !== selectedTicker && typeof item.value === "number" && Number.isFinite(item.value),
    );

  return {
    strongest: [...pairs].sort((left, right) => right.value - left.value).slice(0, 4),
    weakest: [...pairs].sort((left, right) => left.value - right.value).slice(0, 4),
    ownVariance: typeof row[rowIndex] === "number" && Number.isFinite(row[rowIndex]) ? row[rowIndex] : null,
  };
}

function buildTakeaways(
  selectedTicker: string,
  latestMonthly: MonthlySummaryPoint | null,
  latestDaily: DailyReturnPoint | null,
  dailyRows: DailyReturnPoint[],
): Takeaway[] {
  const highestVolumeRow = dailyRows.reduce<DailyReturnPoint | null>((candidate, point) => {
    if (!candidate || point.volume > candidate.volume) {
      return point;
    }

    return candidate;
  }, null);

  return [
    {
      label: "Nhịp tháng gần nhất",
      value: formatPercent(latestMonthly?.avg_daily_return ?? null),
      hint: latestMonthly
        ? `Tháng ${formatMonthFromParts(latestMonthly.year, latestMonthly.month)} có giá bình quân ${formatDecimal(
            latestMonthly.avg_close_price,
          )} và biên độ ${formatDecimal(latestMonthly.monthly_volatility_range)}.`
        : `Mã ${selectedTicker} chưa có monthly summary để rút insight.`,
    },
    {
      label: "Phiên gần nhất",
      value: formatPercent(latestDaily?.daily_return ?? null),
      hint:
        latestDaily
          ? `Ngày ${formatDate(latestDaily.time)} đóng cửa ở ${formatDecimal(latestDaily.close)}.`
          : `Mã ${selectedTicker} chưa có daily return gần nhất để trình bày.`,
    },
    {
      label: "Thanh khoản nổi bật",
      value: formatVolume(highestVolumeRow?.volume ?? null),
      hint:
        highestVolumeRow
          ? `Phiên ${formatDate(highestVolumeRow.time)} có khối lượng cao nhất trong nhóm phiên đang hiển thị.`
          : "Chưa đủ dữ liệu để xác định phiên có thanh khoản nổi bật.",
    },
  ];
}

export function TickerPage({
  selectedTicker,
  detail,
  detailLoading,
  detailError,
  covariance,
  covarianceLoading,
  covarianceError,
  onRetryDetail,
  onRetryCovariance,
}: TickerPageProps) {
  if (!selectedTicker) {
    return (
      <section className="panel">
        <Notice
          title="Chưa có mã nào được chọn"
          description="Khi danh sách ticker sẵn sàng, chọn một mã để hiển thị chi tiết và insight covariance."
        />
      </section>
    );
  }

  const detailTicker = detail?.ticker ?? selectedTicker;
  const isStaleDetail = detail !== null && detail.ticker !== selectedTicker;
  const latestMonthly =
    detail && detail.monthly_summary.length > 0 ? detail.monthly_summary[detail.monthly_summary.length - 1] : null;
  const latestDaily = detail && detail.daily_returns.length > 0 ? detail.daily_returns[detail.daily_returns.length - 1] : null;
  const monthlyRows = detail ? [...detail.monthly_summary].slice(-6).reverse() : [];
  const dailyRows = detail ? [...detail.daily_returns].slice(-8).reverse() : [];
  const covarianceInsight = buildCovarianceInsight(selectedTicker, covariance);
  const takeaways = buildTakeaways(detailTicker, latestMonthly, latestDaily, dailyRows);
  const strongestRelation = covarianceInsight.strongest[0] ?? null;
  const weakestRelation = covarianceInsight.weakest[0] ?? null;

  return (
    <div className="detail-stack">
      <section className="panel">
        <div className="section-header">
          <div>
            <span className="section-kicker">Chi tiết ticker</span>
            <h2>{selectedTicker}</h2>
          </div>
          <p className="section-description">
            Phần này giữ dữ liệu gần nhất trên màn hình trong lúc đổi mã, sau đó cập nhật lại từng khối để buổi demo luôn liền mạch.
          </p>
        </div>

        {detailLoading && detail ? (
          <div className="soft-banner">
            <strong>Đang cập nhật sang mã {selectedTicker}.</strong>
            <span>Tạm thời vẫn giữ dữ liệu gần nhất của {detail.ticker} để không làm trống màn hình khi trình bày.</span>
          </div>
        ) : null}

        {detailError && detail ? (
          <div className="soft-banner soft-banner--error">
            <strong>Chưa thể làm mới dữ liệu cho {selectedTicker}.</strong>
            <span>
              {isStaleDetail
                ? `Đang giữ lại bộ dữ liệu của ${detail.ticker} để tiếp tục theo dõi. ${detailError}`
                : detailError}
            </span>
          </div>
        ) : null}

        {detailLoading && !detail ? (
          <>
            <div className="summary-grid">
              {Array.from({ length: 4 }).map((_, index) => (
                <article key={index} className="summary-card">
                  <div className="skeleton skeleton--label" />
                  <div className="skeleton skeleton--value" />
                  <div className="skeleton skeleton--text" />
                </article>
              ))}
            </div>
            <div className="split-grid">
              <TableSkeleton />
              <TableSkeleton />
            </div>
          </>
        ) : detailError && !detail ? (
          <Notice
            tone="error"
            title={`Không thể tải dữ liệu cho ${selectedTicker}`}
            description={detailError}
            actionLabel="Thử lại"
            onAction={onRetryDetail}
          />
        ) : detail ? (
          <>
            <div className="ticker-meta">
              <span className="tag">Đang hiển thị dữ liệu của: {detailTicker}</span>
              <span className="tag">Khoảng dữ liệu: {formatDateRange(detail.date_range.start, detail.date_range.end)}</span>
              <span className="tag">Tổng hợp tháng: {formatCount(detail.monthly_summary.length)} mốc</span>
              <span className="tag">Lợi suất ngày: {formatCount(detail.daily_returns.length)} phiên</span>
            </div>

            <div className="takeaway-grid">
              {takeaways.map((takeaway) => (
                <article key={takeaway.label} className="takeaway-card">
                  <span className="takeaway-card__label">{takeaway.label}</span>
                  <strong className="takeaway-card__value">{takeaway.value}</strong>
                  <p>{takeaway.hint}</p>
                </article>
              ))}
            </div>

            <div className="summary-grid">
              <SummaryCard
                label="Phiên gần nhất"
                value={formatDate(latestDaily?.time ?? null)}
                hint={latestDaily ? `Giá đóng cửa: ${formatDecimal(latestDaily.close)}` : "Chưa có daily return gần nhất"}
              />
              <SummaryCard
                label="Lợi suất gần nhất"
                value={formatPercent(latestDaily?.daily_return ?? null)}
                hint="Dựa trên phiên giao dịch cuối cùng hiện có"
              />
              <SummaryCard
                label="Giá đóng cửa TB tháng gần nhất"
                value={formatDecimal(latestMonthly?.avg_close_price ?? null)}
                hint={
                  latestMonthly
                    ? `Tháng ${formatMonthFromParts(latestMonthly.year, latestMonthly.month)}`
                    : "Chưa có tổng hợp tháng"
                }
              />
              <SummaryCard
                label="Khối lượng tháng gần nhất"
                value={formatVolume(latestMonthly?.total_volume ?? null)}
                hint="Tổng volume của tháng mới nhất"
              />
            </div>

            <div className="split-grid">
              <section className="subpanel">
                <div className="subpanel__header">
                  <div>
                    <h3>6 tháng gần nhất</h3>
                    <span>Bảng tóm tắt theo tháng để giải thích nhịp trung hạn</span>
                  </div>
                  <span>{formatCount(monthlyRows.length)} dòng đang hiển thị</span>
                </div>

                {monthlyRows.length > 0 ? (
                  <div className="table-shell">
                    <table className="data-table">
                      <thead>
                        <tr>
                          <th>Tháng</th>
                          <th>Giá TB</th>
                          <th>Biên độ</th>
                          <th>Lợi suất TB</th>
                          <th>Khối lượng</th>
                        </tr>
                      </thead>
                      <tbody>
                        {monthlyRows.map((item) => (
                          <tr key={`${item.ticker}-${item.year}-${item.month}`}>
                            <td>{formatMonthFromParts(item.year, item.month)}</td>
                            <td>{formatDecimal(item.avg_close_price)}</td>
                            <td>{formatDecimal(item.monthly_volatility_range)}</td>
                            <td>{formatPercent(item.avg_daily_return)}</td>
                            <td>{formatVolume(item.total_volume)}</td>
                          </tr>
                        ))}
                      </tbody>
                    </table>
                  </div>
                ) : (
                  <Notice
                    title="Chưa có bảng tổng hợp theo tháng"
                    description="Ticker này chưa có monthly summary để hiển thị trong phần demo."
                  />
                )}
              </section>

              <section className="subpanel">
                <div className="subpanel__header">
                  <div>
                    <h3>8 phiên gần nhất</h3>
                    <span>Bảng nhấn vào các phiên mới nhất để kể câu chuyện ngắn hạn</span>
                  </div>
                  <span>{formatCount(dailyRows.length)} dòng đang hiển thị</span>
                </div>

                {dailyRows.length > 0 ? (
                  <div className="table-shell">
                    <table className="data-table">
                      <thead>
                        <tr>
                          <th>Ngày</th>
                          <th>Giá đóng cửa</th>
                          <th>Khối lượng</th>
                          <th>Lợi suất ngày</th>
                        </tr>
                      </thead>
                      <tbody>
                        {dailyRows.map((item) => (
                          <tr key={`${item.ticker}-${item.time}`}>
                            <td>{formatDate(item.time)}</td>
                            <td>{formatDecimal(item.close)}</td>
                            <td>{formatVolume(item.volume)}</td>
                            <td>{formatPercent(item.daily_return)}</td>
                          </tr>
                        ))}
                      </tbody>
                    </table>
                  </div>
                ) : (
                  <Notice
                    title="Chưa có daily returns"
                    description="Ticker này chưa có chuỗi daily returns để hiển thị."
                  />
                )}
              </section>
            </div>
          </>
        ) : (
          <Notice
            title={`Chưa có dữ liệu chi tiết cho ${selectedTicker}`}
            description="Backend chưa trả về payload detail cho ticker đang chọn."
          />
        )}
      </section>

      <section className="panel">
        <div className="section-header">
          <div>
            <span className="section-kicker">Covariance</span>
            <h2>Nhóm đồng biến mạnh và yếu dễ giải thích khi demo</h2>
          </div>
          <p className="section-description">
            Thay vì hiển thị ma trận thô, phần này cô đọng thành các cặp liên hệ nổi bật để có thể nói gọn trong 15-30 giây.
          </p>
        </div>

        {covarianceLoading ? (
          <>
            <div className="summary-grid summary-grid--compact">
              {Array.from({ length: 3 }).map((_, index) => (
                <article key={index} className="summary-card">
                  <div className="skeleton skeleton--label" />
                  <div className="skeleton skeleton--value" />
                  <div className="skeleton skeleton--text" />
                </article>
              ))}
            </div>
            <div className="split-grid">
              <TableSkeleton rows={4} />
              <TableSkeleton rows={4} />
            </div>
          </>
        ) : covarianceError ? (
          <Notice
            tone="error"
            title="Không thể tải covariance"
            description={covarianceError}
            actionLabel="Thử lại"
            onAction={onRetryCovariance}
          />
        ) : covariance && (covarianceInsight.strongest.length > 0 || covarianceInsight.weakest.length > 0) ? (
          <>
            <div className="summary-grid summary-grid--compact">
              <SummaryCard
                label="Đồng biến mạnh nhất"
                value={strongestRelation?.ticker ?? "Chưa có"}
                hint={
                  strongestRelation
                    ? `Covariance: ${formatCovariance(strongestRelation.value)} với ${selectedTicker}`
                    : "Chưa tìm thấy đối tượng nổi bật nhất trong ma trận."
                }
              />
              <SummaryCard
                label="Đồng biến yếu nhất"
                value={weakestRelation?.ticker ?? "Chưa có"}
                hint={
                  weakestRelation
                    ? `Covariance: ${formatCovariance(weakestRelation.value)} với ${selectedTicker}`
                    : "Chưa tìm thấy đối tượng yếu nhất trong ma trận."
                }
              />
              <SummaryCard
                label="Phương sai riêng"
                value={formatCovariance(covarianceInsight.ownVariance)}
                hint={`Ma trận hiện bao phủ ${formatCount(covariance.tickers.length)} mã`}
              />
            </div>

            <div className="split-grid">
              <section className="subpanel">
                <div className="subpanel__header">
                  <div>
                    <h3>Nhóm đồng biến mạnh</h3>
                    <span>Các mã phù hợp để nói về chuyển động cùng chiều</span>
                  </div>
                  <span>{formatCount(covarianceInsight.strongest.length)} mã</span>
                </div>

                <div className="table-shell">
                  <table className="data-table">
                    <thead>
                      <tr>
                        <th>Mã liên quan</th>
                        <th>Giá trị covariance</th>
                        <th>Gợi ý thuyết trình</th>
                      </tr>
                    </thead>
                    <tbody>
                      {covarianceInsight.strongest.map((item, index) => (
                        <tr key={`${selectedTicker}-${item.ticker}-strong`}>
                          <td>{item.ticker}</td>
                          <td>{formatCovariance(item.value)}</td>
                          <td>
                            {index === 0
                              ? `${item.ticker} là mã đồng biến mạnh nhất với ${selectedTicker} trong bộ dữ liệu hiện tại.`
                              : `${item.ticker} nằm trong nhóm chuyển động gần nhau với ${selectedTicker}.`}
                          </td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              </section>

              <section className="subpanel">
                <div className="subpanel__header">
                  <div>
                    <h3>Nhóm đồng biến yếu</h3>
                    <span>Các mã ít cùng nhịp hơn để tạo điểm đối chiếu</span>
                  </div>
                  <span>{formatCount(covarianceInsight.weakest.length)} mã</span>
                </div>

                <div className="table-shell">
                  <table className="data-table">
                    <thead>
                      <tr>
                        <th>Mã liên quan</th>
                        <th>Giá trị covariance</th>
                        <th>Gợi ý thuyết trình</th>
                      </tr>
                    </thead>
                    <tbody>
                      {covarianceInsight.weakest.map((item, index) => (
                        <tr key={`${selectedTicker}-${item.ticker}-weak`}>
                          <td>{item.ticker}</td>
                          <td>{formatCovariance(item.value)}</td>
                          <td>
                            {index === 0
                              ? `${item.ticker} là mã có mức đồng biến yếu nhất với ${selectedTicker} trong ma trận hiện tại.`
                              : `${item.ticker} phù hợp để so sánh với nhóm đồng biến mạnh phía bên trái.`}
                          </td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              </section>
            </div>
          </>
        ) : (
          <Notice
            title="Chưa đủ dữ liệu covariance"
            description="Chưa tìm thấy hàng covariance phù hợp với ticker đang chọn hoặc ma trận hiện đang trống."
          />
        )}
      </section>
    </div>
  );
}
