# CAN FD 0x320 송신 노드만 실행 (/lane/post 를 받아 20 Hz 로 송신)
#   가상 CAN 시험:  can_interface:=vcan0  (만들기: sudo modprobe vcan; sudo ip link add dev vcan0 type vcan; sudo ip link set vcan0 mtu 72; sudo ip link set up vcan0)
#   실제 장치:      can_interface:=can0   (설정: sudo ip link set can0 type can bitrate 500000 dbitrate 2000000 fd on; sudo ip link set up can0)
#                   CAN FD 비트레이트 = 기본 500 kbit/s, 데이터(BRS) 2 Mbit/s (AURIX 와 같게)
from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument
from launch.substitutions import LaunchConfiguration
from launch_ros.actions import Node

def generate_launch_description():
    return LaunchDescription([
        DeclareLaunchArgument('can_interface', default_value='vcan0'),
        Node(package='lane_can_nodes', executable='lane_can_tx_node', name='lane_can_tx_node', output='screen',
             parameters=[{'can_interface': LaunchConfiguration('can_interface'), 'can_id': 0x320, 'period_ms': 50, 'brs': True,
                          'min_speed': 0, 'max_speed': 300, 'valid_length': 700, 'stale_timeout_s': 0.5,
                          'crc_init': 0xFF, 'crc_xorout': 0xFF, 'crc_id_order': 'be'}]),
    ])
