package mudraAndroidSDK.model;

import mudraAndroidSDK.enums.BandMode;
import mudraAndroidSDK.enums.HandType;
import mudraAndroidSDK.enums.ScrollDirection;

/* loaded from: MudraAndroidSDK.aar:classes.jar:mudraAndroidSDK/model/FirmwareStatus.class */
public class FirmwareStatus {
    private byte[] generalStatus = null;
    private byte[] airMouseStatus = null;
    private static final int SNC_ENABLED_INDEX = 14;
    private static final int ACC_ENABLED_INDEX = 6;
    private static final int GYRO_ENABLED_INDEX = 5;
    private static final int QUATERNION_ENABLED_INDEX = 4;
    private static final int NAVIGATION_ENABLED_INDEX = 10;
    private static final int GESTURE_ENABLED_INDEX = 11;
    private static final int PRESSURE_ENABLED_INDEX = 15;
    private static final int AIR_TOUCH_ENABLED_INDEX = 19;
    private static final int DEVICE_MODE_INDEX = 1;
    private static final int SENDS_NAVIGATION_TO_HID_ENABLED_INDEX = 2;
    private static final int SENDS_GESTURE_TO_HID_ENABLED_INDEX = 4;
    private static final int SENDS_NAVIGATION_TO_APP_ENABLED_INDEX = 3;
    private static final int HAND_INDEX = 9;
    private static final int POINTER_SPEED_X_INDEX = 10;
    private static final int POINTER_SPEED_Y_INDEX = 11;
    private static final int SCROLL_SPEED_INDEX = 15;
    private static final int SCROLL_DIRECTION_INDEX = 16;
    private static final int BAND_MODE_INDEX = 17;
    private static final double POINTER_SPEED_SCALE = 1.3d;

    public void update(byte[] data) {
        if (data[0] == DEVICE_MODE_INDEX) {
            this.generalStatus = data;
        } else if (data[0] == SENDS_NAVIGATION_TO_HID_ENABLED_INDEX) {
            this.airMouseStatus = data;
        }
    }

    public boolean isNavigationEnabled() {
        return this.generalStatus != null && this.generalStatus[10] == DEVICE_MODE_INDEX;
    }

    public int getDeviceMode() {
        if (this.airMouseStatus != null) {
            return this.airMouseStatus[DEVICE_MODE_INDEX];
        }
        return -1;
    }

    public boolean isGestureEnabled() {
        return this.generalStatus != null && this.generalStatus[11] == DEVICE_MODE_INDEX;
    }

    public boolean isPressureEnabled() {
        return this.generalStatus != null && this.generalStatus[15] == DEVICE_MODE_INDEX;
    }

    public boolean isSncEnabled() {
        return this.generalStatus != null && this.generalStatus[SNC_ENABLED_INDEX] == DEVICE_MODE_INDEX;
    }

    public boolean isAccEnabled() {
        return this.generalStatus != null && this.generalStatus[ACC_ENABLED_INDEX] == DEVICE_MODE_INDEX;
    }

    public boolean isGyroEnabled() {
        return this.generalStatus != null && this.generalStatus[GYRO_ENABLED_INDEX] == DEVICE_MODE_INDEX;
    }

    public boolean isQuaternionEnabled() {
        return this.generalStatus != null && this.generalStatus[4] == DEVICE_MODE_INDEX;
    }

    public boolean isSendsNavigationToAppEnabled() {
        return this.airMouseStatus != null && this.airMouseStatus[SENDS_NAVIGATION_TO_APP_ENABLED_INDEX] == DEVICE_MODE_INDEX;
    }

    public boolean isSendsNavigationToHIDEnabled() {
        return this.airMouseStatus != null && this.airMouseStatus[SENDS_NAVIGATION_TO_HID_ENABLED_INDEX] == DEVICE_MODE_INDEX;
    }

    public boolean isSendsGestureToHIDEnabled() {
        return this.airMouseStatus != null && this.airMouseStatus[4] == DEVICE_MODE_INDEX;
    }

    public boolean isAirTouchEnabled() {
        return this.generalStatus != null && this.generalStatus[AIR_TOUCH_ENABLED_INDEX] == DEVICE_MODE_INDEX;
    }

    public HandType getHandType() {
        return (this.airMouseStatus == null || this.airMouseStatus[HAND_INDEX] != DEVICE_MODE_INDEX) ? HandType.RIGHT : HandType.LEFT;
    }

    public int getPointerSpeedX() {
        if (this.airMouseStatus != null) {
            return (int) Math.round(this.airMouseStatus[10] / POINTER_SPEED_SCALE);
        }
        return 0;
    }

    public int getPointerSpeedY() {
        if (this.airMouseStatus != null) {
            return (int) Math.round(this.airMouseStatus[11] / POINTER_SPEED_SCALE);
        }
        return 0;
    }

    public int getScrollSpeed() {
        if (this.airMouseStatus != null) {
            return this.airMouseStatus[15];
        }
        return 0;
    }

    public ScrollDirection getScrollDirection() {
        if (this.airMouseStatus != null) {
            return ScrollDirection.fromValue(this.airMouseStatus[SCROLL_DIRECTION_INDEX]);
        }
        return null;
    }

    public BandMode getBandMode() {
        if (this.airMouseStatus != null) {
            return BandMode.fromValue(this.airMouseStatus[BAND_MODE_INDEX]);
        }
        return null;
    }
}
