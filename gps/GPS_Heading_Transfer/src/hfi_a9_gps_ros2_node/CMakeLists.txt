cmake_minimum_required(VERSION 3.5)
project(hfi_a9_gps_ros2_node)
set(CMAKE_VERBOSE_MAKEFILE ON)
# Set CMAKE_BUILD_TYPE
set(CMAKE_BUILD_TYPE Release)
# Default to C99
if(NOT CMAKE_C_STANDARD)
  set(CMAKE_C_STANDARD 99)
endif()
# Default to C++17
if(NOT CMAKE_CXX_STANDARD)
  set(CMAKE_CXX_STANDARD 17)
endif()
if(ALIAS_ROS2_TF2)
  add_definitions(-Dtf2=ros2_tf2)
  add_definitions(-Dtf2_ros=ros2_tf2_ros)
  add_definitions(-Dmessage_filters=ros2_message_filters)
endif()
# Check the ROS 2 distribution and define a macro
if("$ENV{ROS_DISTRO}" STREQUAL "humble")
    message(STATUS "Building for ROS 2 Humble")
    add_definitions(-DROS2_DISTRO_HUMBLE)
elseif("$ENV{ROS_DISTRO}" STREQUAL "jazzy")
    message(STATUS "Building for ROS 2 Jazzy")
    add_definitions(-DROS2_DISTRO_JAZZY)
else()
    message(WARNING "ROS 2 distribution $ENV{ROS_DISTRO} is not recommended for this MATLAB version. Use 'ROS 2 Jazzy' for this MATLAB version.")
    message(WARNING "Building for ROS 2 Jazzy")
    add_definitions(-DROS2_DISTRO_JAZZY)
endif()
# find dependencies
find_package(ament_cmake REQUIRED)
find_package(ament_cmake_ros REQUIRED)
find_package( builtin_interfaces REQUIRED)
find_package( geometry_msgs REQUIRED)
find_package( halla_waypoint_msgs REQUIRED)
find_package( hfi_a9_heading_msgs REQUIRED)
find_package( rclcpp REQUIRED)
find_package( sensor_msgs REQUIRED)
find_package( std_msgs REQUIRED)
# Add package include directories
include_directories("${CMAKE_CURRENT_SOURCE_DIR}/include/hfi_a9_gps_ros2_node")
set (CMAKE_SKIP_BUILD_RPATH false)
set (CMAKE_BUILD_WITH_INSTALL_RPATH true)
set (CMAKE_INSTALL_RPATH "${CMAKE_INSTALL_PREFIX}/lib")
set (CMAKE_INSTALL_RPATH_USE_LINK_PATH TRUE)
# Node
add_executable(hfi_a9_gps_ros2_node 
src/mlros2_sub.cpp
src/atan2.cpp
src/builtin_interfaces_TimeStruct.cpp
src/geometry_msgs_PointStruct.cpp
src/geometry_msgs_PoseStampedStruct.cpp
src/geometry_msgs_PoseStruct.cpp
src/geometry_msgs_QuaternionStruct.cpp
src/halla_waypoint_msgs_ExternalHeadingStruct.cpp
src/hfi_a9_gps_ros2_node.cpp
src/hfi_a9_gps_ros2_node_data.cpp
src/hfi_a9_gps_ros2_node_initialize.cpp
src/hfi_a9_gps_ros2_node_terminate.cpp
src/hfi_a9_heading_msgs_GnssAuxStruct.cpp
src/hfi_a9_heading_msgs_GnssCourseStruct.cpp
src/hfi_a9_heading_msgs_HeadingStatusStruct.cpp
src/hfi_a9_heading_msgs_HeadingStruct.cpp
src/hfi_gps_step.cpp
src/hypot.cpp
src/main.cpp
src/mod.cpp
src/ros2_structmsg_conversion.cpp
src/ros2publisher.cpp
src/ros2subscriber.cpp
src/rtGetInf.cpp
src/rtGetNaN.cpp
src/rt_nonfinite.cpp
src/sensor_msgs_NavSatFixStruct.cpp
src/sensor_msgs_NavSatStatusStruct.cpp
src/setQOSProfile.cpp
src/std_msgs_HeaderStruct.cpp
)
if(CMAKE_COMPILER_IS_GNUCXX OR CMAKE_CXX_COMPILER_ID MATCHES "Clang")
target_compile_options(hfi_a9_gps_ros2_node PUBLIC 
  $<$<OR:$<COMPILE_LANGUAGE:CXX>,$<COMPILE_LANGUAGE:C>>:
  -Wall -Wextra -Wpedantic
  >)
endif()
target_compile_options(hfi_a9_gps_ros2_node PRIVATE
  $<$<OR:$<COMPILE_LANGUAGE:CXX>,$<COMPILE_LANGUAGE:C>>:
  -D__MW_TARGET_USE_HARDWARE_RESOURCES_H__
  -DROS2_PROJECT
  -DSTACK_SIZE=200000
  -DMODEL=hfi_a9_gps_ros2_node
  >
  )
ament_target_dependencies(
  hfi_a9_gps_ros2_node
  "builtin_interfaces"
  "geometry_msgs"
  "halla_waypoint_msgs"
  "hfi_a9_heading_msgs"
  "rclcpp"
  "sensor_msgs"
  "std_msgs"
)
target_include_directories(hfi_a9_gps_ros2_node PUBLIC
  $<BUILD_INTERFACE:${CMAKE_CURRENT_SOURCE_DIR}/include>
  $<INSTALL_INTERFACE:include>)
target_link_libraries(hfi_a9_gps_ros2_node 
	${CMAKE_DL_LIBS}
    )
install(TARGETS hfi_a9_gps_ros2_node
  EXPORT export_${PROJECT_NAME}
  DESTINATION lib/${PROJECT_NAME})
ament_export_include_directories(
  include
)
foreach(file_i ${CUDA_BINS})
add_custom_command(
                   TARGET hfi_a9_gps_ros2_node
                   POST_BUILD
                   COMMAND ${CMAKE_COMMAND}
                   ARGS -E copy ${PROJECT_SOURCE_DIR}/src/${file_i} ${CMAKE_INSTALL_PREFIX}/hfi_a9_gps_ros2_node_ert_rtw/${file_i}
				   )
add_custom_command(
                   TARGET hfi_a9_gps_ros2_node
                   POST_BUILD
                   COMMAND ${CMAKE_COMMAND}
                   ARGS -E copy ${PROJECT_SOURCE_DIR}/src/${file_i} ${CMAKE_INSTALL_PREFIX}/codegen/exe/hfi_a9_gps_ros2_node/${file_i}
				   )				   
endforeach(file_i)
ament_package()
# Generated on Thu Nov 12 22:44:38 2026
