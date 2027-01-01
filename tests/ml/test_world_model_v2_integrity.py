"""Integrity tests for the runtime world model (WorldModelV2).

trading_bot/unified_bot.py constructs WorldModelV2 with random weights and
nothing trains it, so its outputs must be reproducible, must not be presented
as confident forecasts, and malformed input must not be swallowed silently.
"""

import pytest
import torch
import torch.nn.functional as F

from trading_bot.world_model.v2_adapter import LegacyWorldModelAdapter
from trading_bot.world_model.v2_core import (
    FutureScenarioSimulator,
    PredictiveMarketCore,
    UnifiedCrossAssetEncoder,
    WorldModelV2,
)
from trading_bot.world_model.v2_training import EvolutionGate, WorldModelSpecialistTrainer


def market_data(batch=1, seq=8):
    return {"FX": torch.zeros(batch, seq, 64), "Equities": torch.zeros(batch, seq, 128)}


# --- encoder -----------------------------------------------------------------

def test_encoder_rejects_unknown_asset_keys():
    encoder = UnifiedCrossAssetEncoder({"Equities": 128}, latent_dim=16)
    with pytest.raises(ValueError, match="Unknown asset type"):
        encoder({"equities": torch.zeros(2, 4, 128)})  # previously: silent zeros, batch size 1


def test_encoder_rejects_mismatched_sequence_lengths():
    encoder = UnifiedCrossAssetEncoder({"FX": 64, "Equities": 128}, latent_dim=16)
    with pytest.raises(ValueError, match="sequence length"):
        encoder({"FX": torch.zeros(1, 4, 64), "Equities": torch.zeros(1, 6, 128)})


def test_encoder_rejects_sequences_beyond_positional_capacity():
    encoder = UnifiedCrossAssetEncoder({"FX": 64}, latent_dim=16)
    with pytest.raises(ValueError, match="capacity"):
        encoder({"FX": torch.zeros(1, 1025, 64)})


def test_encoder_keeps_the_batch_size():
    encoder = UnifiedCrossAssetEncoder({"FX": 64, "Equities": 128}, latent_dim=16)
    assert encoder(market_data(batch=2, seq=8)).shape == (2, 8, 16)


# --- scenario simulator ------------------------------------------------------

def simulator(horizon=3):
    torch.manual_seed(0)
    return FutureScenarioSimulator(PredictiveMarketCore(latent_dim=16), horizon=horizon)


def test_scenarios_are_reproducible_for_a_seed():
    sim = simulator()
    state = torch.zeros(2, 16)
    first, again, other = sim.simulate(state), sim.simulate(state), sim.simulate(state, seed=7)
    assert all(torch.equal(a.trajectory, b.trajectory) for a, b in zip(first, again))
    assert not torch.equal(first[0].trajectory, other[0].trajectory)  # the seed drives diversity
    assert first[0].trajectory.shape == (2, 3, 16) and first[0].rewards.shape == (2, 3)


def test_untrained_core_has_no_confidence_and_no_rewards():
    for scenario in simulator().simulate(torch.zeros(1, 16)):
        assert scenario.confidence == 0.0          # previously 0.9 / 0.8 / 0.7
        assert torch.count_nonzero(scenario.rewards) == 0
        assert "not a forecast" in scenario.reasoning


def test_simulation_builds_no_autograd_graph():
    scenarios = simulator().simulate(torch.zeros(1, 16))
    assert all(not s.trajectory.requires_grad and not s.rewards.requires_grad for s in scenarios)


def test_all_scenarios_advance_in_one_core_call_per_step():
    core = PredictiveMarketCore(latent_dim=16)
    sim = FutureScenarioSimulator(core, horizon=4)
    batches = []
    handle = core.register_forward_hook(lambda module, args, output: batches.append(args[0].shape[0]))
    try:
        sim.simulate(torch.zeros(1, 16), n_scenarios=3)
    finally:
        handle.remove()
    assert len(batches) == 4 and set(batches) == {3}  # previously 12 calls with batch size 1


def test_grounded_rollouts_carry_a_confidence_from_uncertainty():
    sim = simulator()
    scenario = sim.simulate(torch.zeros(1, 16), grounded=True, uncertainty=torch.zeros(1, 16))[0]
    assert scenario.confidence == pytest.approx(1.0) and scenario.reasoning == ""
    uncertain = sim.simulate(torch.zeros(1, 16), grounded=True, uncertainty=torch.full((1, 16), 2.0))[0]
    assert 0.0 < uncertain.confidence < scenario.confidence


# --- wrapper and adapter -----------------------------------------------------

def test_wrapper_is_trained_only_after_loading_a_checkpoint(tmp_path):
    model = WorldModelV2(asset_dims={"FX": 64}, latent_dim=16)
    assert model.is_trained is False
    assert all(s.confidence == 0.0 for s in model({"FX": torch.zeros(1, 4, 64)})["scenarios"])

    path = str(tmp_path / "wm.pt")
    model.save(path)
    reloaded = WorldModelV2(asset_dims={"FX": 64}, latent_dim=16)
    reloaded.load(path)
    assert reloaded.is_trained is True
    assert all(s.confidence > 0.0 for s in reloaded({"FX": torch.zeros(1, 4, 64)})["scenarios"])


def test_wrapper_rejects_unknown_asset_keys_instead_of_encoding_zeros():
    model = WorldModelV2(asset_dims={"FX": 64}, latent_dim=16)
    with pytest.raises(ValueError, match="Unknown asset type"):
        model({"fx": torch.zeros(1, 4, 64)})


def test_adapter_encodes_with_an_asset_key_the_model_was_built_for():
    adapter = LegacyWorldModelAdapter(WorldModelV2(asset_dims={"Equities": 128}, latent_dim=16))
    assert adapter.encode(torch.zeros(2, 128)).shape == (2, 16)


def test_adapter_reports_unknown_state_for_an_untrained_model():
    adapter = LegacyWorldModelAdapter(WorldModelV2(asset_dims={"Equities": 128}, latent_dim=16))
    state = adapter.get_world_state(torch.zeros(1, 16))
    assert state.state_confidence == 0.0      # previously a constant 0.9
    assert state.epistemic_uncertainty == 1.0  # previously a constant 0.1


# --- grounded rewards price risk with the model's volatility head ------------

class _ConstantHead(torch.nn.Module):
    """Volatility head stand-in that predicts ``value`` for every latent state."""

    def __init__(self, value: float):
        super().__init__()
        self.value = value

    def forward(self, latent: torch.Tensor) -> torch.Tensor:
        return torch.full(latent.shape[:-1] + (1,), float(self.value))


def test_grounded_rewards_subtract_the_predicted_volatility():
    torch.manual_seed(0)
    core = PredictiveMarketCore(latent_dim=16)
    state = torch.zeros(1, 16)
    plain = FutureScenarioSimulator(core, horizon=3).simulate(state, grounded=True)[0]
    risky = FutureScenarioSimulator(core, horizon=3, volatility_head=_ConstantHead(10.0))
    risky = risky.simulate(state, grounded=True)[0]
    assert torch.equal(plain.trajectory, risky.trajectory)  # same seed, same core
    # previously the risk term was looked up on the core and was always exactly zero
    penalty = (F.softplus(torch.tensor(10.0)) * 0.01).item()
    assert torch.allclose(plain.rewards - risky.rewards, torch.full((1, 3), penalty))


def test_wrapper_simulator_uses_the_models_own_volatility_head():
    model = WorldModelV2(asset_dims={"FX": 64}, latent_dim=16)
    assert model.simulator.volatility_head is model.volatility_head
    model.is_trained = True  # grounded rewards need trained weights
    scenario = model({"FX": torch.zeros(1, 4, 64)})["scenarios"][0]
    step = scenario.trajectory  # [batch, horizon, latent]
    risk_free = step.mean(dim=-1) * 0.1
    assert torch.all(torch.lt(scenario.rewards, risk_free))  # the penalty is applied
    expected = risk_free - F.softplus(model.volatility_head(step)).squeeze(-1) * 0.01
    assert torch.allclose(scenario.rewards, expected)


# --- training pipeline honesty ------------------------------------------------

def test_training_stages_refuse_to_run_instead_of_changing_nothing():
    model = WorldModelV2(asset_dims={"FX": 64}, latent_dim=16)
    trainer = WorldModelSpecialistTrainer(model)
    before = {name: tensor.clone() for name, tensor in model.state_dict().items()}
    steps = (
        (trainer.train_amt_step, torch.zeros(1, 4, 16)),
        (trainer.train_sft_step, [{}]),
        (trainer.train_fc_rl_step, [{}]),
    )
    for step, argument in steps:
        with pytest.raises(NotImplementedError, match="not implemented"):
            step(argument)
    # previously each step logged "Executing ..." and returned having done nothing
    assert all(torch.equal(before[name], tensor) for name, tensor in model.state_dict().items())
    assert model.is_trained is False


@pytest.mark.parametrize(
    "baseline,candidate,approved",
    [
        (-2.0, -1.9, False),  # a smaller loss, but not a 5% improvement
        (-2.0, -1.8, True),
        (1.0, 1.04, False),
        (1.0, 1.06, True),
        (0.0, 0.0, False),
        (0.0, 0.01, True),
    ],
)
def test_evolution_gate_requires_a_real_gain_whatever_the_sign(baseline, candidate, approved):
    assert EvolutionGate(baseline).validate_evolution(None, {"sharpe": candidate}) is approved


@pytest.mark.parametrize(
    "evidence",
    [{}, {"sharpe": None}, {"sharpe": float("nan")}, {"sharpe": float("inf")}, {"sharpe": "n/a"}],
)
def test_evolution_gate_rejects_missing_or_non_numeric_evidence(evidence):
    assert EvolutionGate(1.0).validate_evolution(None, evidence) is False
