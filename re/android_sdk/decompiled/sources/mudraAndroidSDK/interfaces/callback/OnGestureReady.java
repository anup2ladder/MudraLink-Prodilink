package mudraAndroidSDK.interfaces.callback;

import mudraAndroidSDK.enums.GestureType;

/* loaded from: MudraAndroidSDK.aar:classes.jar:mudraAndroidSDK/interfaces/callback/OnGestureReady.class */
public interface OnGestureReady extends MudraDeviceCallback {
    void run(GestureType gestureType);
}
