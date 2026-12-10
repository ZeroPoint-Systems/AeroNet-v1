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
find_package(Eigen3 3.4 REQUIRED NO_MODULE)

add_executable(se3_flight_controller_node
  src/se3_flight_controller_node.cpp
)
target_link_libraries(se3_flight_controller_node Eigen3::Eigen)
ament_target_dependencies(se3_flight_controller_node
  rclcpp
  geometry_msgs
  nav_msgs
  sensor_msgs
  actuator_msgs
  ros_gz_interfaces
)
target_compile_options(se3_flight_controller_node PRIVATE -Wall -Wextra)

get_filename_component(AERONET_SOURCE_ROOT "${CMAKE_CURRENT_SOURCE_DIR}/../../../.." ABSOLUTE)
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
install(PROGRAMS scripts/mekf_state_estimator_node.py
  DESTINATION lib/${PROJECT_NAME}
  RENAME mekf_state_estimator_node
)

install(TARGETS se3_flight_controller_node
  DESTINATION lib/${PROJECT_NAME}
)

install(DIRECTORY launch urdf config
  DESTINATION share/${PROJECT_NAME}
  PATTERN "__pycache__" EXCLUDE
  PATTERN "*.pyc" EXCLUDE
)

ament_package()
