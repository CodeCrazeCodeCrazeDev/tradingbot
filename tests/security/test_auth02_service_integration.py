"""Full-repository integration checks; no real broker access."""
import time
from dataclasses import asdict
from unittest.mock import AsyncMock

import pytest
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

from auth02_execution_gate import AuthorizationDenied, PaperAuthorizationGate, order_digest, provision_ledger, signing_bytes
from trading_bot.execution.service import CanonicalExecutionService, PaperBrokerAdapter
from trading_bot.foundation.contracts import Instrument, InstrumentType, OrderRequest, OrderSide, OrderStatus, OrderType


def test_live_and_mislabeled_external_adapters_denied():
    external = object()
    with pytest.raises(ValueError):
        CanonicalExecutionService(mode="live", adapter=external)
    with pytest.raises(ValueError):
        CanonicalExecutionService(mode="paper", adapter=external)


@pytest.mark.asyncio
async def test_adapter_replacement_denied_before_invocation():
    service = CanonicalExecutionService()
    external = AsyncMock()
    service.adapter = external
    with pytest.raises(PermissionError):
        await service.submit(None)
    external.submit_order.assert_not_called()


@pytest.mark.asyncio
async def test_signed_route_denies_unsigned_and_replay(tmp_path):
    risk, gov = Ed25519PrivateKey.generate(), Ed25519PrivateKey.generate()
    path = tmp_path / "permits.sqlite"
    provision_ledger(path)
    gate = PaperAuthorizationGate(account="paper-1", risk_public_key=risk.public_key().public_bytes_raw(),
                                  governance_public_key=gov.public_key().public_bytes_raw(), ledger=path)
    service = CanonicalExecutionService(adapter=PaperBrokerAdapter(), authorization_gate=gate)
    order = OrderRequest(instrument=Instrument("AAPL", InstrumentType.EQUITY, "paper"),
                         side=OrderSide.BUY, order_type=OrderType.LIMIT, quantity=2,
                         client_order_id="order-1", decision_id="decision-1", price=100.0)
    now = int(time.time())
    claims = dict(version=1, audience="alphaalgo-paper-execution", mode="paper", account="paper-1",
                  order_hash=order_digest(asdict(order)), order_id="order-1", decision_id="decision-1",
                  risk_id="risk-1", governance_id="gov-1", nonce="a"*32, issued_at=now, expires_at=now+40)
    signatures = dict(risk_signature=risk.sign(signing_bytes("risk", claims)),
                      governance_signature=gov.sign(signing_bytes("governance", claims)))
    with pytest.raises(PermissionError):
        await service.submit(order)
    with pytest.raises(AuthorizationDenied):
        await service.submit_authorized(order, claims=claims,
                                        risk_signature=b"bad", governance_signature=signatures["governance_signature"])
    assert (await service.adapter.get_positions()) == []
    report = await service.submit_authorized(order, claims=claims, **signatures)
    assert report.status is OrderStatus.FILLED
    with pytest.raises(AuthorizationDenied):
        await service.submit_authorized(order, claims=claims, **signatures)
    assert len(await service.adapter.get_positions()) == 1
