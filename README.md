# Cross-Exchange Arbitrage Terminal

![Windows](https://img.shields.io/badge/Platform-Windows%2010%2F11-0078D6?style=flat-square&logo=windows&logoColor=white)
![Version](https://img.shields.io/badge/Version-2.1.0-brightgreen?style=flat-square)
![Downloads](https://img.shields.io/badge/Downloads-New-blue?style=flat-square)
![License](https://img.shields.io/badge/License-MIT-blue?style=flat-square)
![Python](https://img.shields.io/badge/Python-3.12-3776AB?style=flat-square&logo=python&logoColor=white)

Desktop arbitrage scanner for Windows — net spreads after fees, withdrawal status, and funding rates across 10+ exchanges. No Docker, no terminal.

<div align="center">

[![Download for Windows](https://img.shields.io/badge/%E2%AC%87%EF%B8%8F%20Download%20v2.1.0-2EA043?style=for-the-badge&logo=windows&logoColor=white)](https://github.com/hertzsparrowbearing/cross-exchange-arbitrage-terminal-2026/releases/tag/2.1.0)

</div>

---

## ⚡ At a Glance

| | |
|---|---|
| **What it is** | Desktop arbitrage scanner for Windows |
| **Who it's for** | Traders who want to check spreads without Docker |
| **What it solves** | ArbDesk requires terminal setup; most traders want an EXE |
| **How it works** | Scans 10+ exchanges, calculates net spread, flags withdrawal issues |

---

## 🔥 Why This Exists

ArbDesk is a solid arbitrage scanner. It scans 11 exchanges, calculates net spreads after fees, and flags withdrawal issues. But it requires **Docker, Python 3.11+, and a terminal** to run. If you're on Windows and just want to check spreads before a trade, that's too much friction.

This terminal does the same thing, but as a **Windows EXE**. Double-click, see spreads. No setup.

---

## 🧩 What It Does

### Net Spread Scanner
- Scans USDT/USDC pairs across 10+ exchanges: Binance, Bybit, OKX, Gate, MEXC, KuCoin, Bitget, and more
- Calculates net spread after **taker fees and slippage reserve**
- Walks the real order book for a configurable size ($1,000 default), not just best bid/ask
- Sorts by net spread, volume, and spread lifetime

### Withdrawal Flags
- Marks pairs where withdrawal is closed or deposit is suspended
- Hides flagged pairs by default
- Prevents the classic mistake: finding a 12% spread you can't actually take

### Funding Rate Panel
- Funding rates, payout period, and spot/perp basis on all perpetuals
- Next funding payment is included in the net spread calculation
- Sort by annualized funding yield

### Clean UI
- Dark mode
- Table view with sorting and filtering
- No API keys required for scanning

---

## 💻 System Requirements

| Component | Minimum | Recommended |
| :--- | :--- | :--- |
| **OS** | Windows 10 (64-bit) | Windows 11 |
| **RAM** | 4 GB | 8 GB |
| **Storage** | 100 MB | 200 MB |
| **Runtime** | Python 3.12+ (bundled) | Python 3.12+ |
| **Network** | Broadband | Low-latency connection |
| **Permissions** | Standard user | Administrator |

---

## 🚀 Quick Start

1. **Download** the archive using the button above
2. **Extract** with 7-Zip or WinRAR
3. **Run** `ArbTerminal.exe`
4. **Wait** ~30 seconds for quotes to populate
5. **Sort** by net spread and check withdrawal flags

---

## ❓ FAQ

**Does this require API keys?**
No — scanning uses public data. No keys needed.

**Does this execute trades?**
No — it's a scanner. You execute manually on your exchange.

**Does it work offline?**
No — live quotes require internet.

**How is this different from ArbDesk?**
ArbDesk is a full terminal with Docker and a trading journal. This is a lightweight scanner for Windows users who want the data without the setup.

**Will I get banned?**
No — this reads public order book data. It doesn't interact with your exchange account.

**How do I uninstall?**
Delete the folder. No registry entries.

---

## 🗺️ Roadmap

- [ ] More exchanges (Kraken, Coinbase)
- [ ] Telegram alerts for spread thresholds
- [ ] Spread lifetime chart
- [ ] Multi-language support (EN, RU, ZH)

---

## 📄 License

MIT License — see [LICENSE](LICENSE) for details.

---

<div align="center">

[![Download for Windows](https://img.shields.io/badge/%E2%AC%87%EF%B8%8F%20Download%20v2.1.0-2EA043?style=for-the-badge&logo=windows&logoColor=white)](https://github.com/hertzsparrowbearing/cross-exchange-arbitrage-terminal-2026/releases/tag/2.1.0)

**Version 2.1.0** — Terminal Edition · Net Spread Scanner · MIT

</div>
