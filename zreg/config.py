#!/usr/bin/env python3
"""zreg.config — 路徑 / 憑證單一來源。

優先級：進程環境變量 > 倉庫根 .env（不進 git）> 這裡的默認值。
GitHub Actions runner 不帶 .env，靠 workflow secrets 注入環境變量，不受影響。
"""
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))   # 倉庫根
VAR = os.environ.get('ZREG_VAR', os.path.join(ROOT, 'var'))

# ---- .env 載入（setdefault：真環境變量優先）----
_ENV = os.path.join(ROOT, '.env')
if os.path.isfile(_ENV):
    with open(_ENV, encoding='utf-8') as _f:
        for _l in _f:
            _l = _l.strip()
            if _l and not _l.startswith('#') and '=' in _l:
                _k, _v = _l.split('=', 1)
                os.environ.setdefault(_k.strip(), _v.strip())


def _tk():
    """collector token：env 優先，否則讀 var/state/collector_token（VPS 本地跑法）。"""
    t = os.environ.get('COLLECTOR_TOKEN', '')
    if t:
        return t
    p = os.path.join(VAR, 'state', 'collector_token')
    try:
        return open(p, encoding='utf-8').read().strip()
    except OSError:
        return ''


# ---- 常用路徑 ----
ACCOUNTS_JSONL = os.environ.get('ZREG_ACCT_JSONL', os.path.join(VAR, 'accounts.jsonl'))
STATE_ACCOUNTS = os.environ.get('ZREG_STATE_ACCOUNTS', os.path.join(VAR, 'state', 'accounts'))
REVIVE_STATE = os.path.join(VAR, 'state', 'revive_state')
CRED_POOL = os.environ.get('ZREG_CRED_POOL', '/root/.zcode/v2/credentials.json.d')
COLLECTOR_URL = os.environ.get('COLLECTOR_URL', '')
COLLECTOR_TOKEN = _tk()
ZREG_PW = os.environ.get('ZREG_PW', '')
EMAIL_DOMAIN = os.environ.get('ZREG_EMAIL_DOMAIN', '')
