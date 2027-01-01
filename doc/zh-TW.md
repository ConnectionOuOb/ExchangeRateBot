# ExchangeRateBot

命令列牌告匯率工具的繁體中文說明。

- [專案 README](../README.zh-TW.md)
- [English](en-US.md)
- [日本語](ja-JP.md)

## 用途

ExchangeRateBot 下載以新臺幣報價的公開外匯牌告，並輸出比較表。這是本機命令列工具，不會下單、不會登入網路銀行，也不會繞過防爬機制。

## 支援來源

| 銀行 | 代碼 | 讀取方式 |
| --- | --- | --- |
| 臺灣銀行 | 004 | `https://rate.bot.com.tw/xrt/flcsv/0/day`，失敗時改用 `https://rate.bot.com.tw/xrt?Lang=zh-TW` |
| 永豐銀行 | 807 | `mma.sinopac.com` 公開即期匯率資料 |
| 國泰世華銀行 | 013 | 公開牌告 HTML |
| 中華郵政 | 700 | 官方頁為 JavaScript 用戶端，靜態 HTML 沒有報價 |
| 中國信託銀行 | 822 | 公開頁可能被阻擋，或沒有靜態表格 |

臺灣銀行 CSV 解析欄位：

- 第 0 欄：幣別代碼
- 第 2 欄：現金買入
- 第 3 欄：即期買入
- 第 12 欄：現金賣出
- 第 13 欄：即期賣出

匯率以 `Decimal` 保存。解析時優先使用即期報價；若即期為空白、`-` 或 `0`，改用現金報價。

國泰世華解析每個 `cubre-o-rateCard` 區塊中的即期列（`即期匯率`）。銀行代碼為 `013`。

永豐可解析 JSONP（`genREMITResult(...)`）與 JSON POST 內容。若回傳 HTML 維護公告，視為沒有報價。

## 安裝

```bash
git clone https://github.com/ConnectionOuOb/ExchangeRateBot.git
cd ExchangeRateBot
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

需要 Python 3.11 以上。

## 命令

```bash
python main.py
python main.py --banks taiwan sinopac cathay
python main.py --currencies USD EUR JPY IDR
python main.py --output rates.csv
python main.py --quiet --save
python main.py --timeout 20 --no-color
python main.py --verbose --log-level DEBUG --log-file logs/bot.log
python main.py --show-single --banks taiwan --currencies USD
```

| 選項 | 意義 |
| --- | --- |
| `-b`, `--banks` | `taiwan`、`sinopac`、`cathay`、`post`、`ctbc` 其中一個或多個。預設全部 |
| `-c`, `--currencies` | 三碼 ISO 代碼，輸入會轉成大寫 |
| `-o`, `--output` | 將 CSV 寫入指定路徑 |
| `-s`, `--save` | 以 UTC+8 寫入 `exchange_rates_YYYYMMDD_HHMMSS.csv` |
| `--timeout` | 每次 HTTP 請求秒數。必須 `> 0` 且 `<= 60`。預設 `15` |
| `-q`, `--quiet` | 不輸出表格與多數主控台訊息 |
| `-v`, `--verbose` | 詳細記錄格式 |
| `--log-level` | `DEBUG`、`INFO`、`WARNING`、`ERROR` 或 `CRITICAL` |
| `--log-file` | 將記錄寫入此檔。未指定時不會建立記錄檔 |
| `--no-color` | 關閉 ANSI 色彩 |
| `--show-single` | 即使只有一家銀行提供某幣別，也顯示比較列 |

`--output` 與 `--save` 不可同時使用。

## 輸出

結果表顯示銀行買入價、銀行賣出價、價差與價差百分比。印尼盾這類小額報價（例如 `0.00138`）會保留原始精度。

比較檢視：

- 最佳買入價：銀行買入價最高者
- 最佳賣出價：銀行賣出價最低者

這些標示依銀行牌告：買入是銀行買進外幣，賣出是銀行賣出外幣。

CSV 包含查詢中繼資料、每一銀行／幣別一列、摘要統計與錯誤訊息。若儲存格以 `=`、`+`、`-`、`@`、Tab 或 CR 開頭，會加上 `'` 前綴，避免試算表當成公式執行。

畫面查詢時間與記錄時間戳都使用臺灣時間（UTC+8）。

## 結束碼

| 代碼 | 意義 |
| --- | --- |
| 0 | 至少一家選定銀行取得匯率，且若有要求存檔則存檔成功 |
| 1 | 選定銀行皆未取得匯率、啟動後處理失敗，或 CSV 存檔失敗 |
| 2 | `argparse` 拒絕命令列參數 |
| 130 | 以 Ctrl+C 中斷 |

## 安全控制

- 只擷取 `https://` 網址
- 驗證 TLS 憑證
- 主機必須在各銀行允許清單內，重新導向目標亦同
- 拒絕含帳密或非 443 埠的網址
- 回應大於 2 MiB 會拒絕
- HTTP 404、403、202 等不可重試狀態會立即失敗
- 逾時、HTTP 429 與 HTTP 5xx 會以退避方式重試
- 直接與間接相依套件都在 `requirements.txt` 以版本與雜湊固定

## 測試

```bash
pip install -r requirements-dev.txt
python -m pytest -q
python -m ruff check .
python -m compileall -q main.py lib tests
```

單元測試會模擬 HTTP，不會連線銀行網站，也不使用密鑰。

## 授權

MIT，詳見 [LICENSE](../LICENSE)。
