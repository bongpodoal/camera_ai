cmake_minimum_required(VERSION 3.8)
project(lane_chip_nodes)
find_package(ament_cmake REQUIRED)
# 파이썬 노드 (칩 추론 · 실전 기록) — rclpy + depthai(시스템 python3) 사용
install(PROGRAMS scripts/lane_chip_node.py scripts/realtest_record.py scripts/lane_cam_node.py scripts/lane_cam_direct_node.py scripts/lane_live_viewer.py scripts/analysis_logger.py DESTINATION lib/${PROJECT_NAME})
install(DIRECTORY launch DESTINATION share/${PROJECT_NAME})
ament_package()
