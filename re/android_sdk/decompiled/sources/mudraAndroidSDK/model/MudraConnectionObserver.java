package mudraAndroidSDK.model;

import android.bluetooth.BluetoothDevice;
import androidx.annotation.NonNull;
import mudraAndroidSDK.enums.ConnectionState;
import mudraAndroidSDK.interfaces.BleCallbacks;
import no.nordicsemi.android.ble.observer.ConnectionObserver;

/* loaded from: MudraAndroidSDK.aar:classes.jar:mudraAndroidSDK/model/MudraConnectionObserver.class */
public class MudraConnectionObserver implements ConnectionObserver {
    private final BleCallbacks bleCallbacks;

    public MudraConnectionObserver(BleCallbacks bleCallbacks) {
        this.bleCallbacks = bleCallbacks;
    }

    public void onDeviceConnecting(@NonNull BluetoothDevice device) {
        this.bleCallbacks.onConnectionStateChanged(ConnectionState.CONNECTING);
    }

    public void onDeviceConnected(@NonNull BluetoothDevice device) {
        this.bleCallbacks.onConnectionStateChanged(ConnectionState.CONNECTED_BY_ANDROID_OS);
    }

    public void onDeviceFailedToConnect(@NonNull BluetoothDevice device, int reason) {
        this.bleCallbacks.onConnectionStateChanged(ConnectionState.FAILED_TO_CONNECT);
    }

    public void onDeviceReady(@NonNull BluetoothDevice device) {
        this.bleCallbacks.onConnectionStateChanged(ConnectionState.CONNECTED);
    }

    public void onDeviceDisconnecting(@NonNull BluetoothDevice device) {
        this.bleCallbacks.onConnectionStateChanged(ConnectionState.DISCONNECTING);
    }

    public void onDeviceDisconnected(@NonNull BluetoothDevice device, int reason) {
        this.bleCallbacks.onConnectionStateChanged(ConnectionState.DISCONNECTED);
    }
}
