cmake_minimum_required(VERSION 3.20)
project(AeroNetNative LANGUAGES C CXX)

include(CTest)
add_subdirectory(core)

add_executable(test_kernels c_kernels/tests/test_kernels.c)
target_link_libraries(test_kernels PRIVATE aeronet_kernels)
if(UNIX)
    target_link_libraries(test_kernels PRIVATE m)
endif()
add_test(NAME KernelUnitTests COMMAND test_kernels)
