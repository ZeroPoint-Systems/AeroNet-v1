# ROS 2 Jazzy and Gazebo Harmonic build environment

This container provides an Ubuntu 24.04 based ROS 2 Jazzy environment with
Gazebo Harmonic integration, CMake, Eigen, colcon and rosdep. The base image is
pinned by digest. A package inventory from the successful image build should
be retained with each release because APT package versions can change.

Build from the repository root:

```sh
docker build -f docker/ros_jazzy_harmonic/Dockerfile -t aeronet-jazzy-harmonic .
```

Open a shell with the checkout mounted:

```sh
docker run --rm -it -v "$PWD:/workspace" -w /workspace aeronet-jazzy-harmonic
```

Inside the container, build the native core and ROS package:

```sh
cmake -S simulation/cpp/core -B /tmp/aeronet-core-build -G Ninja -DCMAKE_BUILD_TYPE=Release
cmake --build /tmp/aeronet-core-build --parallel
ctest --test-dir /tmp/aeronet-core-build --output-on-failure
source /opt/ros/jazzy/setup.bash
rosdep update
rosdep install --from-paths robotics/aeronet_ros2_ws/src --ignore-src -y
colcon build --base-paths robotics/aeronet_ros2_ws/src --build-base /tmp/aeronet-ros-build --install-base /tmp/aeronet-ros-install
```

Headless Gazebo checks use `gz sdf -k <world.sdf>` and
`gz sim -s -r <world.sdf>`. These check the installed tools and world/runtime
behaviour in this environment; they do not establish physical validity. GUI
rendering requires a separate display-enabled setup and is not configured by
this image.
