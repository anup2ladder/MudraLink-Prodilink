package mudraAndroidSDK.enums;

import java.util.Arrays;

/* loaded from: MudraAndroidSDK.aar:classes.jar:mudraAndroidSDK/enums/FirmwareCallbacks.class */
public enum FirmwareCallbacks {
    GESTURE_RELEASE,
    FIRMWARE_STATUS,
    NAVIGATION_DELTA,
    PRESSURE,
    GESTURE_TAP,
    GESTURE_DOUBLE_TAP,
    GESTURE_TWIST,
    GESTURE_DOUBLE_TWIST,
    ON_SAMPLE_TYPE_CHANGED,
    BAND_CONNECTION_STATUS,
    NONE;

    public static final byte[] STOP_ADVERTISING_BYTES = {10, 1};
    public static final byte[] GESTURE_TAP_BYTES = {97, 0};
    public static final byte[] GESTURE_DOUBLE_TAP_BYTES = {97, 1};
    public static final byte[] GESTURE_TWIST_BYTES = {97, 2};
    public static final byte[] GESTURE_DOUBLE_TWIST_BYTES = {97, 3};
    public static final byte[] GESTURE_RELEASE_BYTES = {89, 1};
    public static final byte[] RESET_FUEL_GAUGE_BYTES = {-109, 0};
    public static final byte[] ON_SAMPLE_TYPE_CHANGED_BYTES = {34, 0};
    public static final byte[] BAND_CONNECTION_STATUS_BYTES = {-69, 1};
    public static final int MAPPER_UPDATED_LENGTH = 87;

    public static boolean areByteArraysEqual(byte[] array1, byte[] array2) {
        if (array1.length != array2.length) {
            return false;
        }
        for (int i = 0; i < array1.length; i++) {
            if (array1[i] != array2[i]) {
                return false;
            }
        }
        return true;
    }

    public static FirmwareCallbacks fromData(byte[] data) {
        if (data.length > 0 && (data[0] == 1 || data[0] == 2)) {
            return FIRMWARE_STATUS;
        }
        if (data.length > 0 && data[0] == 96) {
            return PRESSURE;
        }
        if (data.length >= 2 && data[0] == 34) {
            return ON_SAMPLE_TYPE_CHANGED;
        }
        if (data.length >= 2 && areByteArraysEqual(Arrays.copyOfRange(data, 0, 2), GESTURE_TAP_BYTES)) {
            return GESTURE_TAP;
        }
        if (data.length >= 2 && areByteArraysEqual(Arrays.copyOfRange(data, 0, 2), GESTURE_DOUBLE_TAP_BYTES)) {
            return GESTURE_DOUBLE_TAP;
        }
        if (data.length >= 2 && areByteArraysEqual(Arrays.copyOfRange(data, 0, 2), GESTURE_TWIST_BYTES)) {
            return GESTURE_TWIST;
        }
        if (data.length >= 2 && areByteArraysEqual(Arrays.copyOfRange(data, 0, 2), GESTURE_DOUBLE_TWIST_BYTES)) {
            return GESTURE_DOUBLE_TWIST;
        }
        if (data.length >= 2 && areByteArraysEqual(Arrays.copyOfRange(data, 0, 2), GESTURE_RELEASE_BYTES)) {
            return GESTURE_RELEASE;
        }
        if (data.length >= 2 && areByteArraysEqual(Arrays.copyOfRange(data, 0, 2), BAND_CONNECTION_STATUS_BYTES)) {
            return BAND_CONNECTION_STATUS;
        }
        if (data.length > 0 && data[0] == 100) {
            return NAVIGATION_DELTA;
        }
        return NONE;
    }

    public String getDescription() {
        switch (this) {
            case GESTURE_RELEASE:
                return "GestureRelease";
            case FIRMWARE_STATUS:
                return "FirmwareStatus";
            case NAVIGATION_DELTA:
                return "NavigationDelta";
            case PRESSURE:
                return "Pressure";
            case GESTURE_TAP:
                return "GestureTap";
            case GESTURE_DOUBLE_TAP:
                return "GestureDoubleTap";
            case GESTURE_TWIST:
                return "GestureTwist";
            case GESTURE_DOUBLE_TWIST:
                return "GestureDoubleTwist";
            case NONE:
                return "None";
            default:
                return "Unknown";
        }
    }
}
