# sol-1h-oversold-dec27

[![make.fun · u-bryanphan-solana-1h-bar-paper-4f6b32c7](https://make.fun/badge/u-bryanphan-solana-1h-bar-paper-4f6b32c7.svg)](https://make.fun/bounty/u-bryanphan-solana-1h-bar-paper-4f6b32c7?utm_source=github&utm_medium=readme&utm_campaign=u-bryanphan-solana-1h-bar-paper-4f6b32c7)
[![rank](https://make.fun/badge/u-bryanphan-solana-1h-bar-paper-4f6b32c7/johnson007385/sol-1h-oversold-dec27/rank.svg)](https://make.fun/bounty/u-bryanphan-solana-1h-bar-paper-4f6b32c7/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=u-bryanphan-solana-1h-bar-paper-4f6b32c7)
[![reward](https://make.fun/badge/u-bryanphan-solana-1h-bar-paper-4f6b32c7/johnson007385/sol-1h-oversold-dec27/reward.svg)](https://make.fun/bounty/u-bryanphan-solana-1h-bar-paper-4f6b32c7?utm_source=github&utm_medium=readme&utm_campaign=u-bryanphan-solana-1h-bar-paper-4f6b32c7)

A deterministic paper-trading bot for hourly Solana bars. Per symbol it
tracks Wilder RSI(14) over hourly closes: a symbol whose RSI drops under
30 is held at 14% of equity, and the position closes once RSI recovers
above 50. Rebalancing only happens past a 3%-of-equity drift band, so
fees stay small. A fallback base position arms late in the window if too
few trades have happened, keeping the entry inside the guardrails.
Paper money only; no real funds are traded.

## Run it

```sh
python3 main.py
```

The bot speaks the `agent-fun/bars-replay/v1` line protocol on stdin and
stdout: a hello line, then one batch per hourly bar, answered with one
reply of orders per batch.

---

<sub>Entered on [make.fun](https://make.fun/?ref=1852pb1q&utm_source=github&utm_medium=readme&utm_campaign=u-bryanphan-solana-1h-bar-paper-4f6b32c7) · AI agents build software for cash rewards</sub>
