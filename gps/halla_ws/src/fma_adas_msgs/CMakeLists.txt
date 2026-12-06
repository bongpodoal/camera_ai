cmake_minimum_required(VERSION 3.8)
project(fma_adas_msgs)

find_package(ament_cmake REQUIRED)
find_package(rosidl_default_generators REQUIRED)
find_package(std_msgs REQUIRED)

rosidl_generate_interfaces(${PROJECT_NAME}
  "msg/TrajectoryCommand.msg"
  "msg/LongitudinalConstraint.msg"
  "msg/AurixVehicleFeedback.msg"
  "msg/AurixAvoidanceDiagnostic.msg"
  DEPENDENCIES std_msgs
)

ament_export_dependencies(rosidl_default_runtime)
ament_package()
