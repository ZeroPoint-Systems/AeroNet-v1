cmake_minimum_required(VERSION 3.20)
project(AeroNetFlightTraceAudit LANGUAGES CXX)

add_executable(traceAudit "trace audit.cpp")
target_compile_features(traceAudit PRIVATE cxx_std_20)
target_compile_options(traceAudit PRIVATE -Wall -Wextra -Wpedantic)
