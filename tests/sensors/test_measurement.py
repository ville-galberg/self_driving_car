"""Tests for sensors.measurement.Measurement.

The validation tests encode the TODO list in Measurement.__post_init__: a
Measurement can only be constructed from valid data, and invalid data raises
ValueError at construction.
"""

import dataclasses

import numpy as np
import pytest

from sensors.measurement import Measurement


def make(**overrides):
    """A valid 3-D radar measurement, with any field overridden."""
    fields = dict(
        t=1.25,
        sensor="radar_front",
        z=np.array([10.0, 0.1, -2.0]),
        R=np.diag([0.25, 0.01, 0.04]),
        frame="R",
    )
    fields.update(overrides)
    return Measurement(**fields)


# --- construction --------------------------------------------------------


def test_valid_measurement_keeps_its_fields():
    m = make()
    assert m.t == 1.25
    assert m.sensor == "radar_front"
    assert m.frame == "R"
    np.testing.assert_array_equal(m.z, [10.0, 0.1, -2.0])
    np.testing.assert_array_equal(m.R, np.diag([0.25, 0.01, 0.04]))


@pytest.mark.parametrize("m_dim", [1, 2, 3, 6])
def test_dim_is_length_of_z(m_dim):
    m = make(z=np.zeros(m_dim), R=np.eye(m_dim))
    assert m.dim == m_dim


def test_full_symmetric_positive_definite_R_is_accepted():
    R = np.array([[2.0, 0.5], [0.5, 1.0]])
    make(z=np.zeros(2), R=R)


def test_R_symmetric_up_to_rounding_is_accepted():
    R = np.array([[2.0, 0.5], [0.5 + 1e-14, 1.0]])
    make(z=np.zeros(2), R=R)


# --- z must be 1-D -------------------------------------------------------


@pytest.mark.parametrize(
    "z",
    [
        np.float64(3.0),  # scalar, shape ()
        np.zeros((3, 1)),  # column vector
        np.zeros((1, 3)),  # row vector
    ],
    ids=["scalar", "column", "row"],
)
def test_z_not_1d_is_rejected(z):
    with pytest.raises(ValueError):
        make(z=z)


def test_empty_z_is_rejected():
    with pytest.raises(ValueError):
        make(z=np.zeros(0), R=np.zeros((0, 0)))


# --- R must be (m, m), symmetric, positive definite ----------------------


@pytest.mark.parametrize(
    "R",
    [np.eye(2), np.eye(4), np.zeros((3, 2)), np.zeros(3)],
    ids=["too-small", "too-large", "not-square", "1-D"],
)
def test_R_wrong_shape_is_rejected(R):
    with pytest.raises(ValueError):
        make(R=R)


def test_R_not_symmetric_is_rejected():
    R = np.array([[1.0, 0.5, 0.0], [0.0, 1.0, 0.0], [0.0, 0.0, 1.0]])
    with pytest.raises(ValueError):
        make(R=R)


@pytest.mark.parametrize(
    "R",
    [
        np.diag([1.0, 0.0, 1.0]),  # singular: positive semi-definite only
        np.diag([1.0, -1.0, 1.0]),  # negative variance
        np.array([[1.0, 2.0, 0.0], [2.0, 1.0, 0.0], [0.0, 0.0, 1.0]]),  # indefinite
    ],
    ids=["singular", "negative-variance", "indefinite"],
)
def test_R_not_positive_definite_is_rejected(R):
    with pytest.raises(ValueError):
        make(R=R)


# --- t must be finite ----------------------------------------------------


@pytest.mark.parametrize("t", [np.nan, np.inf, -np.inf])
def test_non_finite_t_is_rejected(t):
    with pytest.raises(ValueError):
        make(t=t)


# --- immutability --------------------------------------------------------


def test_fields_cannot_be_reassigned():
    m = make()
    with pytest.raises(dataclasses.FrozenInstanceError):
        m.t = 2.0


def test_z_cannot_be_written_in_place():
    m = make()
    with pytest.raises(ValueError):
        m.z[0] = 99.0


def test_R_cannot_be_written_in_place():
    m = make()
    with pytest.raises(ValueError):
        m.R[0, 0] = 99.0


def test_changing_callers_arrays_does_not_change_measurement():
    z = np.array([10.0, 0.1, -2.0])
    R = np.diag([0.25, 0.01, 0.04])
    m = make(z=z, R=R)
    z[0] = 99.0
    R[0, 0] = 99.0
    assert m.z[0] == 10.0
    assert m.R[0, 0] == 0.25


def test_callers_arrays_stay_writable():
    z = np.array([10.0, 0.1, -2.0])
    R = np.diag([0.25, 0.01, 0.04])
    make(z=z, R=R)
    z[0] = 99.0
    R[0, 0] = 99.0
