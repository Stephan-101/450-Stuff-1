from diction import joint_angles
from rules import MOBILITY_TEST_RANGES

# Test For Python Dictionary
def test_valid_sides():
    for joint, movements in joint_angles.items():
        for movement, sides in movements.items():
            assert set(sides) in ({"left", "right"}, {"midline"}), \
                f"{joint} {movement} unrecognized sides: {set(sides)}"

def test_valid_ranges():
    for joint, movements in joint_angles.items():
        for movement, sides in movements.items():
            for side, (low, high) in sides.items():
                assert low <= high, f"{joint} {movement} {side}: min > max"

def test_spot_checks_against_chart():
    assert joint_angles["knee"]["flexion"]["left"] == (0, 135)
    assert joint_angles["neck"]["flexion"]["midline"] == (0, 45)
    assert joint_angles["lower_back"]["flexion"]["midline"] == (0, 60)
    assert joint_angles["thumb"]["mp_flexion"]["right"] == (0, 50)
    assert joint_angles["thumb"]["ip_flexion"]["left"] == (0, 80)

# Test For Mobility Ranges
def test_cutoffs_are_numbers():
    for key, rule in MOBILITY_TEST_RANGES.items():
        assert "floor_range" in rule or "ceiling_range" in rule, key
        for name, value in rule.items():
            assert isinstance(value, (int, float)), f"{key} {name}"

def test_cutoffs_are_positive():
    for key, rule in MOBILITY_TEST_RANGES.items():
        for name, value in rule.items():
            assert value > 0, f"{key} {name}"

def test_expected_values():
    assert MOBILITY_TEST_RANGES["kneeToWall.distanceCm"]["floor_range"] == 12.5
    assert MOBILITY_TEST_RANGES["kneeToWall.shinTilt"]["floor_range"] == 45
    assert MOBILITY_TEST_RANGES["squat.hipFlexion"]["floor_range"] == 74
    assert MOBILITY_TEST_RANGES["squat.kneeFlexion"]["floor_range"] == 88
    assert MOBILITY_TEST_RANGES["squat.ankleDorsiflexion"]["floor_range"] == 17

# Test for Baseline Ranges
from rules import BASELINE_RANGES

def test_baseline_ranges_are_ordered():
    for key, (low, high) in BASELINE_RANGES.items():
        assert low <= high, f"{key}: min > max"

def test_left_and_right_match():
    for key, rng in BASELINE_RANGES.items():
        if key.startswith("left."):
            twin = "right." + key[len("left."):]
            assert twin in BASELINE_RANGES, f"{twin} is missing"
            assert BASELINE_RANGES[twin] == rng, f"{key} and {twin} differ"

def test_front_and_back_match():
    for key, rng in BASELINE_RANGES.items():
        if key.startswith("front."):
            twin = "back." + key[len("front."):]
            if twin in BASELINE_RANGES:
                assert BASELINE_RANGES[twin] == rng, f"{key} and {twin} differ"

from rules import BASELINE_RANGES

def test_baseline_ranges_are_ordered():
    for key, (low, high) in BASELINE_RANGES.items():
        assert low <= high, f"{key}: min > max"

def test_left_and_right_match():
    for key, rng in BASELINE_RANGES.items():
        if key.startswith("left."):
            twin = "right." + key[len("left."):]
            assert twin in BASELINE_RANGES, f"{twin} is missing"
            assert BASELINE_RANGES[twin] == rng, f"{key} and {twin} differ"

def test_front_and_back_match():
    for key, rng in BASELINE_RANGES.items():
        if key.startswith("front."):
            twin = "back." + key[len("front."):]
            if twin in BASELINE_RANGES:
                assert BASELINE_RANGES[twin] == rng, f"{key} and {twin} differ"

def is_restricted_test(key, value):
    """True if value falls on the restricted side of the threshold."""
    rule = MOBILITY_TEST_RANGES[key]
    if "floor_range" in rule and value < rule["floor_range"]:
        return True
    if "ceiling_range" in rule and value > rule["ceiling_range"]:
        return True
    return False

def test_below_cutoff_is_restricted():
    assert is_restricted_test("squat.kneeFlexion", 60) is True

def test_above_cutoff_is_healthy():
    assert is_restricted_test("squat.kneeFlexion", 120) is False

def test_exactly_on_cutoff_is_healthy():
    assert is_restricted_test("squat.kneeFlexion", 88) is False