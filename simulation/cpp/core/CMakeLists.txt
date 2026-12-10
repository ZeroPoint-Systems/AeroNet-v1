cmake_minimum_required(VERSION 3.20)
project(AeroNetCore LANGUAGES C CXX)

set(CMAKE_C_STANDARD 17)
set(CMAKE_C_STANDARD_REQUIRED ON)
set(CMAKE_CXX_STANDARD 20)
set(CMAKE_CXX_STANDARD_REQUIRED ON)

find_package(Eigen3 3.4 REQUIRED NO_MODULE)

option(AERONET_CORE_BUILD_TESTS "Build AeroNet core validation targets" ON)
option(AERONET_CORE_BUILD_TOOLS "Build AeroNet research executables" ON)

add_library(aeronet_kernels STATIC
    ${CMAKE_CURRENT_SOURCE_DIR}/../c_kernels/src/aeronet_kernels.c
)
target_include_directories(aeronet_kernels PUBLIC
    ${CMAKE_CURRENT_SOURCE_DIR}/../c_kernels/include
)
set_target_properties(aeronet_kernels PROPERTIES POSITION_INDEPENDENT_CODE ON)

set(AERONET_CORE_SOURCES
    src/aeronet_engine.cpp
    src/math_matrix.cpp
    src/systems_control_robustness.cpp
    src/eigen_numerical_core.cpp
    src/eigen_integrators_estimation.cpp
    src/multirotor.cpp
    src/multirotor_allocator.cpp
    src/fixed_wing.cpp
)

add_library(aeronet_core STATIC ${AERONET_CORE_SOURCES})
target_include_directories(aeronet_core PUBLIC
    ${CMAKE_CURRENT_SOURCE_DIR}/include
)
target_link_libraries(aeronet_core PUBLIC aeronet_kernels Eigen3::Eigen)
target_compile_options(aeronet_core PRIVATE -Wall -Wextra)

add_library(aeronet_core_shared SHARED
    ${AERONET_CORE_SOURCES}
    bindings/c_api.cpp
)
set_target_properties(aeronet_core_shared PROPERTIES OUTPUT_NAME aeronet_core)
target_include_directories(aeronet_core_shared PUBLIC
    ${CMAKE_CURRENT_SOURCE_DIR}/include
)
target_link_libraries(aeronet_core_shared PUBLIC aeronet_kernels Eigen3::Eigen)
target_compile_options(aeronet_core_shared PRIVATE -Wall -Wextra)

if(AERONET_CORE_BUILD_TESTS)
enable_testing()

add_executable(test_core tests/test_core.cpp)
target_link_libraries(test_core PRIVATE aeronet_core)
add_test(NAME CoreUnitTests COMMAND test_core)

add_executable(test_core_comprehensive tests/test_core_comprehensive.cpp)
target_link_libraries(test_core_comprehensive PRIVATE aeronet_core)
add_test(NAME CoreComprehensiveTests COMMAND test_core_comprehensive)

add_executable(test_eigen_aerospace_core tests/test_eigen_aerospace_core.cpp)
target_link_libraries(test_eigen_aerospace_core PRIVATE aeronet_core)
add_test(NAME EigenAerospaceCoreTests COMMAND test_eigen_aerospace_core)

add_executable(test_multirotor tests/test_multirotor.cpp)
target_link_libraries(test_multirotor PRIVATE aeronet_core)
add_test(NAME MultirotorModelTests COMMAND test_multirotor)

add_executable(test_multirotor_allocator tests/test_multirotor_allocator.cpp)
target_link_libraries(test_multirotor_allocator PRIVATE aeronet_core)
add_test(NAME MultirotorAllocatorTests COMMAND test_multirotor_allocator)

add_executable(test_fixed_wing_model tests/test_fixed_wing_model.cpp)
target_link_libraries(test_fixed_wing_model PRIVATE aeronet_core)
add_test(NAME FixedWingModelTests COMMAND test_fixed_wing_model)
endif()

if(AERONET_CORE_BUILD_TOOLS)
add_executable(multirotor_allocation_sweep apps/multirotor_allocation_sweep.cpp)
target_link_libraries(multirotor_allocation_sweep PRIVATE aeronet_core)
endif()
