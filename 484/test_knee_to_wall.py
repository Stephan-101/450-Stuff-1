from rules import MOBILITY_TEST_RANGES
from limitation_to_stretch_dic import LIMITATION_TO_STRETCHES, FLAGS_TO_LIMITATION

def check_for_flags(payload):
    test = payload["test"]
    flags = []
    for name, value in payload.items():
        if name == "test":
            continue
        key = test + "." + name
        rule = MOBILITY_TEST_RANGES[key]
        if "floor_range" in rule and value < rule["floor_range"]:
            flags.append((key, "low"))
        if "ceiling_range" in rule and value > rule["ceiling_range"]:
                flags.append((key, "high"))
    return flags

def flag_stretches(flags):
    stretches = []
    for key, direction in flags:
        limitation = FLAGS_TO_LIMITATION.get(key, {}).get(direction)
        if limitation is None:
            continue
        for stretch in LIMITATION_TO_STRETCHES[limitation]["stretches"]:
            if stretch not in stretches:
                stretches.append(stretch)
    return stretches

HEALTHY = {"test": "kneeToWall", "distanceCm": 9.5, "shinTilt": 38.8, "heelLift": 2}
ON_CUTOFF = {"test": "kneeToWall", "distanceCm": 8, "shinTilt": 30, "heelLift": 5}
SHORT_DISTANCE = {"test": "kneeToWall", "distanceCm": 6, "shinTilt": 38.8, "heelLift": 2}
LOW_SHIN_TILT = {"test": "kneeToWall", "distanceCm": 9.5, "shinTilt": 25, "heelLift": 2}
HEEL_LIFTS = {"test": "kneeToWall", "distanceCm": 9.5, "shinTilt": 38.8, "heelLift": 9}
ALL_BAD = {"test": "kneeToWall", "distanceCm": 6, "shinTilt": 25, "heelLift": 9}

CALF_STRETCHES = ["Wall calf stretch", "Bent-knee calf stretch"]

def test_healthy_gives_no_flags():
    assert check_for_flags(HEALTHY) == []

def test_on_cutoff_gives_no_flags():
    assert check_for_flags(ON_CUTOFF) == []

def test_short_distance():
    flags = check_for_flags(SHORT_DISTANCE)
    assert flags == [("kneeToWall.distanceCm", "low")]
    assert flag_stretches(flags) == CALF_STRETCHES

def test_low_shin_tilt():
    flags = check_for_flags(LOW_SHIN_TILT)
    assert flags == [("kneeToWall.shinTilt", "low")]
    assert flag_stretches(flags) == CALF_STRETCHES

def test_heel_lifts():
    flags = check_for_flags(HEEL_LIFTS)
    assert flags == [("kneeToWall.heelLift", "high")]
    assert flag_stretches(flags) == CALF_STRETCHES

def test_all_bad_gives_each_stretch_once():
    flags = check_for_flags(ALL_BAD)
    assert len(flags) == 3
    assert flag_stretches(flags) == CALF_STRETCHES