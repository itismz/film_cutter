from __future__ import annotations

import numpy as np


def make_two_strip_negative_scan() -> np.ndarray:
    image = np.zeros((240, 180, 3), dtype=np.uint16)
    strips = [(10, 70), (100, 160)]
    frame_tops = [10, 75, 150]
    frame_height = 50
    values = [12000, 32000, 52000]
    for strip_index, (left, right) in enumerate(strips):
        image[:, left:right] = 5000
        for frame_index, top in enumerate(frame_tops):
            bottom = top + frame_height
            value = values[(strip_index + frame_index) % len(values)]
            image[top:bottom, left + 3:right - 3] = value
            image[top:bottom, left + 3:right - 3, 1] = min(value + 3000, 65535)
    return image
