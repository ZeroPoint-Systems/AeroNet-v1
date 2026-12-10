# Simulation

This package implements a seeded two-dimensional tracking simulation with configurable observations, communication and local or covariance-intersection estimation. It supports software experiments in the `experiments/` package. It is separate from the ROS 2 and Gazebo systems in `robotics/` and is not an aircraft dynamics simulator.

Install the root package and run the relevant tests from the repository root:

```sh
python -m pip install -e '.[dev]'
python -m pytest -q tests/simulation tests/communication tests/sensing tests/estimation
```

The covariance-intersection implementation and its assumptions are described in [`estimation/README.md`](estimation/README.md). Experiment configurations and runners are under `experiments/configs/` and `experiments/runners/`; generated run records belong under `outputs/`.
