"""Hourly oversold mean-reversion bot for the bars-replay/v1 protocol.

The harness greets the bot with a hello line, then sends one batch per
hourly bar; each batch carries every symbol's latest bar plus the paper
account. For every batch the bot replies with a list of orders (possibly
empty) echoing the batch seq. Orders decided on one bar fill at the next
bar's open, so the strategy only ever uses closes it has already seen.

Strategy: per symbol, Wilder RSI(14) over hourly closes. A symbol whose
RSI falls under 30 is treated as oversold and held at a target weight of
14% of equity; once its RSI recovers above 50 the position is closed.
Seven symbols at 14% caps gross exposure near 98% in a broad washout,
while a calm or rising market mostly sits in cash. Rebalancing only
happens when a position drifts more than 3% of equity from target, which
keeps fees (10 bps plus slippage and pool impact) from eating the edge.

Guardrail fallback: the competition wants at least 8 trades. If 44
tradable batches pass with fewer than 8 orders sent (a market that never
got oversold), the bot buys a 10%-of-equity base position in every
symbol, and later trims one symbol so the trade count clears the bar.

Everything is deterministic: no clock, no randomness, no environment, no
network. Symbols are always processed in sorted order.
"""

import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "vendor"))
import makefun_bars

RSI_PERIOD = 14
RSI_ENTER = 30.0
RSI_EXIT = 50.0
TARGET_BPS = 1400          # 14% of equity per held symbol
FALLBACK_BPS = 1000        # 10% base position from the fallback
DRIFT_BPS = 300            # rebalance only past 3% of equity drift
MIN_NOTIONAL = 1_000_000   # quote units (1 USDC)
BUY_SLIPPAGE_BPS = 250
SELL_SLIPPAGE_BPS = 1000
FALLBACK_AFTER = 44        # tradable batches before the fallback arms
FALLBACK_TRIM_AFTER = 64   # batch at which one base position is trimmed

closes = {}        # symbol -> list of hourly closes (ints, price_scale units)
held = {}          # symbol -> bool, the RSI latch
orders_sent = 0
tradable = 0
fallback_on = False
fallback_trimmed = False


def rsi14(values):
    """Wilder RSI over the close series, or None before enough bars."""
    if len(values) <= RSI_PERIOD:
        return None
    gains = 0.0
    losses = 0.0
    for i in range(1, RSI_PERIOD + 1):
        move = values[i] - values[i - 1]
        if move > 0:
            gains += move
        else:
            losses -= move
    gains /= RSI_PERIOD
    losses /= RSI_PERIOD
    for i in range(RSI_PERIOD + 1, len(values)):
        move = values[i] - values[i - 1]
        gains = (gains * (RSI_PERIOD - 1) + max(move, 0)) / RSI_PERIOD
        losses = (losses * (RSI_PERIOD - 1) + max(-move, 0)) / RSI_PERIOD
    if losses == 0:
        return 100.0
    return 100.0 - 100.0 / (1.0 + gains / losses)


def on_batch(state, batch):
    global orders_sent, tradable, fallback_on, fallback_trimmed
    for bar in batch["bars"]:
        closes.setdefault(bar["symbol"], []).append(int(bar["c"]))
    if state.warming_up:
        return []
    tradable += 1

    symbols = sorted(state.symbols)
    rsi = {}
    for symbol in symbols:
        value = rsi14(closes.get(symbol, []))
        rsi[symbol] = value
        if value is not None:
            if value < RSI_ENTER:
                held[symbol] = True
            elif value > RSI_EXIT:
                held[symbol] = False

    if not fallback_on and tradable >= FALLBACK_AFTER and orders_sent < 8:
        fallback_on = True
    trim_symbol = None
    if fallback_on and not fallback_trimmed and tradable >= FALLBACK_TRIM_AFTER \
            and orders_sent < 8:
        # One extra sell so the trade count clears the minimum bar.
        candidates = [s for s in symbols if not held.get(s)]
        if candidates:
            trim_symbol = candidates[-1]
            fallback_trimmed = True

    equity = state.equity
    drift = DRIFT_BPS * equity // 10_000
    sells = []
    buys = []
    for symbol in symbols:
        target_bps = TARGET_BPS if held.get(symbol) else 0
        if fallback_on and symbol != trim_symbol:
            target_bps = max(target_bps, FALLBACK_BPS)
        target = target_bps * equity // 10_000
        holding = state.positions.get(symbol)
        current = state.value(symbol, holding.qty) if holding else 0
        delta = target - current
        if abs(delta) <= drift:
            continue
        if delta < 0 and holding:
            # Sell the excess: qty proportional to the value to shed.
            qty = holding.qty * (-delta) // current if current > 0 else holding.qty
            if qty > 0 and -delta >= MIN_NOTIONAL:
                sells.append({"side": "sell", "symbol": symbol, "qty": qty,
                              "max_slippage_bps": SELL_SLIPPAGE_BPS})
        elif delta > 0:
            buys.append((rsi[symbol] if rsi[symbol] is not None else 99.0,
                         symbol, delta))

    # Buys are funded by cash on hand only; sell proceeds from this same
    # reply do not fund them. Most oversold symbols get cash first.
    orders = list(sells)
    cash = state.cash
    for _, symbol, delta in sorted(buys):
        spend = min(delta, cash, state.weight_room(symbol))
        if spend < MIN_NOTIONAL:
            continue
        orders.append({"side": "buy", "symbol": symbol,
                       "notional_quote_units": spend,
                       "max_slippage_bps": BUY_SLIPPAGE_BPS})
        cash -= spend
    # Never exceed the harness cap on orders per bar.
    cap = state.hello["caps"]["max_orders_per_bar"]
    orders = orders[:cap]
    orders_sent += len(orders)
    return orders


if __name__ == "__main__":
    makefun_bars.run(on_batch)
