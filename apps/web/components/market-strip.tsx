import { ClockCircleOutlined, SyncOutlined } from "@ant-design/icons";
import { Badge, Space, Tag, Typography } from "antd";
import Image from "next/image";

import {
  formatDateTime,
  formatFreshness,
  marketLabelMap,
  marketPhaseLabelMap,
} from "@/lib/formatters";
import type { MarketStatus } from "@/lib/types";

const marketImages: Record<string, string> = {
  US: "https://picsum.photos/seed/new-york-exchange/1200/720",
  HK: "https://picsum.photos/seed/hong-kong-harbor/1200/720",
  CN: "https://picsum.photos/seed/shanghai-lujiazui/1200/720",
};

const phaseToneMap: Record<string, string> = {
  regular: "green",
  pre_open: "cyan",
  pre_market: "cyan",
  lunch_break: "gold",
  after_hours: "orange",
  closed: "default",
};

export function MarketStrip({ statuses }: { statuses: MarketStatus[] }) {
  return (
    <div className="market-strip">
      {statuses.map((status) => {
        const phaseLabel = marketPhaseLabelMap[status.phase] ?? status.phase;
        const nextActionLabel = status.is_trading ? "下次刷新" : "下一次开盘";
        const nextActionTime = status.is_trading
          ? status.next_refresh_at
          : status.next_session_open_at ?? status.next_refresh_at;

        return (
          <section key={status.market} className="market-card">
            <Image
              src={marketImages[status.market]}
              alt={marketLabelMap[status.market]}
              fill
              className="market-card-image"
            />
            <div className="market-card-overlay" />
            <div className="market-card-content">
              <div className="market-card-top">
                <Space align="center">
                  <Badge status={status.is_trading ? "success" : "default"} />
                  <Typography.Text className="market-card-kicker">
                    {marketLabelMap[status.market]}
                  </Typography.Text>
                  <Tag color="default">{status.market}</Tag>
                </Space>
                <Tag color={phaseToneMap[status.phase] ?? "default"}>{phaseLabel}</Tag>
              </div>

              <div className="market-card-bottom">
                <Typography.Title level={3} className="market-card-title">
                  {phaseLabel}
                </Typography.Title>
                <Typography.Paragraph className="market-card-note">
                  {nextActionLabel} {formatDateTime(nextActionTime)}
                </Typography.Paragraph>
                <div className="market-card-meta">
                  <span>
                    <ClockCircleOutlined /> 新鲜度 {formatFreshness(status.data_freshness_seconds)}
                  </span>
                  <span>
                    <SyncOutlined /> 信号刷新 {formatDateTime(status.last_signal_refresh_at)}
                  </span>
                </div>
                {status.notes.length ? (
                  <div className="market-card-notes">
                    <span>{status.notes[0]}</span>
                  </div>
                ) : null}
              </div>
            </div>
          </section>
        );
      })}
    </div>
  );
}
