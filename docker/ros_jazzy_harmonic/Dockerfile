FROM ros:jazzy-ros-base@sha256:c7f97b40c5f31c00622bad14535a1fda6cc4d650f3c4c1b21e898cb68e68f75c

ENV DEBIAN_FRONTEND=noninteractive
ENV QT_QPA_PLATFORM=offscreen
ENV GZ_SIM_RESOURCE_PATH=/workspace/robotics/gazebo/models:/workspace/robotics/gazebo/worlds

RUN apt-get update && apt-get install -y --no-install-recommends \
    cmake \
    ninja-build \
    libeigen3-dev \
    python3-colcon-common-extensions \
    python3-rosdep \
    python3-pytest \
    ros-jazzy-ros-gz \
    ros-jazzy-ros-gz-bridge \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /workspace
CMD ["bash"]
