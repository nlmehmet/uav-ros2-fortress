from pathlib import Path

from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument, EmitEvent, ExecuteProcess, RegisterEventHandler
from launch.conditions import IfCondition, UnlessCondition
from launch.event_handlers import OnProcessExit
from launch.events import Shutdown
from launch.substitutions import LaunchConfiguration
from launch_ros.actions import Node


def generate_launch_description():
    world = str(Path(get_package_share_directory('uav_lab')) / 'worlds/uav_stand.sdf')
    gui = LaunchConfiguration('gui')
    server = ExecuteProcess(cmd=['ign', 'gazebo', '-s', '-r', world],
                            condition=UnlessCondition(gui))
    desktop = ExecuteProcess(cmd=['ign', 'gazebo', '-r', world], condition=IfCondition(gui))
    bridge = Node(package='ros_gz_bridge', executable='parameter_bridge', arguments=[
        '/model/uav_stand/pose@tf2_msgs/msg/TFMessage[gz.msgs.Pose_V',
    ])
    telemetry = Node(package='uav_lab', executable='stand_telemetry')
    return LaunchDescription([
        DeclareLaunchArgument('gui', default_value='false', choices=['true', 'false']),
        RegisterEventHandler(OnProcessExit(
            target_action=server, on_exit=[EmitEvent(event=Shutdown(reason='Gazebo exited'))])),
        RegisterEventHandler(OnProcessExit(
            target_action=desktop, on_exit=[EmitEvent(event=Shutdown(reason='Gazebo exited'))])),
        server, desktop, bridge, telemetry,
    ])
