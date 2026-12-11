"""The interface every sensor's measurement model implements.

Mirrors the triple (h^(s), H^(s), R^(s)) in paper Ch. 2, "A common measurement
interface", and Ch. 6, "Adding a sensor". The ego filter (Ch. 5) and the
tracker (Ch. 6) are written against this interface only, so adding a sensor
means adding one SensorModel subclass and nothing else.

Division of work with Measurement:
    - noise(z) is called once, when a processed reading is packaged as a
      Measurement (see measurement()); the result is stored in Measurement.R.
    - The filter never calls noise(). It uses meas.R, and calls h, jacobian
      and residual at every update:

          y = model.residual(meas.z, model.h(x))
          H = model.jacobian(x)
          S = H @ P @ H.T + meas.R
"""

from __future__ import annotations

from abc import ABC, abstractmethod

import numpy as np

from sensors.measurement import Measurement


class SensorModel(ABC):
    """How a state maps to what one sensor would measure.

    One instance per physical sensor on the rig, built from the rig config.
    Each subclass documents which state x it expects (ego state or track
    state) and what the components of z are.

    Attributes:
        name: Sensor identifier; matches Measurement.sensor
            (e.g. "radar_front").
        T_Vs: 4x4 mounting transform taking sensor-frame coordinates to
            vehicle-frame coordinates (paper Ch. 2).
    """

    def __init__(self, name: str, T_Vs: np.ndarray) -> None:
        self.name = name
        self.T_Vs = T_Vs

    @property
    @abstractmethod
    def dim(self) -> int:
        """Measurement dimension m."""

    @abstractmethod
    def h(self, x: np.ndarray) -> np.ndarray:
        """Expected measurement for state x.

        Args:
            x: State vector, shape (n,).

        Returns:
            Predicted measurement z_pred, shape (m,), in the same frame and
            component order as the sensor's Measurement.z.
        """

    @abstractmethod
    def jacobian(self, x: np.ndarray) -> np.ndarray:
        """Jacobian H = dh/dx, evaluated at x.

        Args:
            x: State vector, shape (n,).

        Returns:
            H, shape (m, n).
        """

    @abstractmethod
    def noise(self, z: np.ndarray) -> np.ndarray:
        """Noise covariance R for a measured value z.

        Takes the measured value rather than the state, because it is called
        when a reading is packaged, before any state is involved. Lets noise
        depend on the reading itself (e.g. camera range noise grows with
        range).

        Args:
            z: Measured value, shape (m,).

        Returns:
            R, shape (m, m), symmetric positive definite.
        """ 
         

    def residual(self, z: np.ndarray, z_pred: np.ndarray) -> np.ndarray:
        """Innovation z - z_pred.

        The default is plain subtraction, which is right for sensors without
        angle components (GNSS, IMU). Sensors that measure angles (radar,
        camera) override this to wrap those components into [-pi, pi).

        Args:
            z: Measured value, shape (m,).
            z_pred: Predicted value h(x), shape (m,).

        Returns:
            Residual, shape (m,).
        """
        return z - z_pred

    def measurement(self, t: float, z: np.ndarray, frame: str) -> Measurement:
        """Package a processed reading as a Measurement.
        Args:
            t: Timestamp in simulation time, seconds.
            z: Measured value, shape (m,).
            frame: Name of the frame z is expressed in.

        Returns:
            The validated Measurement.
        """
        return Measurement(t=t, sensor=self.name, z=z, R=self.noise(z), frame=frame)
