# AEROLAB · UAV Stand Lab with ROS 2 Humble

An educational simulation of a quadrotor airframe on a vertical spring-damper stand in Gazebo Fortress. It uses the same Ubuntu 22.04, ROS 2 Humble, Gazebo Fortress and headless verification workflow as the humanoid project. The four rotors are visual geometry. The initial experiment uses gravity to move the airframe along the stand and measures its position in ROS 2.

## Start with the recorded experiment

Can a missing pose escape a check that only looks at final height? Run the three cases on the [recorded Gazebo data](evidence/stand.csv) using Python 3.10 or later. The replay uses the Python standard library.

```bash
python3 scripts/aerolab.py
python3 scripts/test_aerolab.py -v
```

The experiment evaluates the original recording, removes one pose from a copy and adds a 20 mm height offset to a separate copy. Each result includes measured values and failure reasons. A passing experiment means every case produced the expected verdict. The first unexpected verdict stops the experiment and returns a nonzero exit code.

[First lesson and worked exercise](docs/lessons/01-telemetry.md) · [Architecture and Codex tool setup](context/ARCHITECTURE.md) · [Project goals](GOALS.md) · [Current milestone](context/CURRENT_TASK.md)

## Phase 2 · ROS 2 sensor timing

Does a late callback mean a measurement went missing? In [Lesson 2](docs/lessons/02-sensor-timing.md), trace one pose through the ROS bridge, match it to a virtual barometer reading and compare two clocks. Replay [80 recorded pairs](evidence/sensors.csv) without installing ROS.

```bash
python3 scripts/sensor_timing.py
python3 scripts/sensor_timing.py --scenario callback_pause
python3 scripts/test_sensor_timing.py -v
```

Both replays keep all 80 pairs. The tests also inject a missing pressure reading and a pressure offset. See the [worked results](docs/lessons/02-sensor-timing.md#change-one-thing-at-a-time) for the expected failures.

## Headless verification

On Linux amd64 with Docker, run from the repository root:

```bash
scripts/install
scripts/validate
```

The validation script builds `uav_lab` with `colcon`, starts a fresh Gazebo server with an isolated network and checks both ROS 2 streams. The printed directory under `artifacts/` contains `poses.csv` and `report.json` for motion, plus `sensors.csv` and `timing.json` for sensor timing. Pass the path to `poses.csv` to `python3 scripts/aerolab.py` or the path to `sensors.csv` to `python3 scripts/sensor_timing.py` to repeat the analysis. GitHub Actions runs the same commands on Ubuntu 22.04 and retains the `stand-telemetry` artifact for 14 days.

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

The [launch file](src/uav_lab/launch/stand.launch.py) starts Gazebo, a one-way Gazebo-to-ROS bridge and the [telemetry node](src/uav_lab/scripts/stand_telemetry). The node selects the airframe transform and publishes the stamped pose on `/uav_lab/airframe_pose` and the derived pressure in pascals on `/uav_lab/pressure`.
