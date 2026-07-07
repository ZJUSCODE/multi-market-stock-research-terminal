"use client";

import { useMemo } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import {
  App,
  Button,
  Form,
  Input,
  Select,
  Space,
  Table,
  Tag,
  Typography,
} from "antd";

import { createAlert, createWatchlist, getAlerts, getUniverse, getWatchlists } from "@/lib/api";
import { formatDateTime, marketLabelMap } from "@/lib/formatters";

export function WatchlistsDashboard() {
  const queryClient = useQueryClient();
  const { message, notification } = App.useApp();
  const [watchlistForm] = Form.useForm();
  const [alertForm] = Form.useForm();

  const universeQuery = useQuery({
    queryKey: ["watch-universe"],
    queryFn: () => getUniverse(),
  });
  const watchlistQuery = useQuery({
    queryKey: ["watchlists"],
    queryFn: getWatchlists,
  });
  const alertQuery = useQuery({
    queryKey: ["alerts"],
    queryFn: getAlerts,
  });

  const instrumentOptions = useMemo(
    () =>
      (universeQuery.data?.instruments ?? []).map((instrument) => ({
        value: instrument.symbol,
        label: `${instrument.symbol} · ${instrument.name}`,
      })),
    [universeQuery.data],
  );

  const watchlistMutation = useMutation({
    mutationFn: createWatchlist,
    onSuccess: async () => {
      await queryClient.invalidateQueries({ queryKey: ["watchlists"] });
      watchlistForm.resetFields();
      message.success("自选池已保存");
    },
  });

  const alertMutation = useMutation({
    mutationFn: createAlert,
    onSuccess: async (alert) => {
      await queryClient.invalidateQueries({ queryKey: ["alerts"] });
      alertForm.resetFields();
      notification.success({
        message: "预警已生效",
        description: `${alert.symbol} · ${alert.threshold}`,
      });
      if (typeof window !== "undefined" && "Notification" in window && Notification.permission === "granted") {
        new Notification("预警已创建", {
          body: `${alert.symbol} · ${alert.threshold}`,
        });
      }
    },
  });

  const requestBrowserPermission = async () => {
    if (typeof window === "undefined" || !("Notification" in window)) {
      message.warning("当前浏览器不支持桌面提醒");
      return;
    }
    const result = await Notification.requestPermission();
    message.info(`浏览器提醒权限：${result}`);
  };

  return (
    <div className="terminal-stack">
      <div className="workspace-grid-compact">
        <section className="terminal-panel">
          <div className="panel-header">
            <Typography.Title level={4} className="panel-title">
              新建自选池
            </Typography.Title>
            <Button onClick={requestBrowserPermission}>浏览器提醒授权</Button>
          </div>
          <Form
            form={watchlistForm}
            layout="vertical"
            onFinish={(values) => {
              watchlistMutation.mutate({
                name: values.name,
                note: values.note ?? "",
                symbols: values.symbols ?? [],
              });
            }}
          >
            <Form.Item name="name" label="名称" rules={[{ required: true, message: "请输入自选池名称" }]}>
              <Input placeholder="核心轮动" />
            </Form.Item>
            <Form.Item name="note" label="备注">
              <Input placeholder="用于盘中盯市" />
            </Form.Item>
            <Form.Item name="symbols" label="标的">
              <Select
                mode="multiple"
                showSearch
                placeholder="选择标的"
                options={instrumentOptions}
                optionFilterProp="label"
                maxTagCount={3}
              />
            </Form.Item>
            <Button type="primary" htmlType="submit" loading={watchlistMutation.isPending}>
              保存自选池
            </Button>
          </Form>
        </section>

        <section className="terminal-panel">
          <Typography.Title level={4} className="panel-title">
            新建预警
          </Typography.Title>
          <Form
            form={alertForm}
            layout="vertical"
            onFinish={(values) => {
              alertMutation.mutate({
                symbol: values.symbol,
                rule_type: values.rule_type,
                threshold: values.threshold,
              });
            }}
          >
            <Form.Item name="symbol" label="标的" rules={[{ required: true, message: "请选择标的" }]}>
              <Select
                showSearch
                placeholder="选择标的"
                options={instrumentOptions}
                optionFilterProp="label"
              />
            </Form.Item>
            <Form.Item name="rule_type" label="规则" rules={[{ required: true, message: "请选择规则" }]}>
              <Select
                options={[
                  { value: "signal_change", label: "信号切换" },
                  { value: "price_breakout", label: "价格突破" },
                  { value: "risk_escalation", label: "风险升级" },
                ]}
              />
            </Form.Item>
            <Form.Item name="threshold" label="阈值说明" rules={[{ required: true, message: "请输入阈值说明" }]}>
              <Input placeholder="升级为 strong_buy" />
            </Form.Item>
            <Button type="primary" htmlType="submit" loading={alertMutation.isPending}>
              启用预警
            </Button>
          </Form>
        </section>
      </div>

      <div className="workspace-grid">
        <section className="terminal-panel">
          <Typography.Title level={4} className="panel-title">
            自选池列表
          </Typography.Title>
          <Table
            rowKey="id"
            loading={watchlistQuery.isLoading}
            dataSource={watchlistQuery.data ?? []}
            pagination={false}
            columns={[
              { title: "名称", dataIndex: "name" },
              { title: "备注", dataIndex: "note" },
              {
                title: "标的",
                dataIndex: "symbols",
                render: (symbols: string[]) => (
                  <Space wrap>
                    {symbols.map((symbol) => (
                      <Tag key={symbol}>{symbol}</Tag>
                    ))}
                  </Space>
                ),
              },
              {
                title: "更新时间",
                dataIndex: "updated_at",
                render: (value: string) => formatDateTime(value),
              },
            ]}
          />
        </section>

        <section className="terminal-panel">
          <Typography.Title level={4} className="panel-title">
            预警队列
          </Typography.Title>
          <Table
            rowKey="id"
            loading={alertQuery.isLoading}
            dataSource={alertQuery.data ?? []}
            pagination={false}
            columns={[
              { title: "标的", dataIndex: "symbol" },
              {
                title: "市场",
                dataIndex: "market",
                render: (value: keyof typeof marketLabelMap) => marketLabelMap[value],
              },
              {
                title: "规则",
                dataIndex: "rule_type",
                render: (value: string) => {
                  const mapping: Record<string, string> = {
                    signal_change: "信号切换",
                    price_breakout: "价格突破",
                    risk_escalation: "风险升级",
                  };
                  return mapping[value] ?? value;
                },
              },
              { title: "阈值说明", dataIndex: "threshold" },
              {
                title: "创建时间",
                dataIndex: "created_at",
                render: (value: string) => formatDateTime(value),
              },
            ]}
          />
        </section>
      </div>

      <section className="terminal-panel">
        <Typography.Title level={4} className="panel-title">
          可跟踪股票池
        </Typography.Title>
        <Table
          rowKey="symbol"
          loading={universeQuery.isLoading}
          dataSource={universeQuery.data?.instruments ?? []}
          pagination={{ pageSize: 8, showSizeChanger: false }}
          columns={[
            {
              title: "标的",
              dataIndex: "symbol",
              render: (_: unknown, record: { symbol: string; name: string }) => (
                <Space direction="vertical" size={0}>
                  <Typography.Text strong>{record.symbol}</Typography.Text>
                  <Typography.Text type="secondary">{record.name}</Typography.Text>
                </Space>
              ),
            },
            {
              title: "市场",
              dataIndex: "market",
              render: (value: keyof typeof marketLabelMap) => marketLabelMap[value],
            },
            { title: "行业", dataIndex: "sector" },
            {
              title: "标签",
              dataIndex: "tags",
              render: (tags: string[]) => (
                <Space wrap>
                  {tags.map((tag) => (
                    <Tag key={tag}>{tag}</Tag>
                  ))}
                </Space>
              ),
            },
            {
              title: "状态",
              dataIndex: "watchlisted",
              render: (value: boolean) => (
                <Tag color={value ? "green" : "default"}>{value ? "已加入自选" : "未加入"}</Tag>
              ),
            },
          ]}
        />
      </section>
    </div>
  );
}
