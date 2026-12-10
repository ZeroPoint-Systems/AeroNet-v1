from dataclasses import replace
from pathlib import Path

import pytest
import yaml

from experiments.runners.config import ConfigError, load_config
from experiments.runners.run_experiment import run_simulation

ROOT = Path(__file__).resolve().parents[2]
BASE_CONFIG = ROOT / "experiments/configs/runner_test_001.yaml"


def write_config(path: Path, *, method: str, fusion: bool) -> None:
    config = yaml.safe_load(BASE_CONFIG.read_text(encoding="utf-8"))
    config["experiment"]["id"] = f"test_{method}_{int(fusion)}"
    config["simulation"]["duration"] = 0.3
    config["swarm"]["number_of_agents"] = 3
    config["communication"]["range"] = 100.0
    config["estimation"]["method"] = method
    config["communication"]["enable_fusion"] = fusion
    path.write_text(yaml.safe_dump(config, sort_keys=False), encoding="utf-8")


def test_covariance_intersection_is_accepted_for_peer_fusion(tmp_path):
    config_path = tmp_path / "ci.yaml"
    write_config(config_path, method="covariance_intersection", fusion=True)
    config = load_config(str(config_path))

    result = run_simulation(config)

    assert len(result["trajectory"]) > 0
    assert result["communication_stats"]["packets_delivered"] > 0


def test_peer_fusion_rejects_a_local_only_estimator(tmp_path):
    config_path = tmp_path / "reference.yaml"
    write_config(config_path, method="reference_kalman", fusion=True)

    with pytest.raises(ConfigError, match="requires estimation.method"):
        load_config(str(config_path))


def test_peer_fusion_changes_a_seeded_connected_run(tmp_path):
    config_path = tmp_path / "ci.yaml"
    write_config(config_path, method="covariance_intersection", fusion=True)
    config = load_config(str(config_path))
    local_only = replace(config, communication=replace(config.communication, enable_fusion=False))

    fused_result = run_simulation(config)
    local_result = run_simulation(local_only)

    assert fused_result["trajectory"] != local_result["trajectory"]
