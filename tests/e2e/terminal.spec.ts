import { expect, test } from "@playwright/test";

test("核心页面可以加载并看到关键内容", async ({ page }) => {
  await page.goto("/signals");
  await expect(page.getByRole("heading", { name: "实时信号台" })).toBeVisible();
  await expect(page.getByRole("link", { name: "AAPL" }).first()).toBeVisible();

  await page.goto("/research");
  await expect(page.getByRole("heading", { name: "回测研究台" })).toBeVisible();
  await expect(page.getByText("累计权益")).toBeVisible();

  await page.goto("/watchlists");
  await expect(page.getByRole("heading", { name: "观察列表" })).toBeVisible();
  await expect(page.getByText("新建自选池")).toBeVisible();

  await page.goto("/paper");
  await expect(page.getByRole("heading", { name: "纸面交易" })).toBeVisible();
  await expect(page.getByText("提交纸面单")).toBeVisible();
});
