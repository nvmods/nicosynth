cmake_minimum_required(VERSION 3.16)
include($ENV{IDF_PATH}/tools/cmake/project.cmake)
option(NS_PERFORMANCE_PWM_CV "Use isolated-pad protoboard PWM CV outputs instead of MCP4728" OFF)
project(nicosynth_performance)
