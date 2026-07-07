# 多市场股票预测终端 V1

单用户、本地浏览器优先的多市场研究交易终端。当前仓库提供一个可运行的 V1 骨架：

- `apps/web`: Next.js + React + Ant Design 终端前端
- `services/api`: FastAPI REST API，读取 worker 回写的终端快照并处理用户写操作
- `services/worker`: 真实数据采集、标准化、信号生成和快照回写
- `storage`: 本地 DuckDB / Parquet / 运行态数据目录

## 本地启动

1. 复制环境文件
   ```powershell
   Copy-Item .env.example .env
   ```
   然后把 `.env` 里的 `TUSHARE_TOKEN` 改成你的 token。
2. 启用 pnpm
   ```powershell
   corepack enable
   corepack prepare pnpm@10.18.1 --activate
   ```
3. 安装前端依赖
   ```powershell
   corepack pnpm install
   ```
4. 安装 Python 依赖
   ```powershell
   python -m pip install -r services/api/requirements.txt
   python -m pip install -r services/worker/requirements.txt
   ```
5. 启动 worker
   ```powershell
   python services/worker/app/main.py
   ```
6. 启动 API
   ```powershell
   python -m uvicorn app.main:app --app-dir services/api --reload --port 8000
   ```
7. 启动前端
   ```powershell
   corepack pnpm --dir apps/web dev --port 3000
   ```

打开 `http://localhost:3000`。

## 一键开发

```powershell
npm run dev
```

这会同时启动 `worker + api + web`。worker 启动时会先做一轮全量刷新，再进入定时调度。

## Docker Compose

```powershell
docker compose up --build
```

## 测试

```powershell
npm run typecheck:web
python -m pytest services/api/tests
python -m pytest services/worker/tests
npm run test:e2e
```
