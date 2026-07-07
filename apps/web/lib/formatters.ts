import dayjs from "dayjs";

import type { MarketCode, RiskLevel, SignalAction } from "@/lib/types";

export const marketLabelMap: Record<MarketCode, string> = {
  US: "美股",
  HK: "港股",
  CN: "A 股",
};

export const marketPhaseLabelMap: Record<string, string> = {
  regular: "交易中",
  closed: "已收市",
  pre_open: "待开盘",
  pre_market: "盘前",
  after_hours: "盘后",
  lunch_break: "午间休市",
};

export const signalLabelMap: Record<SignalAction, string> = {
  strong_buy: "强买",
  buy: "买入",
  hold: "观望",
  sell: "卖出",
  strong_sell: "强卖",
};

export const riskLabelMap: Record<RiskLevel, string> = {
  low: "低风险",
  medium: "中风险",
  high: "高风险",
  blocked: "阻断",
};

export const signalColorMap: Record<SignalAction, string> = {
  strong_buy: "lime",
  buy: "green",
  hold: "gold",
  sell: "volcano",
  strong_sell: "red",
};

export const riskColorMap: Record<RiskLevel, string> = {
  low: "green",
  medium: "gold",
  high: "volcano",
  blocked: "red",
};

export function formatDateTime(value: string) {
  return dayjs(value).format("MM-DD HH:mm");
}

export function formatPercent(value: number, digits = 2) {
  return `${value > 0 ? "+" : ""}${value.toFixed(digits)}%`;
}

export function formatBasisPoints(value: number) {
  return `${value > 0 ? "+" : ""}${value}bp`;
}

export function formatConfidence(value: number) {
  return `${Math.round(value * 100)}%`;
}

export function formatFreshness(seconds: number) {
  if (seconds < 60) {
    return `${seconds}s`;
  }
  if (seconds < 3600) {
    return `${Math.floor(seconds / 60)}m`;
  }
  return `${Math.floor(seconds / 3600)}h`;
}

export function formatCurrency(value: number) {
  return new Intl.NumberFormat("zh-CN", {
    style: "currency",
    currency: "CNY",
    maximumFractionDigits: 2,
  }).format(value);
}
