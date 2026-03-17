"""Tests for prodilink.recorder - data recorder."""
from __future__ import annotations

import json
import time
from unittest.mock import patch

from prodilink.recorder import DataRecorder, RecordingDataType


class TestRecorderLifecycle:
    def test_enable_start_record_stop(self):
        rec = DataRecorder()
        rec.enable()
        assert rec.enabled is True

        rec.start(metadata="test session")
        assert rec.recording is True

        rec.record_sample(RecordingDataType.PRESSURE, 1.0, 0.5)
        rec.record_sample(RecordingDataType.ACC_X, 2.0, 100.0)
        rec.stop()
        assert rec.recording is False

        data = json.loads(rec.to_json())
        assert data["metadata"] == "test session"
        assert data["sample_count"] == 2
        assert len(data["samples"]) == 2
        assert data["samples"][0]["type"] == "PRESSURE"
        assert data["samples"][0]["value"] == 0.5
        assert data["samples"][1]["type"] == "ACC_X"

    def test_to_json_includes_data_types(self):
        rec = DataRecorder()
        rec.enable()
        rec.start(data_types=[RecordingDataType.PRESSURE, RecordingDataType.FSR])
        data = json.loads(rec.to_json())
        assert data["data_types"] == ["PRESSURE", "FSR"]

    def test_record_imu(self):
        rec = DataRecorder()
        rec.enable()
        rec.start()
        rec.record_imu(1.0, 0.1, 0.2, 0.3, 0.4, 0.5, 0.6)
        rec.stop()
        data = json.loads(rec.to_json())
        assert data["sample_count"] == 1
        sample = data["samples"][0]
        assert sample["type"] == "imu"
        assert sample["acc"] == [0.1, 0.2, 0.3]
        assert sample["gyro"] == [0.4, 0.5, 0.6]

    def test_record_pressure_convenience(self):
        rec = DataRecorder()
        rec.enable()
        rec.start()
        rec.record_pressure(1.0, 0.75)
        data = json.loads(rec.to_json())
        assert data["samples"][0]["type"] == "PRESSURE"
        assert data["samples"][0]["value"] == 0.75

    def test_filtered_data_types(self):
        rec = DataRecorder()
        rec.enable()
        rec.start(data_types=[RecordingDataType.PRESSURE])
        rec.record_sample(RecordingDataType.PRESSURE, 1.0, 0.5)
        rec.record_sample(RecordingDataType.ACC_X, 2.0, 100.0)
        data = json.loads(rec.to_json())
        assert data["sample_count"] == 1
        assert data["samples"][0]["type"] == "PRESSURE"

    def test_duration_tracked(self):
        rec = DataRecorder()
        rec.enable()
        rec.start()
        data = json.loads(rec.to_json())
        assert data["duration"] >= 0


class TestRecorderDisabled:
    def test_start_does_nothing_when_disabled(self):
        rec = DataRecorder()
        rec.start(metadata="ignored")
        assert rec.recording is False

    def test_record_sample_ignored_when_not_recording(self):
        rec = DataRecorder()
        rec.record_sample(RecordingDataType.PRESSURE, 1.0, 0.5)
        assert rec._samples == []

    def test_record_imu_ignored_when_not_recording(self):
        rec = DataRecorder()
        rec.record_imu(1.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0)
        assert rec._samples == []

    def test_record_event_ignored_when_not_recording(self):
        rec = DataRecorder()
        rec.record_event("gesture", "TAP")
        assert rec._events == []

    def test_disable_stops_recording(self):
        rec = DataRecorder()
        rec.enable()
        rec.start()
        assert rec.recording is True
        rec.disable()
        assert rec.recording is False
        assert rec.enabled is False


class TestRecorderMaxDuration:
    def test_stops_after_max_duration(self):
        rec = DataRecorder()
        rec.enable()

        base = 1000.0
        with patch("prodilink.recorder.time.monotonic", side_effect=[
            base,            # start() sets _start_time
            base + 0.5,      # first record_sample check
            base + 1.5,      # second record_sample check — exceeds max_duration
        ]):
            rec.start(max_duration=1.0)
            rec.record_sample(RecordingDataType.PRESSURE, 1.0, 0.1)
            rec.record_sample(RecordingDataType.PRESSURE, 2.0, 0.2)

        assert rec.recording is False
        assert len(rec._samples) == 1

    def test_zero_max_duration_means_unlimited(self):
        rec = DataRecorder()
        rec.enable()
        rec.start(max_duration=0.0)
        for i in range(100):
            rec.record_sample(RecordingDataType.PRESSURE, float(i), 0.5)
        assert len(rec._samples) == 100
        assert rec.recording is True


class TestRecorderEvents:
    def test_record_event_stores_correctly(self):
        rec = DataRecorder()
        rec.enable()
        rec.start()
        rec.record_event("gesture", "TAP")
        rec.record_event("gesture", "DOUBLE_TAP")

        data = json.loads(rec.to_json())
        assert len(data["events"]) == 2
        assert data["events"][0]["type"] == "gesture"
        assert data["events"][0]["value"] == "TAP"
        assert data["events"][1]["value"] == "DOUBLE_TAP"
        assert "timestamp" in data["events"][0]

    def test_event_timestamp_is_relative(self):
        rec = DataRecorder()
        rec.enable()

        base = 1000.0
        with patch("prodilink.recorder.time.monotonic", side_effect=[
            base,          # start()
            base + 2.5,    # record_event()
        ]):
            rec.start()
            rec.record_event("test", "val")

        assert abs(rec._events[0]["timestamp"] - 2.5) < 0.001


class TestRecorderClear:
    def test_clear_resets_state(self):
        rec = DataRecorder()
        rec.enable()
        rec.start(metadata="session")
        rec.record_sample(RecordingDataType.PRESSURE, 1.0, 0.5)
        rec.record_event("gesture", "TAP")
        rec.clear()
        assert rec._samples == []
        assert rec._events == []
        assert rec._start_time == 0.0
        assert rec.recording is False

    def test_clear_preserves_enabled(self):
        rec = DataRecorder()
        rec.enable()
        rec.start()
        rec.clear()
        assert rec.enabled is True

    def test_to_json_after_clear(self):
        rec = DataRecorder()
        rec.enable()
        rec.start()
        rec.record_sample(RecordingDataType.PRESSURE, 1.0, 0.5)
        rec.clear()
        data = json.loads(rec.to_json())
        assert data["sample_count"] == 0
        assert data["duration"] == 0


class TestRecordingDataTypeEnum:
    def test_all_values_sequential(self):
        for i, member in enumerate(RecordingDataType):
            assert member.value == i

    def test_pressure_value(self):
        assert RecordingDataType.PRESSURE == 22

    def test_member_count(self):
        assert len(RecordingDataType) == 23
