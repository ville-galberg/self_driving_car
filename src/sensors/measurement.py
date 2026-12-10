"""The common measurement type shared by every sensor.

Mirrors the Measurement definition in paper Ch. 2, "A common measurement
interface": a tuple (t, s, z, R, F). Every sensor's processing step emits
these, and the ego filter (Ch. 5) and the tracker (Ch. 6) consume them without
knowing which sensor produced them.

A Measurement is data only. The physics of how a state maps to a measurement
(h, its Jacobian and the noise model) belongs to the sensor's SensorModel.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np


@dataclass(frozen=True)
class Measurement:
    """One sensor reading at one instant.

    Attributes:
        t: Timestamp in simulation time, seconds.
        sensor: Sensor identifier, as named in the rig config
            (e.g. "radar_front", "camera_front", "gnss").
        z: Measured value, shape (m,), where m depends on the sensor.
        R: Noise covariance of z, shape (m, m). Carried per measurement
            because noise can vary between readings (e.g. camera range noise
            grows with range).
        frame: Name of the frame z is expressed in (e.g. "R" for the radar
            frame, "V" for the vehicle frame), matching the frame table in
            paper Ch. 2.
    """

    t: float
    sensor: str
    z: np.ndarray
    R: np.ndarray
    frame: str

    def __post_init__(self) -> None:
        """Validate the fields.

        TODO:
            - z is 1-D with shape (m,).
            - R has shape (m, m), is symmetric and positive definite.
            - t is finite.
            - Make z and R read-only (frozen=True does not stop in-place
              writes to numpy arrays).
        """

    @property
    def dim(self) -> int:
        """Dimension m of the measurement vector z."""
        raise NotImplementedError
