# zai-reg — z.ai 批量註冊統一項目

> 2026-11-29 起把原本散在 `/root/zregwork`（VPS 服務/核心包）與 `/www/captcha-lab`（Actions 開發庫/collector/工具/數據）的兩攤東西**整合為這一個倉庫**。
> 同一份代碼三處運行：**GitHub Actions（主力）／本地任意 Linux（見 LOCAL.md）／盒子 fallback（box/）**。

## 佈局

```
zai-reg/
├── actions_reg.py            # 全自動註冊+當場激活 主入口（本地/Actions 通用）
├── claim_reg.py              # 補領 Start Plan 入口（配合 collector /pull 派發）
├── doctor.py                 # 本地環境預檢
├── zreg/                     # 核心包
│   ├── config.py             #   路徑/憑證單一來源（自動載入 .env，環境變量優先）
│   ├── reg_loop.py           #   單輪註冊：開題→洞檢測(blur-NCC)→human_track 軌跡→T001→signup
│   ├── dragd2.py             #   CDP 橋（HTTP /eval /tabs /dragto3；可作腳本或包內模組運行）
│   ├── human_track.py        #   feedback 變體人類拖動軌跡
│   ├── proxy_pool.py         #   免費代理抓取+驗活（能通 chat.z.ai 才留）
│   ├── mailbox.py / http_box.py   # 激活最小集（stdlib only，代理走當前 lane）
│   ├── http_flow.py          #   [私有] VPS 側純 HTTP 管線（halfauto/revive 用）
│   ├── captcha.py            #   [私有] TokenTrap/NCC（playwright 侧）
│   └── socks_tunnel.py       #   [私有] SSH 隧道 CONNECT 代理
├── services/                 # [私有] VPS 常駐服務（systemd，單元在 etc/systemd/）
│   ├── collector.py          #   產物回收 18731（accounts/state/cred/plan/live/dbg 六路落盤）
│   ├── lane_relay.py         #   盒子 lane 出口中繼 19410-19425 + 開放代理池
│   └── halfauto_server.py    #   半自動收尾 API 8443（legacy）
├── tools/                    # [私有] VPS 側工具
│   ├── claim_all.py / claim_oauth.py / claim_pending.py   # 補收/補激活三件套
│   ├── revive5_one_v2.py + claim_revive.py                # 老號補領配方（需盒子 CN 出口）
│   ├── check_plan.py         #   dragd plan_offsets 離線驗證
│   └── sync_pool.py          #   憑證入 zcode2api 池 + reload
├── box/                      # [私有] 盒子 jingawa v2 管線快照（機器側代碼，隧道恢復後同步回盒子）
├── .github/workflows/        # register（每日 3 輪，錯開整點）/ claim-plan / probe-direct / debug-stack
├── etc/systemd/ etc/nginx/   # 服務單元與 nginx 配置備份
├── docs/                     # HANDOVER.md（v3 交接）、CLAIM_POSTMORTEM
├── var/                      # 運行數據（git 忽略）
│   ├── accounts.jsonl        #   註冊流水（權威計數）
│   ├── state/accounts/       #   每號 state JSON（collector zreg 落點）
│   ├── state/revive_state/   #   revive 配方數據
│   ├── state/collector_token halfauto_* noplan.json plan_*.json*
│   ├── proxies/              #   lane_relay 池數據 pool.json/lanes.json/relay.log
│   ├── live/ dbg/            #   job 心跳日誌 / 洞檢測失敗現場
│   └── _archive/             #   歷史歸檔（原兩目錄 _archive 合併，restore_*.sh 可還原）
├── .public                   # 公開庫推送鏡像（git 忽略；由 sync_public.sh 維護）
└── sync_public.sh            # 私有庫 → 公開庫同步（.publicignore 過濾 + 憑據硬閘）
```

標 [私有] 的部分只進私有庫 `jijingxing/zreg-actions`，公開庫 `jijingxing/zreg-runner`（跑 Actions）只拿到管線子集。

## 服務（VPS）

| 服務 | systemd | 端口 | 說明 |
|---|---|---|---|
| collector | `zreg-collector` | 18731（nginx TLS 前置） | Actions 產物回收；`/health` `/pull` |
| lane_relay | `zreg-lane-relay` | 19410-19425 | 盒子 lane 出口中繼（MemoryMax=160M） |
| halfauto | `zreg-halfauto` | 8443/TLS | 半自動收尾 API（legacy，長期空閒） |

## 常用命令

```bash
# 註冊（本地）：預檢 → 跑
python3 doctor.py --net
python3 actions_reg.py --target 10 [--lanes 2]

# 補領 / 補收
python3 claim_reg.py                       # Actions 上跑（collector 派發）
python3 tools/claim_all.py [--net]         # VPS：離線回池 + 走代理補 oauth
python3 tools/claim_pending.py --limit 8   # VPS：掃 CloudMail 補激活

# 服務
systemctl status zreg-collector zreg-lane-relay zreg-halfauto
bash sync_public.sh "msg"                  # 私有/公開兩庫一起推

# 觀測
wc -l var/accounts.jsonl                   # 註冊總數（權威）
tail -f var/live/job-*.log                 # Actions 心跳
tail -30 var/proxies/relay.log             # lane 池健康
```

## 配額模型（實測 2026-11-22，詳情 docs/HANDOVER.md）

- `signup:ip`（z.ai 429）：~12-20 個/14h/IP → 每代理 ~16 號自動輪換
- WAF 405（阿里層）：同上觸發輪換；F0xx streak=6 / 基礎錯誤 streak=3 自愈
- 滑塊通過率 ~40%（失敗只浪費一輪，不傷號）；無效 token ~20% 由 resend_email 自癒

## 維護備忘

- **relay.log 輪轉**：`cp var/proxies/relay.log var/_archive/relay_full_$(date +%Y%m%d).log && truncate -s 0 var/proxies/relay.log`
- **憑證**：`.env`（600）本地用；Actions 用 repo secrets；collector token 在 `var/state/collector_token`
- **還原歸檔**：`bash var/_archive/<來源>/restore_*.sh`（清單 MANIFEST_*.tsv）
