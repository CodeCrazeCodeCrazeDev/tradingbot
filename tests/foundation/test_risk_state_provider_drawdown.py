"""Regression tests: the drawdown peak must survive a process restart.

PortfolioStateProvider used to keep the session peak only in memory, so after a
restart the max-drawdown limit was measured from a fresh peak and a real
drawdown read as zero.
"""

import pytest

from trading_bot.foundation.contracts import Fill, Instrument, InstrumentType, OrderSide
from trading_bot.persistence.repositories import SqliteTradingRepository
from trading_bot.risk.state_provider import PortfolioStateProvider

SYMBOL = "EURUSD"


async def fill(repo, order_id, side, qty, price):
    await repo.record_fill(Fill(
        client_order_id=order_id, venue_order_id=f"v-{order_id}",
        instrument=Instrument(SYMBOL, InstrumentType.FX, "paper"),
        side=side, quantity=qty, price=price,
    ))


def provider(repo):
    return PortfolioStateProvider(repo, initial_equity=10000.0)


@pytest.mark.asyncio
async def test_peak_survives_restart_and_drawdown_is_still_reported(tmp_path):
    repo = SqliteTradingRepository(str(tmp_path / "state.db"))
    await fill(repo, "b1", OrderSide.BUY, 1.0, 100.0)
    await fill(repo, "s1", OrderSide.SELL, 1.0, 5100.0)        # realised +5000
    first = await provider(repo).portfolio_state()
    assert first["equity"] == pytest.approx(15000.0)
    assert first["drawdown_fraction"] == pytest.approx(0.0)

    await fill(repo, "b2", OrderSide.BUY, 1.0, 5000.0)        # then a losing position
    marked = await provider(repo).portfolio_state({"symbol": SYMBOL, "price": 1000.0})
    assert marked["equity"] == pytest.approx(11000.0)
    assert marked["drawdown_fraction"] == pytest.approx(4000.0 / 15000.0)

    # A new provider instance (what a process restart creates) must still see
    # the peak of 15000, not restart from the 10000 initial equity.
    after_restart = await provider(repo).portfolio_state({"symbol": SYMBOL, "price": 1000.0})
    assert after_restart["equity"] == pytest.approx(11000.0)
    assert after_restart["drawdown_fraction"] == pytest.approx(4000.0 / 15000.0)  # previously 0.0


@pytest.mark.asyncio
async def test_stored_peak_is_never_lowered(tmp_path):
    repo = SqliteTradingRepository(str(tmp_path / "state.db"))
    await fill(repo, "b1", OrderSide.BUY, 1.0, 100.0)
    await fill(repo, "s1", OrderSide.SELL, 1.0, 5100.0)
    await provider(repo).portfolio_state()
    assert await repo.get_peak_equity("runtime") == pytest.approx(15000.0)

    await fill(repo, "b2", OrderSide.BUY, 1.0, 5000.0)
    await provider(repo).portfolio_state({"symbol": SYMBOL, "price": 1000.0})  # equity 11000
    await repo.record_peak_equity("runtime", 9000.0)                           # a stale or racing writer
    assert await repo.get_peak_equity("runtime") == pytest.approx(15000.0)


@pytest.mark.asyncio
async def test_fresh_repository_starts_from_initial_equity(tmp_path):
    repo = SqliteTradingRepository(str(tmp_path / "state.db"))
    assert await repo.get_peak_equity("runtime") is None
    result = await provider(repo).portfolio_state()
    assert result["drawdown_fraction"] == 0.0
    assert await repo.get_peak_equity("runtime") == pytest.approx(10000.0)


@pytest.mark.asyncio
async def test_peaks_are_kept_per_account(tmp_path):
    repo = SqliteTradingRepository(str(tmp_path / "state.db"))
    await PortfolioStateProvider(repo, initial_equity=10000.0, account_id="a").portfolio_state()
    assert await repo.get_peak_equity("b") is None
