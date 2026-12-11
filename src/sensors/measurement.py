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
import math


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
        """

        if not math.isfinite(self.t):
            raise ValueError(f"t must be finite, got {self.t}")

        if self.z.ndim != 1:
            raise ValueError(f"z must be 1-D with shape (m,), got shape {self.z.shape}")
        if self.z.shape[0] == 0:
            raise ValueError("z must have at least one element")

        m = self.z.shape[0]
        if self.R.shape != (m, m):
            raise ValueError(f"R must have shape ({m}, {m}), got {self.R.shape}")
        
        if not np.allclose(self.R, self.R.T):
            raise ValueError("R must be symmetric")

        try:
            np.linalg.cholesky(self.R)
        except np.linalg.LinAlgError:
            raise ValueError("R must be positive definite") from None   

        z = np.array(self.z, dtype=float)   # np.array copies by default
        R = np.array(self.R, dtype=float)
        z.setflags(write=False)
        R.setflags(write=False)
        object.__setattr__(self, "z", z)
        object.__setattr__(self, "R", R)
        

    @property
    def dim(self) -> int:
        """Dimension m of the measurement vector z."""
        return self.z.shape[0]
       # raise NotImplementedError
