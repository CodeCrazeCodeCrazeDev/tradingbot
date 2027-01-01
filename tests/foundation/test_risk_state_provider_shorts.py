"""Regression tests for short-position accounting in PortfolioStateProvider.

A sell that opens a short used to keep a zero cost basis, so the whole sale
notional was reported as realised or unrealised PnL, and a short round trip
never realised its loss. These tests pin the corrected signed average-cost
model and guard the long-side behaviour that was already correct.
"""

from datetime import datetime, timedelta, timezone

import pytest

from trading_bot.foundation.contracts import Fill, Instrument, InstrumentType, OrderSide
from trading_bot.persistence.repositories import SqliteTradingRepository
from trading_bot.risk.state_provider import PortfolioStateProvider

SYMBOL = "EURUSD"


async def fill(repo: SqliteTradingRepository, order_id: str, side: OrderSide, qty: float,
               price: float, when=None, commission: float = 0.0) -> None:
    await repo.record_fill(Fill(
        client_order_id=order_id,
        venue_order_id=f"v-{order_id}",
        instrument=Instrument(SYMBOL, InstrumentType.FX, "paper"),
        side=side,
        quantity=qty,
        price=price,
        commission=commission,
        occurred_at=when or datetime.now(timezone.utc),
    ))


def state(repo: SqliteTradingRepository, observation=None, initial_equity: float = 10000.0):
    return PortfolioStateProvider(repo, initial_equity=initial_equity).portfolio_state(observation)


@pytest.mark.asyncio
async def test_short_opened_yesterday_has_zero_pnl_at_flat_mark(tmp_path):
    repo = SqliteTradingRepository(str(tmp_path / "state.db"))
    yesterday = datetime.now(timezone.utc) - timedelta(days=1)
    await fill(repo, "s1", OrderSide.SELL, 0.1, 50000.0, when=yesterday)

    result = await state(repo, {"symbol": SYMBOL, "price": 50000.0})

    assert result["equity"] == pytest.approx(10000.0)
    assert result["daily_pnl"] == pytest.approx(0.0)  # previously -5000.0 (the whole notional)


@pytest.mark.asyncio
async def test_unmarked_short_does_not_inflate_equity(tmp_path):
    repo = SqliteTradingRepository(str(tmp_path / "state.db"))
    await fill(repo, "s1", OrderSide.SELL, 0.1, 50000.0)

    result = await state(repo, None)  # no mark: the cost basis is the neutral mark

    assert result["equity"] == pytest.approx(10000.0)  # previously 15000.0
    assert result["open_positions"] == 1


@pytest.mark.asyncio
async def test_losing_short_round_trip_realises_the_loss(tmp_path):
    repo = SqliteTradingRepository(str(tmp_path / "state.db"))
    await fill(repo, "s1", OrderSide.SELL, 0.1, 50000.0)
    await fill(repo, "b1", OrderSide.BUY, 0.1, 50100.0)

    result = await state(repo)

    assert result["daily_pnl"] == pytest.approx(-10.0)  # previously +5000.0
    assert result["equity"] == pytest.approx(9990.0)
    assert result["open_positions"] == 0


@pytest.mark.asyncio
async def test_winning_short_round_trip_realises_the_gain(tmp_path):
    repo = SqliteTradingRepository(str(tmp_path / "state.db"))
    await fill(repo, "s1", OrderSide.SELL, 0.1, 50000.0)
    await fill(repo, "b1", OrderSide.BUY, 0.1, 49900.0)

    result = await state(repo)

    assert result["daily_pnl"] == pytest.approx(10.0)
    assert result["equity"] == pytest.approx(10010.0)


@pytest.mark.asyncio
async def test_short_marked_against_entry_price(tmp_path):
    # Opened yesterday so no same-day fill can mask the mark-to-market value.
    repo = SqliteTradingRepository(str(tmp_path / "state.db"))
    yesterday = datetime.now(timezone.utc) - timedelta(days=1)
    await fill(repo, "s1", OrderSide.SELL, 0.1, 50000.0, when=yesterday)

    result = await state(repo, {"symbol": SYMBOL, "price": 50200.0})

    assert result["daily_pnl"] == pytest.approx(-20.0)  # price rose: the short loses
    assert result["equity"] == pytest.approx(9980.0)


@pytest.mark.asyncio
async def test_long_round_trip_accounting_is_unchanged(tmp_path):
    repo = SqliteTradingRepository(str(tmp_path / "state.db"))
    await fill(repo, "b1", OrderSide.BUY, 1.0, 100.0)
    await fill(repo, "s1", OrderSide.SELL, 1.0, 110.0)

    result = await state(repo)

    assert result["cash"] == pytest.approx(10010.0)  # 10000 - 100 + 110
    assert result["daily_pnl"] == pytest.approx(10.0)
    assert result["equity"] == pytest.approx(10010.0)


@pytest.mark.asyncio
async def test_flip_through_flat_opens_new_side_at_fill_price(tmp_path):
    repo = SqliteTradingRepository(str(tmp_path / "state.db"))
    await fill(repo, "b1", OrderSide.BUY, 1.0, 100.0)
    await fill(repo, "s1", OrderSide.SELL, 1.5, 110.0)
    await fill(repo, "b2", OrderSide.BUY, 0.5, 120.0)  # close the short leg

    result = await state(repo, {"symbol": SYMBOL, "price": 120.0})

    # realised +10 on the long, then -5 on the short opened at 110
    assert result["daily_pnl"] == pytest.approx(5.0)  # previously 15.0
    assert result["equity"] == pytest.approx(10005.0)
    assert result["open_positions"] == 0


@pytest.mark.asyncio
async def test_commissions_are_charged_on_both_sides(tmp_path):
    repo = SqliteTradingRepository(str(tmp_path / "state.db"))
    await fill(repo, "s1", OrderSide.SELL, 0.1, 50000.0, commission=1.0)
    await fill(repo, "b1", OrderSide.BUY, 0.1, 50000.0, commission=1.0)

    result = await state(repo)

    assert result["cash"] == pytest.approx(9998.0)
    assert result["daily_pnl"] == pytest.approx(0.0)


@pytest.mark.asyncio
async def test_cross_day_short_round_trip_reports_todays_loss(tmp_path):
    repo = SqliteTradingRepository(str(tmp_path / "state.db"))
    yesterday = datetime.now(timezone.utc) - timedelta(days=1)
    await fill(repo, "s1", OrderSide.SELL, 0.1, 50000.0, when=yesterday)
    await fill(repo, "b1", OrderSide.BUY, 0.1, 50100.0)

    result = await state(repo)

    assert result["daily_pnl"] == pytest.approx(-10.0)  # previously 0.0
    assert result["equity"] == pytest.approx(9990.0)


@pytest.mark.asyncio
async def test_zero_quantity_fill_does_not_break_state():
    from trading_bot.foundation.contracts import PortfolioSnapshot

    class FakeRepository:
        async def list_fills(self):
            return [{"symbol": SYMBOL, "side": "sell", "quantity": 0.0, "price": 50000.0,
                     "commission": 2.0,
                     "occurred_at": datetime.now(timezone.utc).isoformat()}]

        async def snapshot(self, account_id):
            return PortfolioSnapshot(account_id=account_id, equity=10000.0, cash=10000.0)

        async def get_peak_equity(self, account_id):
            return None

        async def record_peak_equity(self, account_id, peak_equity):
            pass

    result = await state(FakeRepository())

    assert result["equity"] == pytest.approx(9998.0)  # only the commission is charged
    assert result["open_positions"] == 0
