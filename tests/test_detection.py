from filmcut.detection import DetectionConfig, detect_frames
from tests.fixtures import make_two_strip_negative_scan


def test_detect_frames_finds_two_vertical_strips_and_six_frames():
    image = make_two_strip_negative_scan()
    result = detect_frames(
        image,
        scale=1.0,
        config=DetectionConfig(expected_strips=2, start_index=1, min_frame_height=35, margin=2),
    )

    assert len(result.frames) == 6
    assert [frame.index for frame in result.frames] == [1, 2, 3, 4, 5, 6]
    assert [frame.strip_index for frame in result.frames] == [0, 0, 0, 1, 1, 1]
    assert result.warnings == []


def test_detect_frames_warns_when_expected_strip_count_differs():
    image = make_two_strip_negative_scan()
    result = detect_frames(
        image,
        scale=1.0,
        config=DetectionConfig(expected_strips=3, start_index=1, min_frame_height=35, margin=2),
    )

    assert any(warning.code == "strip_count_mismatch" for warning in result.warnings)
