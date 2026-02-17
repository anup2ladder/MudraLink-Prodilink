package mudraAndroidSDK.interfaces.callback;

import mudraAndroidSDK.enums.SecondDevice;

/* loaded from: MudraAndroidSDK.aar:classes.jar:mudraAndroidSDK/interfaces/callback/OnSecondaryDeviceCallBacks.class */
public interface OnSecondaryDeviceCallBacks {
    void onPaired(SecondDevice secondDevice, boolean z);

    void onUnpaired(SecondDevice secondDevice, boolean z);

    void onChanged(SecondDevice secondDevice, boolean z);

    void onListInitialized();
}
