from ctypes import POINTER, c_float, c_int, c_void_p, c_char_p, c_uint8, c_int32, c_size_t, Structure, c_char
import ctypes
from typing import Callable, List, Optional
from mudra_sdk.models.enums import AirMouseButton, GestureType, ModelType, PressureType, RecordingDataType, NavigationDirectionGesture
import mudra_sdk.models.mudra as mudraModule


OnGestureDataReceivedCallback = Callable[[GestureType], None]
OnAirMouseButtonChangedReceivedCallback = Callable[[AirMouseButton], None]
OnNavigationAxisReceivedCallback = Callable[[int, int], None]
OnNavigationDirectionReceivedCallback = Callable[[NavigationDirectionGesture], None]

OnChargingStateChangedCallback = Callable[[bool], None]
OnBatteryLevelChangedCallback = Callable[[int], None]

ComputationHandle = c_void_p
OnRawDataCallback = Callable[[int, List[float], int, float, List[float]], None]
OnRawDataCallbackC = ctypes.CFUNCTYPE(None, c_int, POINTER(c_float), c_int, c_int, c_float, POINTER(c_float))

OnPressureCallback = Callable[[float], None]
OnPressureCallbackC = ctypes.CFUNCTYPE(None, c_float)

GestureCallbackC = ctypes.CFUNCTYPE(None, c_int)
OnAirMouseButtonChangedCallbackC = ctypes.CFUNCTYPE(None, c_uint8)


class ByteBuffer(Structure):
    _fields_ = [
        ("data", POINTER(c_uint8)),
        ("length", c_size_t),
    ]


class ComputationWrapper:
    _native_lib = None
    _snc_rms_count = 3
    
    def __init__(self, index: int, model_path: str = "./", writable_path: str = "./"):
        self._ensure_native_lib_loaded()
        self._initialize_native_lib()

        self._handle = ComputationWrapper._native_lib.create_computation(
            index,
            model_path.encode(),
            writable_path.encode(),
        )
        if not self._handle:
            raise RuntimeError("Failed to create computation")

    @classmethod
    def _ensure_native_lib_loaded(cls):
        if cls._native_lib is None:
            cls._native_lib = mudraModule.Mudra().get_native_library()
        if cls._native_lib is None:
            raise RuntimeError("Native library is not loaded")

    @classmethod
    def _initialize_native_lib(cls):
        lib = cls._native_lib
        
        lib.create_computation.argtypes = [c_int, c_char_p, c_char_p]
        lib.create_computation.restype = ComputationHandle

        lib.handle_data.argtypes = [ComputationHandle, POINTER(c_uint8), ctypes.c_size_t]
        lib.handle_data.restype = None

        lib.is_data_needed.argtypes = [ComputationHandle, c_int]
        lib.is_data_needed.restype = ctypes.c_bool

        lib.set_on_snc_ready.argtypes = [ComputationHandle, OnRawDataCallbackC]
        lib.set_on_snc_ready.restype = None

        lib.set_on_imu_acc_ready.argtypes = [ComputationHandle, OnRawDataCallbackC]
        lib.set_on_imu_acc_ready.restype = None

        lib.set_on_imu_gyro_ready.argtypes = [ComputationHandle, OnRawDataCallbackC]
        lib.set_on_imu_gyro_ready.restype = None

        lib.set_on_pressure_ready.argtypes = [ComputationHandle, OnPressureCallbackC, c_int]
        lib.set_on_pressure_ready.restype = None

        lib.set_on_navigation_axis_ready.argtypes = [ComputationHandle, ctypes.c_bool]
        lib.set_on_navigation_axis_ready.restype = None

        lib.set_on_navigation_direction_ready.argtypes = [ComputationHandle, ctypes.c_bool]
        lib.set_on_navigation_direction_ready.restype = None

        lib.set_on_embedded_airtouch_ready.argtypes = [ComputationHandle, ctypes.c_bool]
        lib.set_on_embedded_airtouch_ready.restype = None

        lib.set_on_gesture_ready.argtypes = [ComputationHandle, GestureCallbackC]
        lib.set_on_gesture_ready.restype = None

        lib.set_on_airmouse_button_changed.argtypes = [ComputationHandle, OnAirMouseButtonChangedCallbackC]
        lib.set_on_airmouse_button_changed.restype = None

        lib.set_model_type.argtypes = [ComputationHandle, c_int]
        lib.set_model_type.restype = None

        lib.set_license_for_app.argtypes = [c_char_p]
        lib.set_license_for_app.restype = None

        lib.set_license.argtypes = [c_int, c_char_p]
        lib.set_license.restype = None

        lib.has_license.argtypes = [ComputationHandle, c_int]
        lib.has_license.restype = ctypes.c_bool

        lib.get_licenses_request_url.argtypes = []
        lib.get_licenses_request_url.restype = c_char_p

        lib.get_licenses_key.argtypes = [c_int]
        lib.get_licenses_key.restype = c_char_p

        lib.get_firmware_command.argtypes = [c_int32]
        lib.get_firmware_command.restype = ByteBuffer

        lib.free_firmware_buffer.argtypes = [POINTER(c_uint8)]
        lib.free_firmware_buffer.restype = None

        ### ----------------------- Data Recorder Functions ----------------------- ###

        lib.enable_recording.argtypes = [ComputationHandle]
        lib.enable_recording.restype = None

        lib.disable_recording.argtypes = [ComputationHandle]
        lib.disable_recording.restype = None

        lib.start_recording.argtypes = [ComputationHandle, c_char_p, POINTER(c_int), c_int, c_int]
        lib.start_recording.restype = ctypes.c_bool

        lib.record_pressure.argtypes = [ComputationHandle, ctypes.c_float]
        lib.record_pressure.restype = None

        lib.add_video.argtypes = [ComputationHandle, c_char_p, c_char_p]
        lib.add_video.restype = None

        lib.stop_recording.argtypes = [ComputationHandle]
        lib.stop_recording.restype = None

        lib.is_recording_enabled.argtypes = [ComputationHandle]
        lib.is_recording_enabled.restype = ctypes.c_bool

        lib.record_event.argtypes = [ComputationHandle, c_int, c_char_p]
        lib.record_event.restype = None

        lib.get_json_recording.argtypes = [ComputationHandle]
        lib.get_json_recording.restype = c_char_p

        lib.fill_json_buffer.argtypes = [ComputationHandle]
        lib.fill_json_buffer.restype = ctypes.c_void_p

        lib.free_shared_buffer.argtypes = [ctypes.c_void_p]
        lib.free_shared_buffer.restype = None


    def is_data_needed(self, index: int) -> bool:
        return bool(self._native_lib.is_data_needed(self._handle, index))

    def handle_data(self, data: bytes, length: int) -> None:
        buf = (c_uint8 * length).from_buffer_copy(data)
        self._native_lib.handle_data(self._handle, buf, c_size_t(length))

    def _create_raw_callback_wrapper(self, callback: OnRawDataCallback, rms_count: int = 0):
        def _native_cb(
            timestamp: int,
            data_ptr: POINTER(c_float),
            data_len: int,
            frequency: int,
            frequency_std: float,
            rms_ptr: POINTER(c_float),
        ):
            data = [data_ptr[i] for i in range(data_len)]
            rms = [rms_ptr[i] for i in range(rms_count)] if rms_count > 0 else []
            callback(timestamp, data, frequency, frequency_std, rms)
        return OnRawDataCallbackC(_native_cb)

    def _set_raw_callback(self, setter_func, callback: OnRawDataCallback | None, rms_count: int = 0):
        if callback is None:
            setter_func(self._handle, ctypes.cast(0, OnRawDataCallbackC))
            return None
        callback_ref = self._create_raw_callback_wrapper(callback, rms_count)
        setter_func(self._handle, callback_ref)
        return callback_ref

    def set_on_snc_ready(self, callback: OnRawDataCallback | None) -> None:
        self._snc_callback_ref = self._set_raw_callback(
            self._native_lib.set_on_snc_ready, callback, self._snc_rms_count
        )

    def set_on_imu_acc_ready(self, callback: OnRawDataCallback | None) -> None:
        self._imu_acc_callback_ref = self._set_raw_callback(
            self._native_lib.set_on_imu_acc_ready, callback, 0
        )

    def set_on_imu_gyro_ready(self, callback: OnRawDataCallback | None) -> None:
        self._imu_gyro_callback_ref = self._set_raw_callback(
            self._native_lib.set_on_imu_gyro_ready, callback, 0
        )

    def set_on_pressure_ready(self, callback: OnPressureCallback | None, pressure_type: PressureType) -> None:
        if callback is None:
            self._native_lib.set_on_pressure_ready(self._handle, ctypes.cast(0, OnPressureCallbackC), pressure_type.value_int)
            return None
        def _native_cb(pressure_data: float):
            callback(pressure_data)
        callback_ref = OnPressureCallbackC(_native_cb)
        self._native_lib.set_on_pressure_ready(self._handle, callback_ref, pressure_type.value_int)

    def set_on_navigation_axis_ready(self, active: bool) -> None:
        self._native_lib.set_on_navigation_axis_ready(self._handle, ctypes.c_bool(active))

    def set_on_navigation_direction_ready(self, active: bool) -> None:
        self._native_lib.set_on_navigation_direction_ready(self._handle, ctypes.c_bool(active))

    def set_air_touch_active(self, active: bool) -> None:
        self._native_lib.set_on_embedded_airtouch_ready(self._handle, ctypes.c_bool(active))

    def set_on_gesture_ready(self, callback: OnGestureDataReceivedCallback | None) -> None:
        if callback is None:
            self._native_lib.set_on_gesture_ready(self._handle, ctypes.cast(0, GestureCallbackC))
            return None
        def _native_cb(gesture_type: int):
            callback(GestureType.from_value(gesture_type))
        callback_ref = GestureCallbackC(_native_cb)
        self._gesture_callback_ref = callback_ref
        self._native_lib.set_on_gesture_ready(self._handle, callback_ref)

    def set_on_button_changed(self, callback: OnAirMouseButtonChangedReceivedCallback | None) -> None:
        if callback is None:
            self._native_lib.set_on_airmouse_button_changed(self._handle, ctypes.cast(0, OnAirMouseButtonChangedCallbackC))
            return None
        def _native_cb(button: int):
            callback(AirMouseButton.from_value(button))
        callback_ref = OnAirMouseButtonChangedCallbackC(_native_cb)
        self._airmouse_button_callback_ref = callback_ref
        self._native_lib.set_on_airmouse_button_changed(self._handle, callback_ref)

    @staticmethod
    def set_license_for_app(license_name: str):
        ComputationWrapper._ensure_native_lib_loaded()
        ComputationWrapper._initialize_native_lib()
        ComputationWrapper._native_lib.set_license_for_app(license_name.encode())

    @staticmethod
    def set_license(license: int, license_str: str):
        ComputationWrapper._ensure_native_lib_loaded()
        ComputationWrapper._initialize_native_lib()
        ComputationWrapper._native_lib.set_license(c_int(license), license_str.encode())

    def has_license(self, license: int) -> bool:
        return bool(self._native_lib.has_license(self._handle, c_int(license)))

    @staticmethod
    def get_licenses_request_url() -> str:
        ComputationWrapper._ensure_native_lib_loaded()
        ComputationWrapper._initialize_native_lib()
        result = ComputationWrapper._native_lib.get_licenses_request_url()
        # c_char_p should automatically convert to bytes, but handle both cases
        if isinstance(result, int):
            # If ctypes returns an int (pointer address), convert it to a string
            return ctypes.string_at(result).decode('utf-8')
        return result.decode('utf-8') if isinstance(result, bytes) else str(result)

    @staticmethod
    def get_licenses_key(license: int) -> str:
        ComputationWrapper._ensure_native_lib_loaded()
        ComputationWrapper._initialize_native_lib()
        result = ComputationWrapper._native_lib.get_licenses_key(c_int(license))
        # c_char_p should automatically convert to bytes, but handle both cases
        if isinstance(result, int):
            # If ctypes returns an int (pointer address), convert it to a string
            return ctypes.string_at(result).decode('utf-8')
        return result.decode('utf-8') if isinstance(result, bytes) else str(result)

    def set_model_type(self, model_type: ModelType):
        self._native_lib.set_model_type(self._handle, c_int(model_type.value_int))

    @staticmethod
    def get_firmware_command_bytes(command: int) -> bytes:
        ComputationWrapper._ensure_native_lib_loaded()
        ComputationWrapper._initialize_native_lib()
        buf = ComputationWrapper._native_lib.get_firmware_command(c_int32(command))

        array_ptr = ctypes.cast(buf.data, POINTER(c_uint8 * buf.length))
        result = bytes(array_ptr.contents)
        
        ComputationWrapper._native_lib.free_firmware_buffer(buf.data)
        return result
    
    ### ----------------------- Data Recorder Functions ----------------------- ###

    def enable_recording(self) -> None:
        self._native_lib.enable_recording(self._handle)

    def disable_recording(self) -> None:
        self._native_lib.disable_recording(self._handle)

    def start_recording( self, information_json_string: str, recording_types: POINTER(c_int), recording_types_length: int, record_time: int) -> bool:
        return self._native_lib.start_recording(self._handle, information_json_string.encode(), recording_types, recording_types_length, record_time)

    def stop_recording(self) -> None:
        self._native_lib.stop_recording(self._handle)

    def get_json_recording(self) -> str:
        return self._native_lib.get_json_recording(self._handle).decode("utf-8")

    def is_recording_enabled(self) -> bool:
        return bool(self._native_lib.is_recording_enabled(self._handle))

    def record_pressure(self, pressure: float) -> None:
        self._native_lib.record_pressure(self._handle, pressure)

    def add_video(self, video_description: str, video_path: str) -> None:
        self._native_lib.add_video(self._handle, video_description.encode(), video_path.encode())

    def record_event(self, event_type: int, event: str) -> None:
        self._native_lib.record_event(self._handle, event_type, event.encode())

    def fill_json_buffer(self):
        return self._native_lib.fill_json_buffer(self._handle)

    def free_shared_buffer(self, ptr):
        self._native_lib.free_shared_buffer(ptr)


