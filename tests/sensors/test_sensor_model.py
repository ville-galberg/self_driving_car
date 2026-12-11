"""Tests for sensors.sensor_model.SensorModel.

The base class has no maths of its own, so these tests check the contract:
abstract methods are enforced, residual defaults to subtraction, and
measurement() packages a reading with the sensor's name and noise model.
Each concrete sensor model gets its own tests (Jacobian vs. finite
differences, hand-computed h, angle wrapping in residual).
"""

import numpy as np
import pytest

from sensors.measurement import Measurement
from sensors.sensor_model import SensorModel


class PositionSensor(SensorModel):
    """Minimal concrete model: measures (x, y) of a state [x, y, vx, vy].

    Noise grows with distance from the origin, so tests can tell whether
    measurement() really calls noise(z) with the measured value.
    """

    dim = 2

    def h(self, x):
        return x[:2]

    def jacobian(self, x):
        return np.eye(2, 4)

    def noise(self, z):
        return (1.0 + np.linalg.norm(z)) * np.eye(2)


@pytest.fixture
def model():
    return PositionSensor("gnss", np.eye(4))


# --- abstract methods are enforced ---------------------------------------


def test_base_class_cannot_be_instantiated():
    with pytest.raises(TypeError):
        SensorModel("gnss", np.eye(4))


@pytest.mark.parametrize("missing", ["dim", "h", "jacobian", "noise"])
def test_subclass_missing_a_method_cannot_be_instantiated(missing):
    members = {
        "dim": 2,
        "h": lambda self, x: x[:2],
        "jacobian": lambda self, x: np.eye(2, 4),
        "noise": lambda self, z: np.eye(2),
    }
    del members[missing]
    Incomplete = type("Incomplete", (SensorModel,), members)
    with pytest.raises(TypeError, match=missing):
        Incomplete("gnss", np.eye(4))


def test_complete_subclass_keeps_name_and_mounting(model):
    assert model.name == "gnss"
    np.testing.assert_array_equal(model.T_Vs, np.eye(4))


# --- residual ------------------------------------------------------------


def test_default_residual_is_subtraction(model):
    z = np.array([3.0, -1.0])
    z_pred = np.array([1.0, 1.0])
    np.testing.assert_array_equal(model.residual(z, z_pred), [2.0, -2.0])


def test_default_residual_is_zero_when_prediction_is_exact(model):
    x = np.array([4.0, 5.0, 1.0, 0.0])
    z = model.h(x)
    np.testing.assert_array_equal(model.residual(z, model.h(x)), [0.0, 0.0])


# --- measurement() -------------------------------------------------------


def test_measurement_returns_a_measurement(model):
    m = model.measurement(t=2.5, z=np.array([3.0, 4.0]), frame="W")
    assert isinstance(m, Measurement)


def test_measurement_fills_in_the_given_fields(model):
    m = model.measurement(t=2.5, z=np.array([3.0, 4.0]), frame="W")
    assert m.t == 2.5
    assert m.frame == "W"
    np.testing.assert_array_equal(m.z, [3.0, 4.0])


def test_measurement_uses_the_models_name(model):
    m = model.measurement(t=2.5, z=np.array([3.0, 4.0]), frame="W")
    assert m.sensor == "gnss"


def test_measurement_takes_R_from_noise_of_z(model):
    z = np.array([3.0, 4.0])  # |z| = 5, so R = 6 I
    m = model.measurement(t=2.5, z=z, frame="W")
    np.testing.assert_array_equal(m.R, 6.0 * np.eye(2))


def test_measurement_dim_matches_model_dim(model):
    m = model.measurement(t=2.5, z=np.array([3.0, 4.0]), frame="W")
    assert m.dim == model.dim


def test_measurement_with_invalid_noise_is_rejected():
    class BadNoise(PositionSensor):
        def noise(self, z):
            return -np.eye(2)  # not positive definite

    with pytest.raises(ValueError):
        BadNoise("gnss", np.eye(4)).measurement(
            t=2.5, z=np.array([3.0, 4.0]), frame="W"
        )


def test_measurement_with_non_finite_t_is_rejected(model):
    with pytest.raises(ValueError):
        model.measurement(t=np.nan, z=np.array([3.0, 4.0]), frame="W")
