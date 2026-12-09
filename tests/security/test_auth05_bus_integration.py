"""Full-checkout integration tests; not a substitute for isolated process qualification."""
import time
from unittest.mock import AsyncMock

import pytest
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

from auth05_identity import AgentDenied, SignedInterAgentMessage, payload_digest, provision_registry
from trading_bot.core.unified_event_bus import UnifiedDecisionBus, UnifiedEvent, LogAction


@pytest.mark.asyncio
async def test_verified_observations_do_not_reach_legacy_subscribers(tmp_path):
    # Fresh instance without altering the process-global singleton.
    bus = object.__new__(UnifiedDecisionBus)
    bus.__init__()
    key = Ed25519PrivateKey.generate()
    path = tmp_path / "registry.sqlite"
    provision_registry(path, [("research", "v1", key.public_key().public_bytes_raw(), ["RESEARCH"])])
    handler, wildcard, capital = AsyncMock(), AsyncMock(), AsyncMock()
    bus.subscribe_observation("RESEARCH_REPORT", handler)
    bus.subscribe("*", wildcard)
    bus.subscribe("TRADE_EXECUTION", capital)
    now = int(time.time())
    claims = dict(sender_id="research", sender_version="v1", task_id="task", message_id="msg",
                  timestamp=now, expiration=now+40, causal_parent=None, provenance={},
                  payload={"result": 1}, payload_hash=payload_digest({"result": 1}),
                  capabilities=["RESEARCH"], message_type="RESEARCH_REPORT",
                  audience="alphaalgo-agent-observation")
    msg = SignedInterAgentMessage.sign(claims, key)
    with pytest.raises(AgentDenied):
        await bus.publish(msg)
    bus.configure_agent_ingress(path)
    with pytest.raises(AgentDenied):
        bus.configure_agent_ingress(path)
    with pytest.raises(AgentDenied):
        await bus.publish(UnifiedEvent("TRADE_EXECUTION", {}, "research"))
    with pytest.raises(AgentDenied):
        await bus.propose_action(LogAction("TRADE_EXECUTION", {}, "research"))
    with pytest.raises(AgentDenied):
        await bus.publish_contract("TRADE_EXECUTION", object())
    with pytest.raises(AgentDenied):
        await bus.publish(SignedInterAgentMessage.sign(dict(claims, message_type="TRADE_EXECUTION"), key))
    handler.assert_not_awaited()
    assert await bus.publish(msg) == claims
    handler.assert_awaited_once_with(claims)
    with pytest.raises(AgentDenied):
        await bus.publish(msg)
    wildcard.assert_not_awaited()
    capital.assert_not_awaited()
    assert bus._action_queue.empty()
