cmake_minimum_required(VERSION 3.8)
project(lane_nodes)
if(NOT CMAKE_BUILD_TYPE)
  set(CMAKE_BUILD_TYPE Release)
endif()
set(CMAKE_CXX_STANDARD 17)
# 생성 코드(RANSAC)가 MATLAB 과 같은 결과를 내도록 곱셈·덧셈 융합(FMA) 최적화를 끈다.
# 켜 두면 aarch64 에서 5402프레임 중 6프레임의 후보가 달라짐(경계에 걸린 인라이어 판정). 끄면 모두 일치(4e-14 이하).
add_compile_options(-ffp-contract=off)
find_package(ament_cmake REQUIRED)
find_package(rclcpp REQUIRED)
find_package(std_msgs REQUIRED)
find_package(lane_msgs REQUIRED)

# MATLAB Coder 생성 코드: 두 노드는 별개 실행 파일이라 서로 같은 이름의 생성 파일(rt_nonfinite 등)이 충돌하지 않는다
file(GLOB CAND_GEN gen/cand/*.cpp)
file(GLOB STD_GEN  gen/std/*.cpp)

add_executable(lane_cand_node src/lane_cand_node.cpp ${CAND_GEN})
target_include_directories(lane_cand_node PRIVATE gen/cand gen/common)
ament_target_dependencies(lane_cand_node rclcpp lane_msgs)

add_executable(lane_state_node src/lane_state_node.cpp ${STD_GEN})
target_include_directories(lane_state_node PRIVATE gen/std gen/common)
ament_target_dependencies(lane_state_node rclcpp std_msgs lane_msgs)

install(TARGETS lane_cand_node lane_state_node DESTINATION lib/${PROJECT_NAME})
install(PROGRAMS tools/replay_and_record.py DESTINATION lib/${PROJECT_NAME})
install(DIRECTORY launch DESTINATION share/${PROJECT_NAME})
ament_package()
