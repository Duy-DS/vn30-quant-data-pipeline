import { describe, expect, it } from "vitest";

import {
  formatCount,
  formatCovariance,
  formatDate,
  formatDateRange,
  formatDateTime,
  formatDecimal,
  formatMonthFromParts,
  formatMonthLabel,
  formatPercent,
  formatSignedDecimal,
  formatVolume,
} from "./formatters";

describe("formatters", () => {
  it("formats counts and volumes with vi-VN grouping and handles invalid numbers", () => {
    expect(formatCount(1234567)).toBe("1.234.567");
    expect(formatCount(0)).toBe("0");
    expect(formatVolume(236224722)).toBe("236.224.722");
    expect(formatCount(null)).toBe("Chưa có");
    expect(formatCount(undefined)).toBe("Chưa có");
    expect(formatVolume(Number.NaN)).toBe("Chưa có");
    expect(formatVolume(Number.POSITIVE_INFINITY)).toBe("Chưa có");
  });

  it("formats decimals, signed decimals, percentages, and covariance", () => {
    expect(formatDecimal(50.874)).toBe("50,87");
    expect(formatDecimal(-3.1)).toBe("-3,10");
    expect(formatDecimal(0)).toBe("0,00");
    expect(formatDecimal(null)).toBe("Chưa có");

    expect(formatSignedDecimal(1.25)).toBe("+1,25");
    expect(formatSignedDecimal(-1.25)).toBe("-1,25");
    expect(formatSignedDecimal(0)).toBe("0,00");
    expect(formatSignedDecimal(undefined)).toBe("Chưa có");

    expect(formatPercent(0.0525)).toBe("+5,25%");
    expect(formatPercent(-0.025)).toBe("-2,50%");
    expect(formatPercent(0)).toBe("0,00%");
    expect(formatPercent(Number.NaN)).toBe("Chưa có");

    expect(formatCovariance(0.0001234)).toBe("0,000123");
    expect(formatCovariance(null)).toBe("Chưa có");
  });

  it("formats dates, datetimes, month labels, and date ranges", () => {
    expect(formatDate("2025-11-28")).toBe("28/11/2025");
    expect(formatDate(null)).toBe("Chưa có");
    expect(formatDate("")).toBe("Chưa có");
    expect(formatDate("invalid-date")).toBe("invalid-date");

    expect(formatDateTime("2025-11-28T09:30:00Z")).toContain("2025");
    expect(formatDateTime(undefined)).toBe("Chưa có");
    expect(formatDateTime("not-a-datetime")).toBe("not-a-datetime");

    expect(formatMonthLabel("2025-11")).toBe("11/2025");
    expect(formatMonthLabel("2025-3")).toBe("03/2025");
    expect(formatMonthLabel("malformed")).toBe("malformed");
    expect(formatMonthLabel(null)).toBe("Chưa có");

    expect(formatMonthFromParts(2025, 3)).toBe("03/2025");
    expect(formatMonthFromParts(2025, null)).toBe("Chưa có");

    expect(formatDateRange("2020-01-03", "2025-11-28")).toBe("03/01/2020 - 28/11/2025");
    expect(formatDateRange("2020-01-03", null)).toBe("Từ 03/01/2020");
    expect(formatDateRange(null, "2025-11-28")).toBe("Đến 28/11/2025");
    expect(formatDateRange(null, null)).toBe("Chưa có dữ liệu");
  });
});

