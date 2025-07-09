from lib.object import BankInfo
from typing import List

TARGET_BANKS: List[BankInfo] = [
    BankInfo(
        "004",
        "台灣銀行",
        "https://rate.bot.com.tw/xrt?Lang=zh-TW",
    ),
    BankInfo(
        "700",
        "中華郵政",
        "https://freeipost.post.gov.tw/pstacce/query2.html",
    ),
    BankInfo(
        "701",
        "台灣企銀",
        "https://www.tcb.com.tw/tw/personal/deposit/foreign-exchange-rates/foreign-exchange-rates.html",
    ),
    BankInfo(
        "807",
        "永豐銀行",
        "https://bank.sinopac.com/MMA8/bank/html/rate/bank_ExchangeRate.html",
    ),
    BankInfo(
        "822",
        "中國信託",
        "https://www.ctbcbank.com/twrbo/zh_tw/dep_index/dep_ratequery/dep_foreign_rates.html",
    ),
    BankInfo(
        "827",
        "國泰世華",
        "https://www.cathaybk.com.tw/cathaybk/personal/product/deposit/currency-billboard/",
    ),
]
