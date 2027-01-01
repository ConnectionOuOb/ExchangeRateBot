# ExchangeRateBot

公開されている台湾の銀行公示レートを取得し、比較表を表示するコマンドラインツールです。

- [English](en-US.md)
- [繁體中文](zh-TW.md)
- [README](../README.md)

## 目的

ExchangeRateBot はニュー台湾ドル建ての外国為替公示レートを取得し、銀行間の比較表を出力します。取引の発注、ネットバンキングへのログイン、ボット対策の回避は行いません。

## 対応ソース

| 銀行 | コード | 取得方法 |
| --- | --- | --- |
| 台湾銀行 | 004 | 公式 CSV。失敗時は HTML 掲示板 |
| 永豊銀行 | 807 | 公式の公開リミタンスフィード |
| 国泰世華銀行 | 013 | 公開掲示板 HTML のスポットレート |
| 中華郵政 | 700 | 静的 HTML にレートがないため取得不可と表示 |
| 中国信託銀行 | 822 | 公開ページが表を返さない場合あり |

台湾銀行の CSV ではスポットを優先し、スポットが無い場合は現金レートを使います。国泰世華の銀行コードは `013` です。永豊は JSONP と JSON の両方を解析し、HTML のメンテナンス告知はレートなしとして扱います。

レートは `Decimal` で保持します。照会時刻は台湾時間（UTC+8）です。

## インストール

```bash
git clone https://github.com/ConnectionOuOb/ExchangeRateBot.git
cd ExchangeRateBot
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

Python 3.11 以上が必要です。

## コマンド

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

| オプション | 説明 |
| --- | --- |
| `-b`, `--banks` | `taiwan`、`sinopac`、`cathay`、`post`、`ctbc`。既定はすべて |
| `-c`, `--currencies` | 3 文字の ISO コード |
| `-o`, `--output` | CSV の出力先 |
| `-s`, `--save` | UTC+8 の時刻で CSV を自動命名 |
| `--timeout` | HTTP タイムアウト秒。0 より大きく 60 以下。既定は 15 |
| `-q`, `--quiet` | 表を出さない |
| `-v`, `--verbose` | 詳細ログ |
| `--log-level` | ログレベル |
| `--log-file` | ログファイル。指定時のみ作成 |
| `--no-color` | ANSI 色を無効化 |
| `--show-single` | 1 行だけの比較も表示 |

`--output` と `--save` は同時に使えません。

## 出力と終了コード

比較表の最良買値は銀行買値が最も高い行、最良売値は銀行売値が最も安い行です。IDR の `0.00138` のような小さい値も丸めずに表示します。CSV では数式として解釈され得る先頭文字を無害化します。

| コード | 意味 |
| --- | --- |
| 0 | 1 行以上のレート取得に成功し、保存指定時は保存も成功 |
| 1 | 全銀行失敗、または CSV 保存失敗 |
| 2 | コマンドライン引数が不正 |
| 130 | Ctrl+C で中断 |

## セキュリティ

- HTTPS のみ、TLS 検証あり、ホスト許可リスト、リダイレクト先も検査
- 応答サイズとタイムアウトを制限
- HTTP 404 などは再試行しない
- API キーやボットトークンは使わない
- 依存パッケージは `requirements.txt` でバージョンとハッシュを固定

## テスト

```bash
pip install -r requirements-dev.txt
python -m pytest -q
python -m ruff check .
python main.py --help
```

単体テストは HTTP をモックし、銀行サイトへ接続しません。

## ライセンス

MIT。[LICENSE](../LICENSE) を参照してください。
