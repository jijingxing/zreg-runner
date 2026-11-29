# 本地環境運行指南

同一份代碼在 **GitHub Actions / 任意本地 Linux（VPS、盒子、工作站）** 都能跑。區別只在環境變量來源：Actions 走 secrets，本地走倉庫根 `.env`（不進 git）。

## 1. 依賴

```bash
# Python >= 3.10
pip install websockets numpy pillow

# chrome + Xvfb（Debian/Ubuntu；有真桌面可不裝 Xvfb，跑時設 ZREG_REAL_DISPLAY=1）
apt install -y chromium xvfb   # 或 google-chrome-stable
```

## 2. 配置

```bash
cp .env.example .env && chmod 600 .env
# 填 ZREG_PW / ZREG_EMAIL_DOMAIN / CLOUDMAIL_EMAIL / CLOUDMAIL_PASSWORD
# 可選 COLLECTOR_URL/COLLECTOR_TOKEN：產物推送 collector（VPS 本地可直接 http://127.0.0.1:18731）
```

## 3. 預檢 + 跑

```bash
python3 doctor.py --net          # 依賴/配置/內存/collector/代理池一次查齊
python3 actions_reg.py --target 5 --lanes 1
```

- 產物默認落倉庫根：`accounts.jsonl` / `actions_state.json` / `actions_reg.log`（git 忽略）
- 設了 COLLECTOR_URL 則同時推送 collector（與 Actions 完全同路徑）

## 4. 內存紅線（小機器必看）

每條 lane = Xvfb + chrome + dragd ≈ **300-450MB**。
可用內存 < 400MB 時只跑 `--lanes 1`，並建議套 cgroup 限額防止拖垮同機服務：

```bash
systemd-run --scope -p MemoryMax=500M \
  python3 -u actions_reg.py --target 1 --rounds-max 6 --lanes 1
```

超限只會殺註冊棧自身（OOM 命中 cgroup 內最大進程 = chrome），不連坐別的服務。

## 5. 出口說明

- 全部 z.ai 流量走**免費代理池**（`zreg/proxy_pool.py` 驗活），本機 IP 不消耗 signup:ip 配額
- CloudMail 直連；阿里 CDN 走 bypass 直連（分號分隔的 `--proxy-bypass-list`）
- 盒子家寬 CN 出口模式（lane_relay）見 `services/lane_relay.py` 頭註釋

## 6. 環境變量速查

| 變量 | 作用 | 默認 |
|---|---|---|
| `ZREG_PW` / `ZREG_EMAIL_DOMAIN` | 賬號密碼/收信域名 | 無（必填） |
| `CLOUDMAIL_EMAIL` / `CLOUDMAIL_PASSWORD` | CloudMail 管理員 | 無（必填） |
| `COLLECTOR_URL` / `COLLECTOR_TOKEN` | 產物推送 | 空=只落本地 |
| `--target` / `--lanes` | 每進程目標數 / 並行 lane | 10 / 1 |
| `CHROME_EXTRA` | chrome 附加參數 | 空（root 跑加 `--no-sandbox`） |
| `DISPLAY_NUM` | Xvfb 顯示號 | 98 |
| `ZREG_PROFILE_DIR` | persistent profile 位置 | /tmp/zreg-profile-<pid> |
| `ZREG_REAL_DISPLAY` | 用真桌面（跳過 Xvfb） | 空 |
| `ZREG_RELAY_HOST` / `ZREG_RELAY_LANES_FILE` | 走遠端 lane_relay 出口 | 空=本地免費代理池 |
| `ZREG_ACCT_BUDGET` / `ZREG_LOAD_BUDGET` | 單號/加載時限（秒） | 0 / 45 |
| `ZREG_TRACK_S` | 拖動速度段 | 內置 |
| `ZREG_VAR` | 數據根（服務用） | /root/zai-reg/var |
