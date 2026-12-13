# UAV Stand Lab with ROS 2 Humble

An educational simulation of a quadrotor airframe on a vertical spring-damper stand in Gazebo Fortress. It uses the same Ubuntu 22.04, ROS 2 Humble, Gazebo Fortress and headless verification workflow as the humanoid project. The four rotors are visual geometry. The initial experiment uses gravity to move the airframe along the stand and measures its position in ROS 2.

## Headless verification

On Linux amd64 with Docker, run from the repository root:

```bash
scripts/install
scripts/validate
```

The validation script builds the `uav_lab` package with `colcon`, starts a fresh Gazebo server with an isolated network and checks the live ROS 2 pose stream. GitHub Actions runs those same commands on Ubuntu 22.04.

## Interactive simulation

With ROS 2 Humble, Gazebo Fortress and the matching `ros-humble-ros-gz` integration installed on Ubuntu 22.04, run:

```bash
source /opt/ros/humble/setup.bash
colcon build --base-paths src --executor sequential
source install/setup.bash
ros2 launch uav_lab stand.launch.py gui:=true
```

In another terminal with the workspace sourced, run `ros2 topic echo /uav_lab/airframe_pose`. The message type is `geometry_msgs/msg/PoseStamped`. The frame is `uav_stand` and its origin is the base of the stand. Positions use metres and timestamps come from Gazebo simulation time. Omit `gui:=true` for a headless launch.

## What the experiment checks

[The stand model](src/uav_lab/worlds/uav_stand.sdf) starts the 1 kg airframe at 0.9 m and constrains it to one vertical axis. A 40 N/m spring and 4 N s/m damper oppose the motion. The equilibrium prediction is `0.9 − 9.81/40 = 0.65475 m`. The [live check](scripts/check_stand.py) requires increasing timestamps, measurable vertical travel, negligible lateral motion and a settled height within 10 mm of that prediction.

The [launch file](src/uav_lab/launch/stand.launch.py) starts Gazebo, a one-way Gazebo-to-ROS bridge and the [telemetry node](src/uav_lab/scripts/stand_telemetry). The node selects the airframe transform and publishes the stamped pose on `/uav_lab/airframe_pose`.
