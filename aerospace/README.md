# Aerospace Python models

This is a recovered research prototype for rigid-body and multirotor calculations. It contains SO(3)/SE(3) operations, a four-rotor X-frame actuator model, a six-degree-of-freedom quadrotor integrator, Lee-style geometric tracking, simple wind and battery models, synthetic sensors, an error-state MEKF, and synthetic GNSS pseudorange/range-rate estimation.

The quadrotor reads `config/quadrotor_x500.json`. The file labels its parameters `simulator_authored_unmeasured`: the component masses, inertias, motor coefficients and time constants are copied from a simulator configuration and have not been calibrated against a fabricated aircraft. The assembly code recomputes the centre of mass and inertia with the parallel-axis theorem and checks the declared derived fields.

## Model and interfaces

The vehicle state uses ENU position and velocity and a body-to-world rotation matrix. Translational acceleration includes gravity, rotor thrust, body-frame linear and quadratic drag, angular-rate coupling, and an optional external force. Rotational acceleration uses the rigid-body Euler equation. Rotor speed follows an exact first-order response over each time step; thrust is proportional to squared speed. The X-frame allocation matrix is calculated from rotor positions and turn directions in the manifest. Rotor saturation is applied independently, so a saturated command need not preserve the requested total wrench.

`MultiplicativeEKF15` carries 15 navigation variables and an augmented barometer-bias error state, giving a 16 by 16 covariance. It supports IMU propagation, motion-capture pose, position, altitude, and pressure updates. The GNSS functions consume supplied satellite states; they do not propagate an orbital constellation. Sensor and environment noise are configurable, seeded software models.

## Run and validate

From the repository root, install the project dependencies and test this subsystem:

```sh
python -m pip install -e '.[dev]'
python -m pytest -q aerospace/tests
```

To regenerate the motor response comparison, run:

```sh
python -m aerospace.experiments.motor_response_parity
```

Each run writes a unique directory under `outputs/motor_characterisation/` with CSV traces, a plot, a manifest and SHA-256 hashes. The comparison transcribes Gazebo Sim 8's first-order filter equation and evaluates both updates in Python. It does not launch Gazebo or compare live joint telemetry.

## Evidence and limits

The unit tests check selected analytical cases, input validation, estimator covariance behaviour and deterministic outputs. They are software checks, not physical validation. The retained motor campaign reports agreement to floating-point precision between two implementations of the same first-order equation at three time steps; this is equation-level numerical parity only.

The turbulence and battery models have no recorded calibration against atmospheric or battery data. The GNSS tests use synthetic satellite positions and do not include a real ephemeris, multipath, ionospheric delay or field receiver. The package contains a quadrotor only: it has no hexacopter or fixed-wing model. The Lee controller gains have no recorded flight-tuning or stability-envelope evidence. ROS 2 and Gazebo integration is documented separately and is not implied by these Python tests.

The files `rigid_body/so3_se3.py` and `rigid_body/lie_groups.py` contain overlapping SO(3) functions because different modules use their existing interfaces. They are retained pending a compatibility review.
