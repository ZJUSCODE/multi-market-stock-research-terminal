"use client";

import { useMemo, useState } from "react";
import { useQuery } from "@tanstack/react-query";
import type { ColumnsType } from "antd/es/table";
import { Empty, Select, Space, Table, Tag, Typography } from "antd";

import { ChartPanel } from "@/components/chart-panel";
import { getResearchOverview } from "@/lib/api";
import { formatPercent, marketLabelMap } from "@/lib/formatters";
import type { StrategySlice } from "@/lib/types";

export function ResearchDashboard() {
  const [market, setMarket] = useState<string | undefined>(undefined);

  const researchQuery = useQuery({
    queryKey: ["research", market],
    queryFn: () => getResearchOverview(market),
  });

  const columns: ColumnsType<StrategySlice> = [
    {
      title: "市场",
      dataIndex: "market",
      render: (value: keyof typeof marketLabelMap) => marketLabelMap[value],
    },
    { title: "窗口", dataIndex: "horizon" },
    {
      title: "命中率",
      dataIndex: "hit_rate",
      render: (value: number) => formatPercent(value * 100),
      sorter: (a, b) => a.hit_rate - b.hit_rate,
    },
    {
      title: "Top Decile",
      dataIndex: "precision_top_decile",
      render: (value: number) => formatPercent(value * 100),
    },
    {
      title: "净收益",
      dataIndex: "net_return_pct",
      render: (value: number) => (
        <Tag color={value >= 0 ? "green" : "volcano"}>{formatPercent(value)}</Tag>
      ),
    },
    {
      title: "最大回撤",
      dataIndex: "max_drawdown_pct",
      render: (value: number) => <Tag color="volcano">{formatPercent(-value)}</Tag>,
    },
    { title: "样本量", dataIndex: "sample_size" },
  ];

  const returnOption = useMemo(() => {
    if (!researchQuery.data) {
      return undefined;
    }

    return {
      tooltip: { trigger: "axis" },
      grid: { left: 20, right: 16, top: 20, bottom: 24, containLabel: true },
      xAxis: {
        type: "category",
        data: researchQuery.data.cumulative_return_curve.map((item) => item.timestamp.slice(5, 10)),
        axisLabel: { color: "#c8d0d9" },
      },
      yAxis: {
        type: "value",
        axisLabel: { color: "#c8d0d9" },
        splitLine: { lineStyle: { color: "#2a3038" } },
      },
      series: [
        {
          type: "line",
          smooth: true,
          data: researchQuery.data.cumulative_return_curve.map((item) => item.equity),
          lineStyle: { color: "#31c48d", width: 2 },
          itemStyle: { color: "#31c48d" },
          areaStyle: { color: "rgba(49, 196, 141, 0.16)" },
        },
      ],
    };
  }, [researchQuery.data]);

  const drawdownOption = useMemo(() => {
    if (!researchQuery.data) {
      return undefined;
    }

    return {
      tooltip: { trigger: "axis" },
      grid: { left: 20, right: 16, top: 20, bottom: 24, containLabel: true },
      xAxis: {
        type: "category",
        data: researchQuery.data.drawdown_curve.map((item) => item.timestamp.slice(5, 10)),
        axisLabel: { color: "#c8d0d9" },
      },
      yAxis: {
        type: "value",
        axisLabel: { color: "#c8d0d9" },
        splitLine: { lineStyle: { color: "#2a3038" } },
      },
      series: [
        {
          type: "bar",
          data: researchQuery.data.drawdown_curve.map((item) => item.value),
          itemStyle: { color: "#ff6b6b" },
          barWidth: 14,
        },
      ],
    };
  }, [researchQuery.data]);

  return (
    <div className="terminal-stack">
      <section className="terminal-panel">
        <div className="panel-header">
          <Typography.Title level={4} className="panel-title">
            策略切片
          </Typography.Title>
          <Select
            allowClear
            placeholder="按市场筛选"
            style={{ width: 140 }}
            value={market}
            onChange={setMarket}
            options={[
              { value: "US", label: "美股" },
              { value: "HK", label: "港股" },
              { value: "CN", label: "A 股" },
            ]}
          />
        </div>
        <Table
          rowKey={(record) => `${record.market}-${record.horizon}`}
          columns={columns}
          dataSource={researchQuery.data?.strategy_slices ?? []}
          loading={researchQuery.isLoading}
          pagination={false}
        />
      </section>

      <div className="workspace-grid-compact">
        <section className="terminal-panel">
          <Typography.Title level={4} className="panel-title">
            累计权益
          </Typography.Title>
          {returnOption ? <ChartPanel option={returnOption} /> : <Empty description="暂无曲线" />}
        </section>
        <section className="terminal-panel">
          <Typography.Title level={4} className="panel-title">
            回撤轨迹
          </Typography.Title>
          {drawdownOption ? <ChartPanel option={drawdownOption} /> : <Empty description="暂无回撤" />}
        </section>
      </div>

      <section className="terminal-panel">
        <Typography.Title level={4} className="panel-title">
          置信度分层
        </Typography.Title>
        <div className="stat-grid">
          {(researchQuery.data?.cohort_breakdown ?? []).map((item) => (
            <div key={item.label} className="stat-box">
              <Typography.Text type="secondary">{item.label}</Typography.Text>
              <div className="metric-highlight">{formatPercent(item.net_return_pct)}</div>
              <Space wrap>
                <Tag color="green">命中率 {formatPercent(item.hit_rate * 100)}</Tag>
              </Space>
            </div>
          ))}
        </div>
      </section>
    </div>
  );
}
