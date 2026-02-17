package mudraAndroidSDK.interfaces;

import mudraAndroidSDK.enums.AirMouseCommand;
import mudraAndroidSDK.enums.ConnectionState;
import mudraAndroidSDK.enums.GestureType;
import mudraAndroidSDK.enums.SampleType;
import mudraAndroidSDK.enums.SecondDevice;
import mudraAndroidSDK.model.BatteryInformation;

/* loaded from: MudraAndroidSDK.aar:classes.jar:mudraAndroidSDK/interfaces/BleCallbacks.class */
public interface BleCallbacks {
    void handleIMU(byte[] bArr);

    void handleSNC(byte[] bArr);

    void onPressureReady(float f);

    void onGestureReady(GestureType gestureType);

    void onFirmwareStatusUpdated(byte[] bArr);

    void onNavigationReadyDelta(int i, int i2);

    void onBatteryLevelChanged(int i);

    void onFirmwareVersionReady(String str);

    void onAirMouseCalibrationFinished();

    void onChargingStatusChanged(boolean z);

    void onSampleTypeChanged(SampleType sampleType);

    void onConnectionStateChanged(ConnectionState connectionState);

    void onSecondaryDevicePairedSuccess(SecondDevice secondDevice);

    void onSecondaryDevicePairedFailed(SecondDevice secondDevice);

    void onSecondaryDeviceUnpairedSuccess(SecondDevice secondDevice);

    void onSecondaryDeviceUnpairedFailed(SecondDevice secondDevice);

    void onSecondaryDeviceChangedSuccess(SecondDevice secondDevice);

    void onSecondaryDeviceChangedFailed(SecondDevice secondDevice);

    void onSecondaryDevicesListInitialized();

    void onBatteryInformationReceived(BatteryInformation batteryInformation);

    void onButtonChanged(AirMouseCommand airMouseCommand);

    void onSerialNumberLeftPartReceived(long j);

    void onSerialNumberRightPartReceived(long j);
}
