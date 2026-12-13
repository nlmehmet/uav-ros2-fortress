# Lesson 1 · Can the height look right when data is missing?

**Question.** You see the airframe settle at the expected height. How could you tell if a pose disappeared earlier in the run?

Run `python3 scripts/aerolab.py` from the repository root. Read `results` in order. Each entry evaluates the same [stand recording](../../evidence/stand.csv) with one controlled change at most. The input comes from a [Gazebo Fortress run](https://github.com/nlmehmet/uav-ros2-fortress/actions/runs/49164173607) on GitHub Actions.

## Read the time column

Gazebo publishes poses at 25 Hz. Divide one second by 25 to get 0.04 seconds, or 40 milliseconds. The CSV uses nanoseconds, so divide the difference between successive `stamp_ns` values by 1,000,000 to get milliseconds.

| Zero-based pose index | Simulation time | Measured z |
| --- | ---: | ---: |
| 29 | 1.20 s | 0.6740 m |
| 30 | 1.24 s | 0.6692 m |
| 31 | 1.28 s | 0.6643 m |

The `missing_pose` case removes index 30. The clock jumps from 1.20 to 1.28 seconds. The [validator](../../scripts/stand_trace.py) flags the 80 ms interval after index 29 because it exceeds 60 ms. The replay also has only 79 poses. A live subscriber could continue until it receives 80, so a count alone can miss a gap.

## Compare the forces with the data

At rest the spring supports the 1 kg mass. Gravity pulls with 9.81 N, so a 40 N/m spring deflects by `9.81 / 40 = 0.24525 m`. Subtract that from the initial 0.9 m to predict `0.65475 m`. The validator averages the last ten readings and allows 10 mm of error.

| Case | Longest interval | Mean of last ten heights | Detected problems |
| --- | ---: | ---: | --- |
| Recorded baseline | 40 ms | 0.654894 m | None |
| One pose removed | 80 ms | 0.654894 m | Short trace and time gap |
| 20 mm added to each height | 40 ms | 0.674894 m | Resting height |

Only the first row comes directly from the simulator. The other two are replay experiments. Removing an early sample leaves the final ten heights intact. Adding a constant offset leaves the timing intact. Each check answers a different question.

## Exercise

Predict whether the same validator will catch a 5 mm upward offset. Try it in memory from the repository root.

```bash
PYTHONPATH=scripts python3 - <<'PY'
from aerolab import REFERENCE
from stand_trace import evaluate, read_trace

poses = read_trace(REFERENCE)
shifted = [p._replace(z_m=p.z_m + 0.005) for p in poses]
print(evaluate(shifted))
PY
```

<details>
<summary>Check your prediction</summary>

The mean becomes about 0.659894 m. Its difference from 0.65475 m is 5.144 mm, within the 10 mm tolerance. The failure list is empty. A passing test tells you which bounds held. A smaller bias can still exist.

</details>

Next, trace how the [telemetry node](../../src/uav_lab/scripts/stand_telemetry) copies the header. Which clock produced the timestamp? What additional measurement would you need to study arrival timing?
