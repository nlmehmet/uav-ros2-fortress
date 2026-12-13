# Lesson 2 · Did the sensor miss a sample?

Imagine your ROS 2 program usually handles a new pose every 40 ms. Once, it waits almost 90 ms. Did Gazebo skip a measurement? To find out, compare when Gazebo sampled the stand with when your program handled each message.

## Follow one measurement

1. Gazebo publishes a list of poses at 25 Hz. The [bridge](../../src/uav_lab/launch/stand.launch.py) converts `gz.msgs.Pose_V` into `tf2_msgs/msg/TFMessage` on `/model/uav_stand/pose`.
2. The [stand_telemetry node](../../src/uav_lab/scripts/stand_telemetry) subscribes with the ROS 2 sensor data profile, which uses best-effort delivery. Its callback selects the airframe. It copies the simulation timestamp and `uav_stand` frame to two outgoing messages.
3. The [stand_check subscriber](../../scripts/check_stand.py) handles each topic in a separate callback. The ROS executor decides which ready callback runs next. Both output topics use the default reliable delivery policy with a queue depth of 10. Pair readings by their common timestamp because callback order across topics can change.

| ROS 2 topic | Message type | Field saved in the CSV | First value |
| --- | --- | --- | ---: |
| `/uav_lab/airframe_pose` | `geometry_msgs/msg/PoseStamped` | `pose.position.z` | 0.892433 m |
| `/uav_lab/pressure` | `sensor_msgs/msg/FluidPressure` | `fluid_pressure` | 101314.2754 Pa |

The virtual barometer uses `pressure = 101325 − 1.225 × 9.81 × height`. Over this short vertical guide, we assume constant air density of 1.225 kg/m³. Pressure falls as the stand rises. The checker converts pascals back to metres and allows 1 mm of disagreement. Both outputs share one height source, so agreement checks the conversion and pairing. Independent sensor accuracy remains untested.

## Read the two clocks

Open the first four rows of [sensors.csv](../../evidence/sensors.csv) from the [Gazebo run](https://github.com/nlmehmet/uav-ros2-fortress/actions/runs/49165354118). Take just the two `height_m` rows. Divide nanoseconds by one million to get milliseconds.

| Clock | Second reading minus first reading | Interval |
| --- | --- | ---: |
| Gazebo header stamp | 80,000,000 − 40,000,000 ns | 40.000000 ms |
| Monotonic time at callback entry | 2,291,885,847 − 2,252,885,336 ns | 39.000511 ms |

The first callback interval was 0.999489 ms shorter than the simulation interval. The two clocks start at different events and simulation can run at a different speed from the host. Subtracting the two columns in one row cannot tell us one-way latency.

## Change one thing at a time

From the repository root, use Python 3.10 or later. The first command reads the recording. Each subsequent command changes a copy in memory.

```bash
python3 scripts/sensor_timing.py
python3 scripts/sensor_timing.py --scenario callback_pause
python3 scripts/sensor_timing.py --scenario missing_pressure
python3 scripts/sensor_timing.py --scenario pressure_bias
```

| Case | Pairs | What to look for | Sensor verdict |
| --- | ---: | --- | --- |
| Recorded | 80 | All simulation intervals are 40 ms. Pose callbacks span 39.00–40.46 ms. | Pass |
| Inject a 50 ms pause halfway through the callback log | 80 | Longest pose callback interval reaches 89.98 ms. Both simulation streams stay regular. | Pass |
| Remove pressure at simulation time 1.24 s | 79 | Pressure stamps jump 80 ms. The matching pose is still present. | Fail |
| Add 0.25 Pa to every pressure | 80 | Reconstructed height is about 20.8 mm too low. | Fail |

The last two commands deliberately exit with code 1. Run `python3 scripts/test_sensor_timing.py -v` to check that the validator recognizes all four cases. A simulation gap over 60 ms is flagged. Callback timing is descriptive because host scheduling and simulation speed can vary. A gap in this recording alone cannot identify which component lost the sample.

## Inspect a running ROS graph

Follow the [interactive launch instructions](../../README.md#interactive-simulation). In a second terminal with the ROS workspace sourced, run the following commands. Stop the last one with Ctrl+C.

```bash
ros2 node info /stand_telemetry
ros2 topic info /uav_lab/pressure --verbose
ros2 topic echo /uav_lab/pressure --once
ros2 topic hz /uav_lab/airframe_pose
```

Find the pressure publisher, its reliability setting and the message header. The rate command uses its own subscriber, so its observed rate can differ from the 25 Hz simulation setting.

**Try a prediction.** Suppose both topics contain 80 readings, but one pressure stamp changes by a single nanosecond. How many pairs remain?

<details>
<summary>Check your answer</summary>

79. The altered stamp leaves one pose without a match and creates one unexpected pressure stamp. The counts and gap checks alone would miss this. See `test_equal_counts_can_hide_a_mismatched_timestamp` in the [tests](../../scripts/test_sensor_timing.py).

</details>
