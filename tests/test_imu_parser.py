"""Tests for IMU packet parsing in prodilink.protocol."""
import struct
import pytest
from prodilink.protocol import IMUSample, parse_imu_packet, IMU_SAMPLE_SIZE


def _make_sample(ax, ay, az, gx, gy, gz) -> bytes:
    """Build a 12-byte IMU sample from 6 signed-16-bit values."""
    return struct.pack("<6h", ax, ay, az, gx, gy, gz)


class TestIMUSampleDataclass:
    def test_fields(self):
        s = IMUSample(ax=1.0, ay=2.0, az=3.0, gx=4.0, gy=5.0, gz=6.0)
        assert s.ax == 1.0
        assert s.ay == 2.0
        assert s.az == 3.0
        assert s.gx == 4.0
        assert s.gy == 5.0
        assert s.gz == 6.0

    def test_equality(self):
        a = IMUSample(1.0, 2.0, 3.0, 4.0, 5.0, 6.0)
        b = IMUSample(1.0, 2.0, 3.0, 4.0, 5.0, 6.0)
        assert a == b


class TestParseIMUPacket:
    def test_single_sample(self):
        data = _make_sample(100, -200, 300, -400, 500, -600)
        result = parse_imu_packet(data)
        assert len(result) == 1
        assert result[0] == IMUSample(100.0, -200.0, 300.0, -400.0, 500.0, -600.0)

    def test_two_samples(self):
        data = _make_sample(1, 2, 3, 4, 5, 6) + _make_sample(10, 20, 30, 40, 50, 60)
        result = parse_imu_packet(data)
        assert len(result) == 2
        assert result[0] == IMUSample(1.0, 2.0, 3.0, 4.0, 5.0, 6.0)
        assert result[1] == IMUSample(10.0, 20.0, 30.0, 40.0, 50.0, 60.0)

    def test_three_samples(self):
        data = _make_sample(0, 0, 0, 0, 0, 0) * 3
        result = parse_imu_packet(data)
        assert len(result) == 3

    def test_empty_data(self):
        assert parse_imu_packet(b"") == []

    def test_short_data(self):
        assert parse_imu_packet(b"\x01\x02\x03") == []

    def test_11_bytes_too_short(self):
        assert parse_imu_packet(b"\x00" * 11) == []

    def test_exactly_12_bytes(self):
        data = _make_sample(0, 0, 0, 0, 0, 0)
        assert len(parse_imu_packet(data)) == 1

    def test_trailing_bytes_ignored(self):
        data = _make_sample(1, 2, 3, 4, 5, 6) + b"\xff\xff"
        result = parse_imu_packet(data)
        assert len(result) == 1
        assert result[0].ax == 1.0

    def test_negative_values(self):
        data = _make_sample(-32768, 32767, -1, 0, 1, -16384)
        result = parse_imu_packet(data)
        assert len(result) == 1
        s = result[0]
        assert s.ax == -32768.0
        assert s.ay == 32767.0
        assert s.az == -1.0
        assert s.gx == 0.0
        assert s.gy == 1.0
        assert s.gz == -16384.0

    def test_values_are_floats(self):
        data = _make_sample(42, 0, 0, 0, 0, 0)
        result = parse_imu_packet(data)
        assert isinstance(result[0].ax, float)

    def test_sample_size_constant(self):
        assert IMU_SAMPLE_SIZE == 12
