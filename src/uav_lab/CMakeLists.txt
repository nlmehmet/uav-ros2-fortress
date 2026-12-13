cmake_minimum_required(VERSION 3.8)
project(uav_lab)

find_package(ament_cmake REQUIRED)

install(DIRECTORY launch worlds DESTINATION share/${PROJECT_NAME})
install(PROGRAMS scripts/stand_telemetry DESTINATION lib/${PROJECT_NAME})

ament_package()
