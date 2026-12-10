# Antigrav recovery progress

**Date:** 11 December 2026

## Recovered C++ core

Located `/mnt/c/Users/Adil/Downloads/AeroNet Antigrav`, the Antigrav workspace
named by the existing session handover. It contains a C++20/Eigen numerical
core, C17 kernels, aerospace estimation and integration routines, plus a ROS 2
package and Gazebo assets. There is no `.git` repository in this workspace, so
its source revision and commit ancestry cannot be recovered. The original tree
was left unchanged.

Copied the C++ core and C kernels into `simulation/cpp/`, retaining upstream
relative paths and omitting compiled binaries. All recovered source checksums
pass against `simulation/cpp/SOURCE_PROVENANCE.sha256`. The copy is additive;
the Antigrav source remains intact.

Validation before copying:

- `cmake -S '/mnt/c/Users/Adil/Downloads/AeroNet Antigrav/core' -B /tmp/aeronet_antigrav_core_build -DCMAKE_BUILD_TYPE=Release` — configured successfully with GCC 13.3, CMake 3.28.3 and Eigen 3.4.0.
- `cmake --build /tmp/aeronet_antigrav_core_build --target aeronet_core --parallel 1` — static core built successfully.
- `cmake --build /tmp/aeronet_antigrav_core_build --target test_core test_core_comprehensive test_eigen_aerospace_core --parallel 1` — all three test executables built.
- `ctest --test-dir /tmp/aeronet_antigrav_core_build --output-on-failure` — 3/3 passed.

Primary-tree validation:

- `cmake -S simulation/cpp -B /tmp/aeronet_cpp_build -DCMAKE_BUILD_TYPE=Release && cmake --build /tmp/aeronet_cpp_build --parallel 1 && ctest --test-dir /tmp/aeronet_cpp_build --output-on-failure` — static and shared C++ libraries and four tests built; 4/4 CTest tests passed.
- `cd simulation/cpp && sha256sum -c SOURCE_PROVENANCE.sha256` — all 20 recovered source files matched.

The software includes numerical rigid-body, estimation and swarm primitives;
it does not yet constitute a validated multi-UAV aerospace simulator.

Next: build and run CTest from `simulation/cpp`, then reconcile the distinct
aircraft dynamics and ROS/Gazebo package as separate milestones. Preserve the
existing recorded SITL outputs and unresolved failures.

ASJ

## C++ multirotor dynamics

Added `aeronet::vehicles::MultirotorModel` on the recovered C++ SE(3) stepper.
It accepts explicit mass, inertia and rotor parameters; computes vertical rotor
thrust and arm/reaction moments; and advances each motor with an exact
first-order update using separate rise and fall time constants. Four- and
six-rotor symmetric configurations, single-rotor wrench signs, hover, motor
rise/fall and invalid time-step handling are covered.

Validation: `cmake --build /tmp/aeronet_cpp_build --parallel 1` completed and
`ctest --test-dir /tmp/aeronet_cpp_build --output-on-failure` passed 5/5 tests.
The constants in the new unit test are synthetic analytical fixtures, not
aircraft calibration. Aerodynamic drag, a control allocator and validation
against Gazebo or measured aircraft data remain outstanding.

ASJ
