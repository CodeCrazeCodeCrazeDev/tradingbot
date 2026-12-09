"""Full-checkout integration gate; requires actual trading_bot imports."""
import os

import pytest
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from auth07_recovery import EmergencyDenied, EmergencyGate, provision_lease, halt
from trading_bot.execution.service import CanonicalExecutionService
from trading_bot.foundation.contracts import Instrument, InstrumentType, OrderRequest, OrderSide, OrderStatus, OrderType


@pytest.mark.asyncio
async def test_canonical_paper_submission_requires_operator_lease(tmp_path):
    key = Ed25519PrivateKey.generate()
    path = tmp_path / "operator-state"
    order = OrderRequest(instrument=Instrument("AAPL", InstrumentType.EQUITY, "paper"),
                         side=OrderSide.BUY, order_type=OrderType.LIMIT, quantity=1,
                         client_order_id="first", decision_id="decision-1", price=100.0)
    with pytest.raises(EmergencyDenied):
        await CanonicalExecutionService().submit(order)
    provision_lease(path, key, "paper-session")
    gate = EmergencyGate(path, session="paper-session", operator_uid=os.geteuid(),
                         public_key=key.public_key().public_bytes_raw())
    service = CanonicalExecutionService(emergency_gate=gate)
    report = await service.submit(order)
    assert report.status is OrderStatus.FILLED
    halt(path, key, "paper-session")
    with pytest.raises(EmergencyDenied):
        await service.submit(order)
    with pytest.raises(EmergencyDenied):
        await CanonicalExecutionService(emergency_gate=gate).submit(order)
    assert await service.status("first") is OrderStatus.FILLED
