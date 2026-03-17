"""Exception hierarchy for Prodilink.

All Prodilink-specific exceptions inherit from ProdiLinkError,
so callers can catch the base class for broad handling or
specific subclasses for targeted recovery.
"""
from __future__ import annotations


class ProdiLinkError(Exception):
    """Base exception for all Prodilink errors."""


class DeviceNotFoundError(ProdiLinkError):
    """No Mudra Link device was found during discovery."""


class ConnectionError(ProdiLinkError):
    """Failed to establish or maintain a BLE connection."""


class ConnectionTimeoutError(ConnectionError):
    """BLE connection attempt timed out."""


class NotConnectedError(ProdiLinkError):
    """Operation requires an active connection but device is not connected."""


class CommandError(ProdiLinkError):
    """Failed to send a firmware command to the device."""


class CommandTimeoutError(CommandError):
    """No response received for a firmware command within the timeout period."""


class InvalidParameterError(ProdiLinkError):
    """A method was called with an invalid parameter value."""
