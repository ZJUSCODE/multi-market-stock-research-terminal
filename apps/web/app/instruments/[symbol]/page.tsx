import { InstrumentDashboard } from "@/components/instrument-dashboard";
import { TerminalShell } from "@/components/terminal-shell";

export default async function InstrumentPage({
  params,
}: {
  params: Promise<{ symbol: string }>;
}) {
  const { symbol } = await params;

  return (
    <TerminalShell title={symbol} subtitle="分时、K线、解释因子与基本面快照">
      <InstrumentDashboard symbol={symbol} />
    </TerminalShell>
  );
}

