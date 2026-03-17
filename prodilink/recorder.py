"""Data recorder for buffering sensor data and exporting as JSON.

Pure-Python replacement for the native C++ recorder from the official SDK.
"""
from __future__ import annotations

import json
import time
from dataclasses import dataclass, field
from enum import IntEnum


class RecordingDataType(IntEnum):
    SNC_TIMESTAMP = 0
    SNC_APP_TIMESTAMP = 1
    SNC_BUTTON = 2
    SNC_1 = 3
    SNC_2 = 4
    SNC_3 = 5
    ACC_TIMESTAMP = 6
    ACC_APP_TIMESTAMP = 7
    ACC_BUTTON = 8
    ACC_X = 9
    ACC_Y = 10
    ACC_Z = 11
    GYRO_TIMESTAMP = 12
    GYRO_APP_TIMESTAMP = 13
    GYRO_BUTTON = 14
    GYRO_X = 15
    GYRO_Y = 16
    GYRO_Z = 17
    BUTTON = 18
    FSR = 19
    NEURAL_OUTPUT_A = 20
    NEURAL_OUTPUT_B = 21
    PRESSURE = 22


@dataclass
class DataRecorder:
    enabled: bool = False
    recording: bool = False
    _metadata: str = ""
    _data_types: list[RecordingDataType] = field(default_factory=list)
    _start_time: float = 0.0
    _max_duration: float = 0.0
    _samples: list[dict[str, object]] = field(default_factory=list)
    _events: list[dict[str, object]] = field(default_factory=list)

    def enable(self) -> None:
        self.enabled = True

    def disable(self) -> None:
        self.enabled = False
        self.recording = False

    def start(
        self,
        metadata: str = "",
        data_types: list[RecordingDataType] | None = None,
        max_duration: float = 0.0,
    ) -> None:
        if not self.enabled:
            return
        self._metadata = metadata
        self._data_types = data_types or list(RecordingDataType)
        self._max_duration = max_duration
        self._start_time = time.monotonic()
        self._samples = []
        self._events = []
        self.recording = True

    def stop(self) -> None:
        self.recording = False

    def record_sample(
        self, data_type: RecordingDataType, timestamp: float, value: float
    ) -> None:
        if not self.recording:
            return
        if self._max_duration > 0 and (time.monotonic() - self._start_time) > self._max_duration:
            self.stop()
            return
        if data_type in self._data_types:
            self._samples.append({
                "type": data_type.name,
                "timestamp": timestamp,
                "value": value,
            })

    def record_imu(
        self,
        timestamp: float,
        ax: float,
        ay: float,
        az: float,
        gx: float,
        gy: float,
        gz: float,
    ) -> None:
        if not self.recording:
            return
        self._samples.append({
            "type": "imu",
            "timestamp": timestamp,
            "acc": [ax, ay, az],
            "gyro": [gx, gy, gz],
        })

    def record_pressure(self, timestamp: float, pressure: float) -> None:
        self.record_sample(RecordingDataType.PRESSURE, timestamp, pressure)

    def record_event(self, event_type: str, event_value: str) -> None:
        if not self.recording:
            return
        self._events.append({
            "type": event_type,
            "value": event_value,
            "timestamp": time.monotonic() - self._start_time,
        })

    def to_json(self) -> str:
        return json.dumps({
            "metadata": self._metadata,
            "duration": time.monotonic() - self._start_time if self._start_time else 0,
            "data_types": [dt.name for dt in self._data_types],
            "sample_count": len(self._samples),
            "samples": self._samples,
            "events": self._events,
        }, indent=2)

    def clear(self) -> None:
        self._samples = []
        self._events = []
        self._start_time = 0.0
        self.recording = False
