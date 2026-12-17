cmake_minimum_required(VERSION 3.20)
project(AeroNetFlightTraceAudit LANGUAGES CXX)

add_executable(traceAudit "trace audit.cpp")
target_compile_features(traceAudit PRIVATE cxx_std_20)
target_compile_options(traceAudit PRIVATE -Wall -Wextra -Wpedantic)

add_executable(controllerCycleAudit "controller cycle audit.cpp")
target_compile_features(controllerCycleAudit PRIVATE cxx_std_20)
target_compile_options(controllerCycleAudit PRIVATE -Wall -Wextra -Wpedantic)
