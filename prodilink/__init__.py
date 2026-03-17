"""Prodilink - Open-source Mudra Link controller.

No proprietary software, no license, no subscription required.
"""
from __future__ import annotations

__version__ = "0.3.0"

from .ble import BleConnection
from .classifier import ClassifierConfig, PinchDirectionClassifier
from .commands import CommandBuilder, FirmwareCommand
from .device import MudraLink
from .exceptions import (
    CommandError,
    CommandTimeoutError,
    ConnectionError as ProdiConnectionError,
    DeviceNotFoundError,
    InvalidParameterError,
    NotConnectedError,
    ProdiLinkError,
)
from .recorder import DataRecorder, RecordingDataType
from .protocol import (
    AirMouseButton,
    BandMode,
    BatteryInformation,
    ConnectionState,
    DeviceMode,
    FirmwareTarget,
    GestureType,
    HandType,
    IMUSample,
    MapperMode,
    MessageType,
    NavigationDirection,
    SampleType,
    ScrollDirection,
    SecondDeviceType,
)
from .server import ProdiServer
from .status import FirmwareStatus

__all__ = [
    "AirMouseButton",
    "BandMode",
    "BatteryInformation",
    "BleConnection",
    "ClassifierConfig",
    "CommandBuilder",
    "CommandError",
    "CommandTimeoutError",
    "ConnectionState",
    "DataRecorder",
    "DeviceMode",
    "DeviceNotFoundError",
    "FirmwareCommand",
    "FirmwareStatus",
    "FirmwareTarget",
    "GestureType",
    "HandType",
    "IMUSample",
    "InvalidParameterError",
    "MapperMode",
    "MessageType",
    "MudraLink",
    "NavigationDirection",
    "NotConnectedError",
    "PinchDirectionClassifier",
    "ProdiConnectionError",
    "ProdiLinkError",
    "ProdiServer",
    "RecordingDataType",
    "SampleType",
    "ScrollDirection",
    "SecondDeviceType",
]
