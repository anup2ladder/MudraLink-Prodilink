package mudraAndroidSDK.interfaces;

import mudraAndroidSDK.model.MudraDevice;

/* loaded from: MudraAndroidSDK.aar:classes.jar:mudraAndroidSDK/interfaces/MudraDelegate.class */
public interface MudraDelegate {
    void onDeviceDiscovered(MudraDevice mudraDevice);

    void onDeviceConnecting(MudraDevice mudraDevice);

    void onDeviceConnectedByAndroidOS(MudraDevice mudraDevice);

    void onDeviceFailedToConnect(MudraDevice mudraDevice);

    void onDeviceConnected(MudraDevice mudraDevice);

    void onDeviceDisconnecting(MudraDevice mudraDevice);

    void onDeviceDisconnected(MudraDevice mudraDevice);
}
