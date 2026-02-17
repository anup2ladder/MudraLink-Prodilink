package mudraAndroidSDK.interfaces.callback;

import mudraAndroidSDK.enums.GestureType;
import mudraAndroidSDK.enums.WindowQuality;

/* loaded from: MudraAndroidSDK.aar:classes.jar:mudraAndroidSDK/interfaces/callback/OnCalibrationChanged.class */
public interface OnCalibrationChanged extends MudraDeviceCallback {
    void run(GestureType gestureType, WindowQuality windowQuality);
}
