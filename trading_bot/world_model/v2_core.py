"""
Institutional-Grade Predictive Planning World Model (WM-V2) Core
==============================================================

Implementation of the Neural Predictive Core using a hybrid Transformer-Mamba (SSM)
architecture. Designed for high-frequency tick data, multi-asset correlations,
and probabilistic future scenario simulation.
"""

import torch
import torch.nn as nn
import torch.nn.functional as F
from typing import Dict, List, Optional, Tuple, Any
import numpy as np
import logging
from dataclasses import dataclass, field
from .world_state import MarketWorldState, VolatilityRegime, LiquidityCondition, SystemMode

logger = logging.getLogger(__name__)

# =============================================================================
# 1. Mamba/SSM Backbone Components
# =============================================================================

class MambaBlock(nn.Module):
    """
    Simplified Mamba-style State-Space Model block for long-range temporal modeling.
    Provides linear scaling for high-frequency tick data.
    """
    def __init__(self, d_model: int, d_state: int = 16, d_conv: int = 4, expand: int = 2):
        super().__init__()
        self.d_model = d_model
        self.d_state = d_state
        self.d_conv = d_conv
        self.expand = expand
        self.d_inner = int(self.expand * self.d_model)

        self.in_proj = nn.Linear(self.d_model, self.d_inner * 2, bias=False)
        self.conv1d = nn.Conv1d(
            in_channels=self.d_inner,
            out_channels=self.d_inner,
            bias=True,
            kernel_size=d_conv,
            groups=self.d_inner,
            padding=d_conv - 1,
        )
        self.x_proj = nn.Linear(self.d_inner, self.d_state * 2 + 1, bias=False)
        self.dt_proj = nn.Linear(1, self.d_inner, bias=True)

        # S4D real initialization
        A = torch.arange(1, self.d_state + 1, dtype=torch.float32).repeat(self.d_inner, 1)
        self.A_log = nn.Parameter(torch.log(A))
        self.D = nn.Parameter(torch.ones(self.d_inner))
        self.out_proj = nn.Linear(self.d_inner, self.d_model, bias=False)

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        """x: [batch, seq_len, d_model]"""
        (b, l, d) = x.shape
        x_and_res = self.in_proj(x)
        (x, res) = x_and_res.split(split_size=[self.d_inner, self.d_inner], dim=-1)

        x = x.transpose(1, 2)
        x = self.conv1d(x)[:, :, :l]
        x = x.transpose(1, 2)
        x = F.silu(x)

        y = self._ssm(x)
        y = y * F.silu(res)
        return self.out_proj(y)

    def _ssm(self, x: torch.Tensor) -> torch.Tensor:
        A = -torch.exp(self.A_log)
        D = self.D
        x_dbl = self.x_proj(x)
        (delta, B, C) = x_dbl.split(split_size=[1, self.d_state, self.d_state], dim=-1)
        delta = F.softplus(self.dt_proj(delta))

        # Recurrent scan approximation for training
        y = torch.zeros_like(x)
        h = torch.zeros(x.size(0), self.d_inner, self.d_state, device=x.device)
        for t in range(x.size(1)):
            dt = delta[:, t, :].unsqueeze(-1)
            dA = torch.exp(dt * A)
            dB = dt * B[:, t, :].unsqueeze(1)
            h = dA * h + dB * x[:, t, :].unsqueeze(-1)
            y[:, t, :] = (h * C[:, t, :].unsqueeze(1)).sum(dim=-1)
        return y + x * D

# =============================================================================
# 2. Unified Cross-Asset Encoder
# =============================================================================

class UnifiedCrossAssetEncoder(nn.Module):
    """
    Encoder for heterogeneous market data: FX, Equities, Macro, and Microstructure.
    Maps everything to a unified high-dimensional latent space.
    """
    def __init__(self, asset_dims: Dict[str, int], latent_dim: int = 256):
        super().__init__()
        self.asset_dims = asset_dims
        self.latent_dim = latent_dim

        self.encoders = nn.ModuleDict()
        for asset_type, dim in asset_dims.items():
            self.encoders[asset_type] = nn.Sequential(
                nn.Linear(dim, 128),
                nn.LayerNorm(128),
                nn.GELU(),
                nn.Linear(128, latent_dim)
            )

        # Position embeddings for temporal awareness
        self.pos_embedding = nn.Parameter(torch.randn(1, 1024, latent_dim) * 0.02)

    def forward(self, market_data: Dict[str, torch.Tensor]) -> torch.Tensor:
        """
        Processes dictionary of asset types to [batch, seq_len, latent_dim].
        """
        # Unknown keys, missing streams or mismatched lengths are rejected
        # here: a silently dropped stream would otherwise become an all-zero
        # latent state (batch size 1) with no error at all.
        unknown = [key for key in market_data if key not in self.encoders]
        if unknown:
            raise ValueError(
                f"Unknown asset type(s) {sorted(unknown)}; this encoder was built "
                f"for {sorted(self.encoders)}"
            )
        if not market_data:
            raise ValueError("market_data is empty: there is no asset stream to encode")

        # data expected as [batch, seq_len, feature_dim]
        encoded_streams = [self.encoders[asset_type](data) for asset_type, data in market_data.items()]
        lengths = sorted({stream.size(1) for stream in encoded_streams})
        if len(lengths) != 1:
            raise ValueError(
                f"All asset streams must share one sequence length, got {lengths}"
            )

        # Global multi-asset synthesis (summing for now, could be concat + attn)
        fused = torch.stack(encoded_streams).sum(dim=0)

        seq_len = fused.size(1)
        capacity = self.pos_embedding.size(1)
        if seq_len > capacity:
            raise ValueError(
                f"Sequence length {seq_len} exceeds the positional embedding capacity {capacity}"
            )
        return fused + self.pos_embedding[:, :seq_len, :]

# =============================================================================
# 3. Hybrid Predictive Core
# =============================================================================

class PredictiveMarketCore(nn.Module):
    """
    Hybrid Transformer-Mamba backbone.
    Mamba layers process high-frequency dynamics.
    Transformer layers model global cross-asset correlations.
    """
    def __init__(self, latent_dim: int = 256, n_heads: int = 8, n_layers: int = 6):
        super().__init__()
        self.latent_dim = latent_dim

        # Mixed layers: SSM for local temporal, Attention for global relational
        self.layers = nn.ModuleList()
        for i in range(n_layers):
            if i % 2 == 0:
                self.layers.append(MambaBlock(d_model=latent_dim))
            else:
                self.layers.append(nn.TransformerEncoderLayer(
                    d_model=latent_dim,
                    nhead=n_heads,
                    dim_feedforward=latent_dim * 4,
                    batch_first=True,
                    activation="gelu"
                ))

        self.norm = nn.LayerNorm(latent_dim)

        # Forecasting Heads
        self.state_head = nn.Linear(latent_dim, latent_dim)
        self.uncertainty_head = nn.Linear(latent_dim, latent_dim) # Evidential parameters

    def forward(self, x: torch.Tensor) -> Tuple[torch.Tensor, torch.Tensor]:
        """
        Returns:
            next_state_mu: [batch, latent_dim]
            uncertainty_params: [batch, latent_dim]
        """
        for layer in self.layers:
            if isinstance(layer, MambaBlock):
                x = x + layer(x)
            else:
                x = x + layer(x)

        x = self.norm(x)

        # We focus on the last timestep for planning
        last_step = x[:, -1, :]

        mu = self.state_head(last_step)
        uncertainty = self.uncertainty_head(last_step)

        return mu, uncertainty

# =============================================================================
# 4. Future Scenario Simulator
# =============================================================================

@dataclass
class MarketScenario:
    name: str
    trajectory: torch.Tensor  # [horizon, latent_dim]
    rewards: torch.Tensor     # [horizon]
    confidence: float
    reasoning: str = ""

class FutureScenarioSimulator:
    """
    Generates multiple probabilistic future trajectories.
    Models Bull, Bear, and Volatile scenarios.
    """
    def __init__(
        self,
        core: PredictiveMarketCore,
        horizon: int = 20,
        volatility_head: Optional[nn.Module] = None,
    ):
        self.core = core
        self.horizon = horizon
        # Optional module mapping a latent [..., latent_dim] to a predicted
        # volatility [..., 1]. WorldModelV2 passes its own volatility head.
        self.volatility_head = volatility_head

    def simulate(
        self,
        current_latent: torch.Tensor,
        n_scenarios: int = 3,
        seed: int = 0,
        grounded: bool = False,
        uncertainty: Optional[torch.Tensor] = None,
    ) -> List[MarketScenario]:
        """Roll ``horizon`` steps forward from ``current_latent`` for each scenario.

        ``current_latent``: [batch, latent_dim].

        - Reproducible: the scenario perturbations come from a generator
          seeded with ``seed`` (the same state and seed give the same
          scenarios; the default makes planning deterministic).
        - All scenarios advance in one core call per step (``horizon`` calls
          in total instead of ``horizon * n_scenarios``) and no autograd
          graph is built.
        - ``grounded`` says whether the core carries trained weights. When it
          does not, the rollouts are not forecasts: rewards are zero and the
          confidence is 0.0 instead of a made-up number. The reward proxy and
          the confidence mapping below are conventions that still need to be
          calibrated on held-out data once a trained model exists.
        """
        names = ["Scenario_A (Bull)", "Scenario_B (Bear)", "Scenario_C (Mean)"]
        offsets = [0.02, -0.02, 0.0]  # scenario-specific bias of the latent perturbation
        n = min(n_scenarios, len(names))
        batch_size = current_latent.size(0)
        latent_dim = current_latent.size(-1)
        device = current_latent.device

        generator = torch.Generator(device=device)
        generator.manual_seed(int(seed))
        # Rollouts are inference: dropout in the transformer layers must be off,
        # otherwise two rollouts of the same state differ even with the same seed.
        was_training = self.core.training
        self.core.eval()
        try:
            with torch.no_grad():
                noise = torch.randn(n, batch_size, latent_dim, generator=generator, device=device) * 0.05
                bias = torch.tensor(offsets[:n], device=device).view(n, 1, 1)
                perturbation = (noise + bias).reshape(n * batch_size, latent_dim)

                # scenario-major layout: rows [i*batch, (i+1)*batch) belong to scenario i
                current = current_latent.detach().repeat(n, 1).reshape(n * batch_size, latent_dim)
                trajectory = []
                for _ in range(self.horizon):
                    # Predict next: input needs [batch, seq_len, latent_dim]
                    mu, _ = self.core(current.unsqueeze(1))
                    current = mu + perturbation
                    trajectory.append(current)
                # [horizon, n * batch, latent_dim]
                rollouts = torch.stack(trajectory)

                if grounded:
                    step_latent = rollouts
                    pred_vol = torch.zeros(step_latent.shape[:-1], device=device)
                    # The volatility head lives on WorldModelV2, never on the core:
                    # looking it up on the core kept this risk term at exactly zero.
                    if self.volatility_head is not None:
                        pred_vol = F.softplus(self.volatility_head(step_latent)).squeeze(-1)
                    # Proxy: latent level minus a volatility penalty (to be calibrated).
                    rewards = (step_latent.mean(dim=-1) * 0.1) - (pred_vol * 0.01)  # [horizon, n * batch]
                    if uncertainty is not None:
                        confidence_value = float(torch.exp(-uncertainty.detach().abs().mean()))
                    else:
                        confidence_value = 0.5
                else:
                    rewards = torch.zeros(self.horizon, n * batch_size, device=device)
                    confidence_value = 0.0
        finally:
            self.core.train(was_training)

        scenarios = []
        for i in range(n):
            rows = slice(i * batch_size, (i + 1) * batch_size)
            scenarios.append(MarketScenario(
                name=names[i],
                trajectory=rollouts[:, rows, :].transpose(0, 1).contiguous(),  # [batch, horizon, latent]
                rewards=rewards[:, rows].transpose(0, 1).contiguous(),        # [batch, horizon]
                confidence=confidence_value,
                reasoning=(
                    "" if grounded
                    else "Untrained core: this rollout is not a forecast; rewards and confidence are unset"
                ),
            ))
        return scenarios

# =============================================================================
# 5. Internalized Causal and Execution Dynamics
# =============================================================================

class CausalDynamicsModel(nn.Module):
    """
    Native causal intervention model using do-calculus.
    Allows perturbing specific dimensions of the latent space to simulate
    interventions (e.g., 'What if volatility doubles?').
    """
    def __init__(self, latent_dim: int = 256):
        super().__init__()
        self.latent_dim = latent_dim
        # Causal adjacency matrix (learned)
        self.causal_graph = nn.Parameter(torch.eye(latent_dim) + torch.randn(latent_dim, latent_dim) * 0.01)

    def do_intervention(self, z: torch.Tensor, intervention: Dict[int, float]) -> torch.Tensor:
        """
        Applies a 'do' operator to specific dimensions of the latent vector.
        z: [batch, latent_dim]
        intervention: {dimension_index: value}
        """
        z_perturbed = z.clone()
        for idx, val in intervention.items():
            if idx < self.latent_dim:
                z_perturbed[:, idx] = val

        # Propagate effects through the causal graph (single-step linear propagation for now)
        z_final = torch.matmul(z_perturbed, self.causal_graph)
        return z_final

class ExecutionSimulator(nn.Module):
    """
    Predicts slippage, market impact, and fill probability based on order size.
    Trading decisions without execution modeling are incomplete.
    """
    def __init__(self, latent_dim: int = 256):
        super().__init__()
        self.slippage_head = nn.Sequential(
            nn.Linear(latent_dim + 1, 64), # latent + normalized_order_size
            nn.ReLU(),
            nn.Linear(64, 1)
        )
        self.fill_prob_head = nn.Sequential(
            nn.Linear(latent_dim + 1, 64),
            nn.ReLU(),
            nn.Linear(64, 1),
            nn.Sigmoid()
        )

    def forward(self, z: torch.Tensor, order_size: torch.Tensor) -> Dict[str, torch.Tensor]:
        """
        z: [batch, latent_dim]
        order_size: [batch, 1] (normalized)
        """
        x = torch.cat([z, order_size], dim=-1)
        return {
            "expected_slippage": self.slippage_head(x),
            "fill_probability": self.fill_prob_head(x)
        }

# =============================================================================
# 6. Redesigned World Model (V2 Wrapper)
# =============================================================================

class WorldModelV2(nn.Module):
    """
    Unified World Model V2 following the Predictive Planning paradigm.
    """
    def __init__(self, asset_dims: Dict[str, int], latent_dim: int = 256):
        super().__init__()
        self.encoder = UnifiedCrossAssetEncoder(asset_dims, latent_dim)
        self.core = PredictiveMarketCore(latent_dim)

        # Internalized Capabilities
        self.causal_model = CausalDynamicsModel(latent_dim)
        self.execution_sim = ExecutionSimulator(latent_dim)

        # Explicit Capability Heads
        self.regime_classifier = nn.Linear(latent_dim, 10) # Market regimes
        self.volatility_head = nn.Linear(latent_dim, 1)    # Predicted volatility
        self.liquidity_head = nn.Linear(latent_dim, 1)     # Predicted liquidity

        # Created after the heads so the rollouts can price risk with the
        # model's own volatility head.
        self.simulator = FutureScenarioSimulator(self.core, volatility_head=self.volatility_head)

        # No training pipeline exists for this model (the stages in
        # v2_training.WorldModelSpecialistTrainer refuse to run); weights are
        # random until a checkpoint is loaded.
        self.is_trained = False
        self._warned_untrained = False

    def forward(self, market_data: Dict[str, torch.Tensor], order_size: Optional[torch.Tensor] = None) -> Dict[str, Any]:
        """
        The main 'Think' step of the World Model.
        """
        if not self.is_trained and not self._warned_untrained:
            logger.warning(
                "WorldModelV2 has no trained weights: its outputs are not forecasts "
                "(scenario rewards and confidence are unset)"
            )
            self._warned_untrained = True

        # 1. Encode multi-asset state
        z_seq = self.encoder(market_data)

        # 2. Internalize current dynamics
        current_mu, uncertainty = self.core(z_seq)

        # 3. Simulate hypothetical futures
        scenarios = self.simulator.simulate(
            current_mu, grounded=self.is_trained, uncertainty=uncertainty
        )

        # 4. Probabilistic Regime & Dynamics Assessment
        regime_logits = self.regime_classifier(current_mu)
        volatility = F.softplus(self.volatility_head(current_mu))
        liquidity = torch.sigmoid(self.liquidity_head(current_mu))

        # 5. Execution Modeling
        batch_size = current_mu.size(0)
        if order_size is None:
            order_size = torch.zeros(batch_size, 1, device=current_mu.device)

        exec_metrics = self.execution_sim(current_mu, order_size)

        return {
            "current_state": current_mu,
            "uncertainty": uncertainty,
            "scenarios": scenarios,
            "regime_logits": regime_logits,
            "volatility": volatility,
            "liquidity": liquidity,
            "execution": exec_metrics
        }

    def simulate_what_if(self, market_data: Dict[str, torch.Tensor], intervention: Dict[int, float]) -> List[MarketScenario]:
        """
        Simulates futures under a specific causal intervention.
        """
        z_seq = self.encoder(market_data)
        current_mu, _ = self.core(z_seq)

        # Apply causal intervention
        z_perturbed = self.causal_model.do_intervention(current_mu, intervention)

        # Simulate from the perturbed state
        return self.simulator.simulate(
            z_perturbed, grounded=self.is_trained, uncertainty=None
        )

    def save(self, path: str):
        torch.save(self.state_dict(), path)
        logger.info(f"Model V2 saved to {path}")

    def load(self, path: str):
        # SEC-05: Use weights_only=True for safe loading
        self.load_state_dict(torch.load(path, weights_only=True))
        self.is_trained = True
        logger.info(f"Model V2 loaded from {path}")
