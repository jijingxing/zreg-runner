#!/usr/bin/env python3
"""doctor.py — 本地環境預檢（跑註冊前先過一遍，缺什麼補什麼）。

用法: python3 doctor.py [--net]
  --net  追加網絡項：collector 連通 + 免費代理池抽樣驗活
"""
import os
import shutil
import sys

BASE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, BASE)

if os.path.isfile(f'{BASE}/.env'):
    for _l in open(f'{BASE}/.env'):
        if '=' in _l and not _l.lstrip().startswith('#'):
            _k, _v = _l.strip().split('=', 1)
            os.environ.setdefault(_k, _v)

OK, WARN, BAD = '[ok]', '[!!]', '[--]'
issues = 0


def check(name, ok, detail='', warn_only=False):
    global issues
    mark = OK if ok else (WARN if warn_only else BAD)
    if not ok and not warn_only:
        issues += 1
    print(f'  {mark} {name:<28} {detail}')


print('== doctor: zai-reg 本地環境預檢 ==')

# 1. Python
v = sys.version_info
check('python >= 3.10', v >= (3, 10), f'{v.major}.{v.minor}.{v.micro}')

# 2. 依賴
for mod in ('numpy', 'PIL', 'websockets'):
    try:
        __import__(mod)
        check(f'import {mod}', True, getattr(__import__(mod), '__version__', ''))
    except ImportError as e:
        check(f'import {mod}', False, f'pip install {mod}: {e}')

# 3. chrome / Xvfb
chrome = shutil.which('google-chrome') or shutil.which('google-chrome-stable') \
    or shutil.which('chromium') or shutil.which('chromium-browser')
check('chrome 二進位', bool(chrome), chrome or '裝 google-chrome 或 chromium')
xvfb = shutil.which('Xvfb')
check('Xvfb', bool(xvfb), xvfb or 'apt install xvfb（或有真桌面可不裝，設 ZREG_REAL_DISPLAY=1）')

# 4. 配置（.env 或環境變量）
for key in ('ZREG_PW', 'ZREG_EMAIL_DOMAIN', 'CLOUDMAIL_EMAIL', 'CLOUDMAIL_PASSWORD'):
    check(f'配置 {key}', bool(os.environ.get(key)), '來自 .env 或環境變量')
if os.environ.get('COLLECTOR_URL'):
    check('配置 COLLECTOR_URL', True, '產物將推送 collector')
else:
    check('配置 COLLECTOR_URL', True, '未設 → 產物只落本地', warn_only=True)

# 5. 內存/磁盤（chrome 跑棧至少要 ~400MB 可用）
try:
    with open('/proc/meminfo') as f:
        mi = {l.split(':')[0]: int(l.split()[1]) for l in f if ':' in l}
    avail_mb = mi['MemAvailable'] // 1024
    check('內存可用 >= 400MB', avail_mb >= 400, f'{avail_mb}MB（不足會 OOM/swap 抖，先騰或減 lane）', warn_only=True)
    st = os.statvfs(BASE)
    free_gb = st.f_bavail * st.f_frsize / 1e9
    check('磁盤可用 >= 1GB', free_gb >= 1, f'{free_gb:.1f}GB', warn_only=True)
except OSError:
    pass

# 6. 核心 import
try:
    from zreg import config  # noqa
    from zreg import reg_loop, dragd2, proxy_pool, mailbox, http_box  # noqa
    check('zreg 包 import', True, 'zreg/ 全模組可用')
except Exception as e:
    check('zreg 包 import', False, repr(e)[:80])

if '--net' in sys.argv:
    print('== 網絡項 (--net) ==')
    url = os.environ.get('COLLECTOR_URL', '')
    if url:
        try:
            import urllib.request
            rq = urllib.request.Request(url.rstrip('/') + '/health', timeout=8)
            if os.environ.get('COLLECTOR_TOKEN'):
                rq.add_header('Authorization', f"Bearer {os.environ['COLLECTOR_TOKEN']}")
            r = urllib.request.urlopen(rq, timeout=8)
            check('collector /health', r.status == 200, f'{url} -> {r.status}')
        except Exception as e:
            check('collector /health', False, repr(e)[:80])
    from zreg.proxy_pool import check as pcheck, fetch_list
    cand = fetch_list()[:30]
    alive = [p for p in map(pcheck, cand) if p]
    check('免費代理池', len(alive) > 0, f'抽樣 {len(cand)} 活 {len(alive)}（活太少換時段再抓）', warn_only=True)

print()
if issues:
    print(f'結果：{issues} 項不達標，先補齊再跑 actions_reg.py')
    sys.exit(1)
print('結果：全部通過 → python3 actions_reg.py --target N [--lanes L]')
