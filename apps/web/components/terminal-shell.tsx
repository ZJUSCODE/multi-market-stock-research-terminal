"use client";

import {
  BarChartOutlined,
  BellOutlined,
  FundProjectionScreenOutlined,
  LineChartOutlined,
  SearchOutlined,
  StockOutlined,
} from "@ant-design/icons";
import { useQuery } from "@tanstack/react-query";
import { App, AutoComplete, Button, Input, Layout, Menu, Space, Tag, Typography } from "antd";
import { useMemo, useState } from "react";
import Link from "next/link";
import { usePathname, useRouter } from "next/navigation";

import { getUniverse } from "@/lib/api";
import { marketLabelMap } from "@/lib/formatters";

const { Header, Sider, Content } = Layout;

const menuItems = [
  {
    key: "/signals",
    icon: <LineChartOutlined />,
    label: <Link href="/signals">实时信号台</Link>,
  },
  {
    key: "/research",
    icon: <BarChartOutlined />,
    label: <Link href="/research">研究复盘</Link>,
  },
  {
    key: "/watchlists",
    icon: <BellOutlined />,
    label: <Link href="/watchlists">观察列表</Link>,
  },
  {
    key: "/paper",
    icon: <FundProjectionScreenOutlined />,
    label: <Link href="/paper">纸面交易</Link>,
  },
];

export function TerminalShell({
  title,
  subtitle,
  children,
}: {
  title: string;
  subtitle: string;
  children: React.ReactNode;
}) {
  const { message } = App.useApp();
  const pathname = usePathname();
  const router = useRouter();
  const [searchKeyword, setSearchKeyword] = useState("");
  const trimmedKeyword = searchKeyword.trim();

  const universeQuery = useQuery({
    queryKey: ["header-instrument-universe"],
    queryFn: () => getUniverse(),
    staleTime: 60_000,
  });

  const matchedInstruments = useMemo(() => {
    const instruments = universeQuery.data?.instruments ?? [];
    if (!trimmedKeyword) {
      return instruments.slice(0, 8);
    }

    const keyword = trimmedKeyword.toLowerCase();
    return instruments
      .filter((instrument) =>
        [
          instrument.symbol,
          instrument.name,
          instrument.sector,
          ...instrument.tags,
        ].some((field) => field.toLowerCase().includes(keyword)),
      )
      .slice(0, 8);
  }, [trimmedKeyword, universeQuery.data]);

  const searchOptions = useMemo(
    () =>
      matchedInstruments.map((instrument) => ({
        value: instrument.symbol,
        label: (
          <div className="search-option">
            <div className="search-option-head">
              <Typography.Text strong>{instrument.symbol}</Typography.Text>
              <Tag color="default">{marketLabelMap[instrument.market]}</Tag>
            </div>
            <Typography.Text type="secondary">
              {instrument.name} · {instrument.sector}
            </Typography.Text>
          </div>
        ),
      })),
    [matchedInstruments],
  );

  const openInstrument = (target: string) => {
    const keyword = target.trim();
    if (!keyword) {
      return;
    }

    const normalized = keyword.toLowerCase();
    const instruments = matchedInstruments;
    const candidate =
      instruments.find(
        (instrument) =>
          instrument.symbol.toLowerCase() === normalized ||
          instrument.name.toLowerCase() === normalized,
      ) ?? instruments[0];

    if (!candidate) {
      message.warning("未找到匹配股票");
      return;
    }

    setSearchKeyword("");
    router.push(`/instruments/${encodeURIComponent(candidate.symbol)}`);
  };

  return (
    <Layout className="terminal-layout">
      <Sider width={232} className="terminal-sider" theme="dark">
        <div className="brand-block">
          <Space size={12} align="start">
            <div className="brand-mark">
              <StockOutlined />
            </div>
            <div className="brand-copy">
              <Typography.Title level={4} className="brand-title">
                多市场终端
              </Typography.Title>
              <Typography.Text className="brand-subtitle">
                先看机会，再做确认，最后执行。
              </Typography.Text>
            </div>
          </Space>
        </div>
        <Menu
          mode="inline"
          selectedKeys={[menuItems.find((item) => pathname.startsWith(item.key))?.key ?? "/signals"]}
          items={menuItems}
          className="terminal-menu"
        />
        <div className="sider-footer">
          <Typography.Text className="sider-footer-label">搜索支持</Typography.Text>
          <Typography.Paragraph className="sider-footer-copy">
            代码、名称、行业和标签都能直接搜索，回车即可跳到标的页。
          </Typography.Paragraph>
        </div>
      </Sider>
      <Layout>
        <Header className="terminal-header">
          <div className="header-left">
            <Typography.Text className="page-eyebrow">交易工作台</Typography.Text>
            <Typography.Title level={3} className="page-title">
              {title}
            </Typography.Title>
            <Typography.Text className="page-subtitle">{subtitle}</Typography.Text>
          </div>
          <div className="header-right">
            <div className="shell-search-wrap">
              <AutoComplete
                value={searchKeyword}
                options={searchOptions}
                onSearch={setSearchKeyword}
                onSelect={openInstrument}
                style={{ width: "100%" }}
                popupMatchSelectWidth={420}
                notFoundContent={trimmedKeyword ? "没有匹配结果" : null}
              >
                <Input
                  allowClear
                  className="shell-search"
                  placeholder="搜索股票代码 / 名称 / 行业"
                  onChange={(event) => setSearchKeyword(event.target.value)}
                  onPressEnter={() => openInstrument(searchKeyword)}
                />
              </AutoComplete>
              <Button
                type="primary"
                icon={<SearchOutlined />}
                className="shell-search-button"
                onClick={() => openInstrument(searchKeyword)}
              >
                进入
              </Button>
            </div>
            <div className="header-hints">
              <Tag color="green">人工确认执行</Tag>
              <Tag color="gold">5 分钟刷新</Tag>
              <Tag color="cyan">中文优先</Tag>
            </div>
          </div>
        </Header>
        <Content className="terminal-content">{children}</Content>
      </Layout>
    </Layout>
  );
}
