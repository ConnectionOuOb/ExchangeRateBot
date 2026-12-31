# ExchangeRateBot

從台灣銀行公開牌告讀取匯率，並在終端機輸出比較表的命令列工具。

- [English](README.md)
- [繁體中文](README.zh-TW.md)

## 功能

- 台灣銀行：優先使用官方 CSV，失敗時改解析 HTML 牌告
- 永豐銀行：讀取牌告頁使用的公開即期匯率資料
- 國泰世華銀行：解析公開牌告 HTML 的即期匯率
- 中華郵政與中國信託：若公開頁沒有靜態報價，會明確標示無法取得
- 可依銀行或幣別篩選、匯出 CSV、寫入記錄檔

本專案不會繞過防爬機制、登入銀行網站或送出交易。

## 需求

- Python 3.11+
- 可連線至允許清單內的銀行主機

## 安裝

```bash
git clone https://github.com/ConnectionOuOb/ExchangeRateBot.git
cd ExchangeRateBot
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

## 使用方式

```bash
python main.py
python main.py --banks taiwan sinopac cathay
python main.py --currencies USD EUR JPY
python main.py --output rates.csv
python main.py --quiet --save
python main.py --verbose --log-level DEBUG --log-file logs/bot.log
```

| 選項 | 說明 |
| --- | --- |
| `--banks` | `taiwan`、`sinopac`、`cathay`、`post`、`ctbc` |
| `--currencies` | ISO 幣別代碼 |
| `--output` | CSV 路徑 |
| `--save` | 自動命名 CSV |
| `--timeout` | HTTP 逾時秒數 |
| `--quiet` | 不輸出終端表格 |
| `--verbose` | 詳細記錄 |
| `--log-level` | 記錄等級 |
| `--log-file` | 記錄檔路徑 |
| `--no-color` | 關閉 ANSI 色彩 |
| `--show-single` | 即使只有一家銀行也顯示比較列 |

至少一家銀行成功取得匯率時結束碼為 `0`，全部失敗為 `1`，使用者中斷為 `130`。

## 銀行

| 銀行 | 代碼 | 資料來源 |
| --- | --- | --- |
| 臺灣銀行 | 004 | 官方 CSV / HTML 牌告 |
| 永豐銀行 | 807 | 官方公開即期匯率資料 |
| 國泰世華銀行 | 013 | 公開牌告 HTML |
| 中華郵政 | 700 | 靜態頁沒有報價 |
| 中國信託銀行 | 822 | 公開頁可能不回傳表格 |

交易前請以各銀行官網匯率為準。

## 安全

- 僅允許 HTTPS、驗證 TLS、主機允許清單、重新導向主機檢查
- 使用通用 `Mozilla/5.0` User-Agent，因為部分銀行 CDN 會拒絕未知用戶端
- 限制回應大小與逾時
- 不使用 API 金鑰或機器人權杖
- 相依套件版本固定於 `requirements.txt`

## 測試

```bash
python -m unittest discover -s tests -v
python main.py --help
```

現場煙霧測試（臺灣銀行公開 CSV，不含任何密鑰）：

```bash
python main.py --banks taiwan --currencies USD --quiet --no-color
```

## 授權

MIT，詳見 [LICENSE](LICENSE)。
