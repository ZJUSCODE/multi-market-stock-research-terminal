"use client";

import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { ConfigProvider, App as AntdApp, theme } from "antd";
import { useState } from "react";

export function Providers({ children }: { children: React.ReactNode }) {
  const [queryClient] = useState(
    () =>
      new QueryClient({
        defaultOptions: {
          queries: {
            staleTime: 15_000,
            refetchOnWindowFocus: false,
          },
        },
      }),
  );

  return (
    <ConfigProvider
      theme={{
        algorithm: theme.darkAlgorithm,
        token: {
          colorPrimary: "#31c48d",
          colorSuccess: "#31c48d",
          colorWarning: "#e2b35b",
          colorError: "#ff6b6b",
          colorBgBase: "#121418",
          colorBgContainer: "#181c22",
          colorBgElevated: "#20252d",
          colorBorderSecondary: "#2a3038",
          borderRadius: 6,
          fontSize: 14,
        },
      }}
    >
      <AntdApp>
        <QueryClientProvider client={queryClient}>{children}</QueryClientProvider>
      </AntdApp>
    </ConfigProvider>
  );
}

