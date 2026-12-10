# AeroNet native simulation core

This C++20/Eigen module is the recovered Antigrav numerical core. It provides
matrix and stability routines, adaptive ODE and seeded SDE integration,
SO(3)/SE(3) rigid-body stepping, EKF/UKF estimators, and a simple multi-agent
double-integrator simulation. `core/include/aeronet/vehicles/multirotor.hpp`
adds parameterised 4+ rotor vertical-thrust dynamics with per-rotor reaction
moments and asymmetric first-order motor response. It is a research foundation;
it does not yet include aerodynamic vehicle forces or control allocation and
is not the integrated aircraft simulator. The swarm safety term is not a
verified collision-avoidance guarantee.

The original source remains at `Downloads/AeroNet Antigrav`. That directory
has no Git metadata. The copied source paths and SHA-256 values are recorded in
`SOURCE_PROVENANCE.sha256`; `core/CMakeLists.txt` remains byte-identical to its
source. The top-level CMake file adds the kernel test and joins the core build.

## Build and test

Requirements: CMake 3.20 or later, a C17/C++20 compiler, and Eigen3 3.4.

```sh
cmake -S simulation/cpp -B /tmp/aeronet_cpp_build -DCMAKE_BUILD_TYPE=Release
cmake --build /tmp/aeronet_cpp_build --parallel 1
ctest --test-dir /tmp/aeronet_cpp_build --output-on-failure
```

The build directory is outside the repository so generated objects and
executables do not enter research history.
