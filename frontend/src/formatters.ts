const countFormatter = new Intl.NumberFormat("vi-VN");
const decimalFormatter = new Intl.NumberFormat("vi-VN", {
  minimumFractionDigits: 2,
  maximumFractionDigits: 2,
});
const signedDecimalFormatter = new Intl.NumberFormat("vi-VN", {
  minimumFractionDigits: 2,
  maximumFractionDigits: 2,
  signDisplay: "exceptZero",
});
const percentFormatter = new Intl.NumberFormat("vi-VN", {
  style: "percent",
  minimumFractionDigits: 2,
  maximumFractionDigits: 2,
  signDisplay: "exceptZero",
});
const covarianceFormatter = new Intl.NumberFormat("vi-VN", {
  minimumFractionDigits: 6,
  maximumFractionDigits: 6,
});
const dateFormatter = new Intl.DateTimeFormat("vi-VN", {
  day: "2-digit",
  month: "2-digit",
  year: "numeric",
});
const dateTimeFormatter = new Intl.DateTimeFormat("vi-VN", {
  day: "2-digit",
  month: "2-digit",
  year: "numeric",
  hour: "2-digit",
  minute: "2-digit",
});

function isFiniteNumber(value: number | null | undefined): value is number {
  return typeof value === "number" && Number.isFinite(value);
}

export function formatCount(value: number | null | undefined): string {
  if (!isFiniteNumber(value)) {
    return "Chưa có";
  }

  return countFormatter.format(value);
}

export function formatDecimal(value: number | null | undefined): string {
  if (!isFiniteNumber(value)) {
    return "Chưa có";
  }

  return decimalFormatter.format(value);
}

export function formatSignedDecimal(value: number | null | undefined): string {
  if (!isFiniteNumber(value)) {
    return "Chưa có";
  }

  return signedDecimalFormatter.format(value);
}

export function formatVolume(value: number | null | undefined): string {
  if (!isFiniteNumber(value)) {
    return "Chưa có";
  }

  return countFormatter.format(value);
}

export function formatPercent(value: number | null | undefined): string {
  if (!isFiniteNumber(value)) {
    return "Chưa có";
  }

  return percentFormatter.format(value);
}

export function formatCovariance(value: number | null | undefined): string {
  if (!isFiniteNumber(value)) {
    return "Chưa có";
  }

  return covarianceFormatter.format(value);
}

export function formatDate(value: string | null | undefined): string {
  if (!value) {
    return "Chưa có";
  }

  const parsedDate = new Date(`${value}T00:00:00`);
  if (Number.isNaN(parsedDate.getTime())) {
    return value;
  }

  return dateFormatter.format(parsedDate);
}

export function formatDateTime(value: string | null | undefined): string {
  if (!value) {
    return "Chưa có";
  }

  const parsedDate = new Date(value);
  if (Number.isNaN(parsedDate.getTime())) {
    return value;
  }

  return dateTimeFormatter.format(parsedDate);
}

export function formatMonthLabel(value: string | null | undefined): string {
  if (!value) {
    return "Chưa có";
  }

  const [year, month] = value.split("-");
  if (!year || !month) {
    return value;
  }

  return `${month.padStart(2, "0")}/${year}`;
}

export function formatMonthFromParts(year: number | null | undefined, month: number | null | undefined): string {
  if (!isFiniteNumber(year) || !isFiniteNumber(month)) {
    return "Chưa có";
  }

  return `${String(month).padStart(2, "0")}/${year}`;
}

export function formatDateRange(start: string | null | undefined, end: string | null | undefined): string {
  if (!start && !end) {
    return "Chưa có dữ liệu";
  }

  if (start && end) {
    return `${formatDate(start)} - ${formatDate(end)}`;
  }

  if (start) {
    return `Từ ${formatDate(start)}`;
  }

  return `Đến ${formatDate(end)}`;
}
