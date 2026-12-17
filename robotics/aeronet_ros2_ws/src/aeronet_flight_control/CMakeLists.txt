cmake_minimum_required(VERSION 3.20)
project(aeronet_flight_control LANGUAGES CXX)

set(CMAKE_CXX_STANDARD 20)
set(CMAKE_CXX_STANDARD_REQUIRED ON)

find_package(ament_cmake REQUIRED)
find_package(ament_cmake_python REQUIRED)
find_package(rclcpp REQUIRED)
find_package(geometry_msgs REQUIRED)
find_package(nav_msgs REQUIRED)
find_package(sensor_msgs REQUIRED)
find_package(actuator_msgs REQUIRED)
find_package(ros_gz_interfaces REQUIRED)
find_package(aeronet_state_msgs REQUIRED)
find_package(Eigen3 3.4 REQUIRED NO_MODULE)

get_filename_component(AERONET_SOURCE_ROOT "${CMAKE_CURRENT_SOURCE_DIR}/../../../.." ABSOLUTE)
set(AERONET_CORE_BUILD_TESTS OFF CACHE BOOL "" FORCE)
set(AERONET_CORE_BUILD_TOOLS OFF CACHE BOOL "" FORCE)
add_subdirectory("${AERONET_SOURCE_ROOT}/simulation/cpp/core"
  "${CMAKE_CURRENT_BINARY_DIR}/aeronet_native_core")

add_executable(se3_flight_controller_node
  src/se3_flight_controller_node.cpp
)
target_link_libraries(se3_flight_controller_node aeronet_core Eigen3::Eigen)
ament_target_dependencies(se3_flight_controller_node
  rclcpp
  geometry_msgs
  nav_msgs
  sensor_msgs
  actuator_msgs
  ros_gz_interfaces
)
target_compile_options(se3_flight_controller_node PRIVATE -Wall -Wextra)

add_executable(aeronet_network_emulator_node src/network_emulator_node.cpp)
ament_target_dependencies(aeronet_network_emulator_node rclcpp aeronet_state_msgs)
target_compile_options(aeronet_network_emulator_node PRIVATE -Wall -Wextra)

add_executable(remote_state_ci_node src/remote_state_ci_node.cpp)
target_link_libraries(remote_state_ci_node aeronet_core Eigen3::Eigen)
ament_target_dependencies(remote_state_ci_node rclcpp nav_msgs aeronet_state_msgs)
target_compile_options(remote_state_ci_node PRIVATE -Wall -Wextra)

add_executable(relative_state_sensor_node "src/relative state sensor node.cpp")
ament_target_dependencies(relative_state_sensor_node rclcpp nav_msgs aeronet_state_msgs)
target_compile_options(relative_state_sensor_node PRIVATE -Wall -Wextra)

add_executable(mekf_state_estimator_node "src/mekf state estimator node.cpp")
target_link_libraries(mekf_state_estimator_node Eigen3::Eigen)
ament_target_dependencies(mekf_state_estimator_node
  rclcpp geometry_msgs nav_msgs sensor_msgs aeronet_state_msgs)
target_compile_options(mekf_state_estimator_node PRIVATE -Wall -Wextra)

ament_get_python_install_dir(PYTHON_INSTALL_DIR)
set(AMENT_CMAKE_ENVIRONMENT_HOOKS_DESC_pythonpath
  "prepend-non-duplicate;PYTHONPATH;${PYTHON_INSTALL_DIR}")
ament_environment_hooks("${CMAKE_CURRENT_SOURCE_DIR}/env-hooks/pythonpath.sh.in")
install(DIRECTORY "${AERONET_SOURCE_ROOT}/aerospace"
  DESTINATION "${PYTHON_INSTALL_DIR}"
  PATTERN "__pycache__" EXCLUDE
  PATTERN "*.pyc" EXCLUDE
  PATTERN "tests" EXCLUDE
)
install(PROGRAMS scripts/mocap_sensor_node.py
  DESTINATION lib/${PROJECT_NAME}
  RENAME mocap_sensor_node
)
install(PROGRAMS scripts/barometer_sensor_node.py
  DESTINATION lib/${PROJECT_NAME}
  RENAME barometer_sensor_node
)
install(PROGRAMS scripts/imu_sensor_node.py
  DESTINATION lib/${PROJECT_NAME}
  RENAME imu_sensor_node
)
install(TARGETS se3_flight_controller_node aeronet_network_emulator_node
  remote_state_ci_node relative_state_sensor_node mekf_state_estimator_node
  DESTINATION lib/${PROJECT_NAME}
)

install(DIRECTORY launch urdf config
  DESTINATION share/${PROJECT_NAME}
  PATTERN "__pycache__" EXCLUDE
  PATTERN "*.pyc" EXCLUDE
)
install(DIRECTORY "${AERONET_SOURCE_ROOT}/robotics/gazebo/worlds/"
  DESTINATION share/${PROJECT_NAME}/worlds
  FILES_MATCHING PATTERN "*.sdf"
)
install(DIRECTORY "${AERONET_SOURCE_ROOT}/robotics/gazebo/config/"
  DESTINATION share/${PROJECT_NAME}/gazebo_config
  FILES_MATCHING PATTERN "*.yaml"
)

ament_package()
