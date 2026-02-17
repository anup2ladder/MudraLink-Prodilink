package mudraAndroidSDK.service;

import android.bluetooth.BluetoothDevice;
import android.bluetooth.BluetoothGatt;
import android.bluetooth.BluetoothGattCharacteristic;
import android.bluetooth.BluetoothGattService;
import android.content.Context;
import android.util.Log;
import androidx.annotation.NonNull;
import java.io.UnsupportedEncodingException;
import java.nio.ByteBuffer;
import java.nio.ByteOrder;
import mudraAndroidSDK.enums.AirMouseCommand;
import mudraAndroidSDK.enums.DataReceivedType;
import mudraAndroidSDK.enums.FirmwareCallbacks;
import mudraAndroidSDK.enums.FirmwareCommand;
import mudraAndroidSDK.enums.GestureType;
import mudraAndroidSDK.enums.MessageValue;
import mudraAndroidSDK.enums.MudraCharacteristicUUID;
import mudraAndroidSDK.enums.PowerConfiguration;
import mudraAndroidSDK.enums.SampleType;
import mudraAndroidSDK.enums.SecondDevice;
import mudraAndroidSDK.enums.SecondDeviceAction;
import mudraAndroidSDK.enums.ServiceUUID;
import mudraAndroidSDK.interfaces.BleCallbacks;
import mudraAndroidSDK.interfaces.DeviceType;
import mudraAndroidSDK.interfaces.callback.OnDataReceivedCallback;
import mudraAndroidSDK.model.BatteryInformation;
import mudraAndroidSDK.model.Mudra;
import mudraAndroidSDK.model.MudraConnectionObserver;
import no.nordicsemi.android.ble.BleManager;
import no.nordicsemi.android.ble.callback.SuccessCallback;
import no.nordicsemi.android.ble.data.Data;
import org.jetbrains.annotations.NotNull;

/* loaded from: MudraAndroidSDK.aar:classes.jar:mudraAndroidSDK/service/BlePeripheral.class */
public class BlePeripheral extends BleManager {
    private static final int DEVICE_REQUESTED_MTU = 247;
    private static final byte CHARGING_STATE_TRUE = 123;
    private static final byte PRESSURE_TO_PERCENTAGE = 100;
    private static final byte BATTERY_INFORMATION_DATA_LENGTH = 22;
    private static final int BAR_CODE_DIGITS = 100000;
    private final BleCallbacks bleCallbacks;
    private final DeviceType deviceType;
    private BluetoothGattCharacteristic notifyCharacteristicSNC;
    private BluetoothGattCharacteristic notifyCharacteristicIMU;
    private BluetoothGattCharacteristic notifyCharacteristicBattery;
    private BluetoothGattCharacteristic notifyCharacteristicFirmware;
    private BluetoothGattCharacteristic notifyCharacteristicSerialLeftPartCode;
    private BluetoothGattCharacteristic notifyCharacteristicSerialRightPartNumber;
    private BluetoothGattCharacteristic notifyCharacteristicChargingState;
    private BluetoothGattCharacteristic commandCharacteristic;
    private BluetoothGattCharacteristic notifyMessageCharacteristic;

    public BlePeripheral(@NonNull Context context, BleCallbacks bleCallbacks, DeviceType deviceType) {
        super(context);
        setConnectionObserver(new MudraConnectionObserver(bleCallbacks));
        this.bleCallbacks = bleCallbacks;
        this.deviceType = deviceType;
    }

    @NonNull
    protected BleManager.BleManagerGattCallback getGattCallback() {
        return new BleManager.BleManagerGattCallback() { // from class: mudraAndroidSDK.service.BlePeripheral.1
            protected void initialize() {
                super.initialize();
                BlePeripheral.this.requestConnectionPriority(1).enqueue();
                BlePeripheral.this.requestMtu(BlePeripheral.DEVICE_REQUESTED_MTU).enqueue();
                BlePeripheral.this.setNotificationCallback(BlePeripheral.this.notifyCharacteristicSNC).with((device, data) -> {
                    BlePeripheral.this.handleDataReceived(data, DataReceivedType.SNC);
                });
                BlePeripheral.this.enableNotifications(BlePeripheral.this.notifyCharacteristicSNC).enqueue();
                BlePeripheral.this.setNotificationCallback(BlePeripheral.this.notifyCharacteristicIMU).with((device2, data2) -> {
                    BlePeripheral.this.handleDataReceived(data2, DataReceivedType.IMU);
                });
                BlePeripheral.this.enableNotifications(BlePeripheral.this.notifyCharacteristicIMU).enqueue();
                BlePeripheral.this.readCharacteristic(BlePeripheral.this.notifyCharacteristicBattery).with((device3, data3) -> {
                    BlePeripheral.this.handleDataReceived(data3, DataReceivedType.BATTERY_LEVEL);
                }).enqueue();
                BlePeripheral.this.setNotificationCallback(BlePeripheral.this.notifyCharacteristicBattery).with((device4, data4) -> {
                    BlePeripheral.this.handleDataReceived(data4, DataReceivedType.BATTERY_LEVEL);
                });
                BlePeripheral.this.enableNotifications(BlePeripheral.this.notifyCharacteristicBattery).enqueue();
                BlePeripheral.this.setNotificationCallback(BlePeripheral.this.notifyMessageCharacteristic).with((device5, data5) -> {
                    BlePeripheral.this.handleDataReceived(data5, DataReceivedType.MESSAGE);
                });
                BlePeripheral.this.enableNotifications(BlePeripheral.this.notifyMessageCharacteristic).enqueue();
                BlePeripheral.this.setNotificationCallback(BlePeripheral.this.commandCharacteristic).with((device6, data6) -> {
                    BlePeripheral.this.handleDataReceived(data6, DataReceivedType.COMMAND);
                });
                BlePeripheral.this.enableNotifications(BlePeripheral.this.commandCharacteristic).enqueue();
                BlePeripheral.this.readCharacteristic(BlePeripheral.this.notifyCharacteristicFirmware).with((device7, data7) -> {
                    BlePeripheral.this.handleDataReceived(data7, DataReceivedType.FIRMWARE_VERSION);
                }).enqueue();
                BlePeripheral.this.setNotificationCallback(BlePeripheral.this.notifyCharacteristicFirmware).with((device8, data8) -> {
                    BlePeripheral.this.handleDataReceived(data8, DataReceivedType.FIRMWARE_VERSION);
                });
                BlePeripheral.this.enableNotifications(BlePeripheral.this.notifyCharacteristicFirmware).enqueue();
                BlePeripheral.this.readCharacteristic(BlePeripheral.this.notifyCharacteristicChargingState).with((device9, data9) -> {
                    BlePeripheral.this.handleDataReceived(data9, DataReceivedType.CHARGING_STATE);
                }).enqueue();
                BlePeripheral.this.setNotificationCallback(BlePeripheral.this.notifyCharacteristicChargingState).with((device10, data10) -> {
                    BlePeripheral.this.handleDataReceived(data10, DataReceivedType.CHARGING_STATE);
                });
                BlePeripheral.this.enableNotifications(BlePeripheral.this.notifyCharacteristicChargingState).enqueue();
                BlePeripheral.this.readCharacteristic(BlePeripheral.this.notifyCharacteristicSerialRightPartNumber).with((device11, data11) -> {
                    BlePeripheral.this.handleDataReceived(data11, DataReceivedType.SERIAL_RIGHT_PART);
                }).enqueue();
                BlePeripheral.this.setNotificationCallback(BlePeripheral.this.notifyCharacteristicSerialRightPartNumber).with((device12, data12) -> {
                    BlePeripheral.this.handleDataReceived(data12, DataReceivedType.SERIAL_RIGHT_PART);
                });
                BlePeripheral.this.enableNotifications(BlePeripheral.this.notifyCharacteristicSerialRightPartNumber).enqueue();
                BlePeripheral.this.readCharacteristic(BlePeripheral.this.notifyCharacteristicSerialLeftPartCode).with((device13, data13) -> {
                    BlePeripheral.this.handleDataReceived(data13, DataReceivedType.SERIAL_LEFT_PART);
                }).enqueue();
                BlePeripheral.this.setNotificationCallback(BlePeripheral.this.notifyCharacteristicSerialLeftPartCode).with((device14, data14) -> {
                    BlePeripheral.this.handleDataReceived(data14, DataReceivedType.SERIAL_LEFT_PART);
                });
                BlePeripheral.this.enableNotifications(BlePeripheral.this.notifyCharacteristicSerialLeftPartCode).enqueue();
            }

            protected boolean isRequiredServiceSupported(@NotNull BluetoothGatt gatt) {
                BluetoothGattService service = gatt.getService(ServiceUUID.MAIN.uuid);
                if (service != null) {
                    BlePeripheral.this.notifyCharacteristicSNC = service.getCharacteristic(MudraCharacteristicUUID.SNC.uuid);
                    BlePeripheral.this.notifyCharacteristicIMU = service.getCharacteristic(MudraCharacteristicUUID.IMU.uuid);
                    BlePeripheral.this.commandCharacteristic = service.getCharacteristic(MudraCharacteristicUUID.COMMAND.uuid);
                    BlePeripheral.this.notifyMessageCharacteristic = service.getCharacteristic(MudraCharacteristicUUID.MESSAGE.uuid);
                    BlePeripheral.this.sendBluetoothCommand(FirmwareCommand.BATTERY_INFORMATION.bytes, null);
                }
                BluetoothGattService batteryService = gatt.getService(ServiceUUID.BATTERY.uuid);
                if (batteryService != null) {
                    BlePeripheral.this.notifyCharacteristicBattery = batteryService.getCharacteristic(MudraCharacteristicUUID.BATTERY.uuid);
                    BlePeripheral.this.notifyCharacteristicChargingState = batteryService.getCharacteristic(MudraCharacteristicUUID.CHARGING_STATE.uuid);
                }
                BluetoothGattService deviceInformationService = gatt.getService(ServiceUUID.DEVICE_INFORMATION.uuid);
                if (deviceInformationService != null) {
                    BlePeripheral.this.notifyCharacteristicSerialLeftPartCode = deviceInformationService.getCharacteristic(MudraCharacteristicUUID.SERIAL_LEFT_PART.uuid);
                    BlePeripheral.this.notifyCharacteristicSerialRightPartNumber = deviceInformationService.getCharacteristic(MudraCharacteristicUUID.SERIAL_RIGHT_PART.uuid);
                    BlePeripheral.this.notifyCharacteristicFirmware = deviceInformationService.getCharacteristic(MudraCharacteristicUUID.FIRMWARE_VERSION.uuid);
                    return true;
                }
                return true;
            }

            protected void onServicesInvalidated() {
                Log.i(Mudra.LOG_ID, "BleService: Service was invalidated.");
            }
        };
    }

    private void handleDataReceived(Data data, DataReceivedType dataType) {
        if (this.bleCallbacks != null && data.getValue() != null) {
            switch (dataType) {
                case SNC:
                    this.bleCallbacks.handleSNC(data.getValue());
                    break;
                case IMU:
                    this.bleCallbacks.handleIMU(data.getValue());
                    break;
                case BATTERY_LEVEL:
                    this.bleCallbacks.onBatteryLevelChanged(data.getValue()[0]);
                    break;
                case MESSAGE:
                    getMessageReceived(data);
                    break;
                case COMMAND:
                    handleCommand(data);
                    break;
                case FIRMWARE_VERSION:
                    getFirmwareVersionReceived(data);
                    break;
                case CHARGING_STATE:
                    updateChargingState(data);
                    break;
                case SERIAL_LEFT_PART:
                    updateLeftCode(data);
                    break;
                case SERIAL_RIGHT_PART:
                    updateRightSerial(data);
                    break;
            }
        }
    }

    private void handleCommand(Data data) {
        byte[] bytes = data.getValue();
        if (bytes == null) {
        }
        FirmwareCallbacks callback = FirmwareCallbacks.fromData(bytes);
        if (callback != FirmwareCallbacks.BAND_CONNECTION_STATUS) {
            Log.d(Mudra.LOG_ID, "getConfigReceived : " + data.toString());
        }
        switch (callback) {
            case GESTURE_RELEASE:
                this.bleCallbacks.onButtonChanged(AirMouseCommand.Release);
                break;
            case FIRMWARE_STATUS:
                this.bleCallbacks.onFirmwareStatusUpdated(data.getValue());
                break;
            case NAVIGATION_DELTA:
                this.bleCallbacks.onNavigationReadyDelta(convertTwoBytesToNavigationDelta(bytes[2], bytes[1]), convertTwoBytesToNavigationDelta(bytes[4], bytes[3]));
                break;
            case PRESSURE:
                this.bleCallbacks.onPressureReady(bytes[1] / 100.0f);
                break;
            case GESTURE_TAP:
                this.bleCallbacks.onButtonChanged(AirMouseCommand.Press);
                this.bleCallbacks.onGestureReady(GestureType.Tap);
                break;
            case GESTURE_DOUBLE_TAP:
                this.bleCallbacks.onGestureReady(GestureType.DoubleIndexTap);
                break;
            case GESTURE_TWIST:
                this.bleCallbacks.onGestureReady(GestureType.Twist);
                break;
            case GESTURE_DOUBLE_TWIST:
                this.bleCallbacks.onGestureReady(GestureType.DoubleTwist);
                break;
            case ON_SAMPLE_TYPE_CHANGED:
                this.bleCallbacks.onSampleTypeChanged(SampleType.fromValue(data.getValue()[1]));
                break;
        }
    }

    public int convertTwoBytesToNavigationDelta(byte byte_1, byte byte_2) {
        short combined = (short) ((byte_1 << 8) | (byte_2 & 255));
        return combined;
    }

    private void updateLeftCode(Data data) {
        try {
            Log.i(Mudra.LOG_ID, "SerialNumber Left Part Received : " + data.toString());
            this.bleCallbacks.onSerialNumberLeftPartReceived(Long.parseLong(new String(data.getValue(), "UTF-8"), 16) * 100000);
        } catch (UnsupportedEncodingException e) {
            e.printStackTrace();
        }
    }

    private void updateRightSerial(Data data) {
        try {
            Log.i(Mudra.LOG_ID, "SerialNumber Right Part Received : " + data.toString());
            this.bleCallbacks.onSerialNumberRightPartReceived(Long.parseLong(new String(data.getValue(), "UTF-8"), 16));
        } catch (UnsupportedEncodingException e) {
            e.printStackTrace();
        }
    }

    private void updateChargingState(Data data) {
        this.bleCallbacks.onChargingStatusChanged(data.getByte(0).byteValue() == CHARGING_STATE_TRUE);
    }

    private void getFirmwareVersionReceived(Data data) {
        Log.i(Mudra.LOG_ID, "getFirmwareVersionReceived : " + data.toString());
        if (this.bleCallbacks != null) {
            try {
                this.bleCallbacks.onFirmwareVersionReady(new String(data.getValue(), "UTF-8"));
            } catch (UnsupportedEncodingException e) {
                e.printStackTrace();
            }
        }
    }

    private void getMessageReceived(Data data) {
        Log.d(Mudra.LOG_ID, "getMessageReceived : " + data.toString());
        switch (MessageValue.getMessageFromBytes(data.getValue())) {
            case ON_AIR_MOUSE_CALIBRATION_FINISHED:
                this.bleCallbacks.onAirMouseCalibrationFinished();
                return;
            case ON_SECONDARY_DEVICE_PAIRED:
                this.bleCallbacks.onSecondaryDevicePairedSuccess(SecondDevice.getSecondDevice(data.getValue()[1]));
                return;
            case ON_SECONDARY_DEVICE_UNPAIRED:
                this.bleCallbacks.onSecondaryDeviceUnpairedSuccess(SecondDevice.getSecondDevice(data.getValue()[1]));
                return;
            case ON_SECONDARY_DEVICE_CHANGED:
                this.bleCallbacks.onSecondaryDeviceChangedSuccess(SecondDevice.getSecondDevice(data.getValue()[1]));
                return;
            case ON_SECONDARY_DEVICE_ACTION_FAILED:
                switch (SecondDeviceAction.getSecondDeviceAction(data.getValue()[2])) {
                    case UNPAIR:
                        this.bleCallbacks.onSecondaryDeviceUnpairedFailed(SecondDevice.getSecondDevice(data.getValue()[1]));
                        break;
                    case PAIR:
                        this.bleCallbacks.onSecondaryDevicePairedFailed(SecondDevice.getSecondDevice(data.getValue()[1]));
                        break;
                    case CHANGE:
                        this.bleCallbacks.onSecondaryDeviceChangedFailed(SecondDevice.getSecondDevice(data.getValue()[1]));
                        break;
                }
                return;
            case ON_SECONDARY_DEVICE_LIST_INIT:
                this.bleCallbacks.onSecondaryDevicesListInitialized();
                break;
            case ON_BATTERY_INFORMATION:
                break;
            default:
                return;
        }
        if (data.getValue().length < BATTERY_INFORMATION_DATA_LENGTH) {
            return;
        }
        ByteBuffer buffer = ByteBuffer.wrap(data.getValue()).order(ByteOrder.LITTLE_ENDIAN);
        BatteryInformation batteryInformation = new BatteryInformation(Byte.toUnsignedInt(data.getValue()[1]), Byte.toUnsignedInt(data.getValue()[2]), buffer.getShort(3), buffer.getShort(5), buffer.getShort(7), buffer.getShort(9), buffer.getShort(11), buffer.getShort(13), Byte.toUnsignedInt(data.getValue()[15]), Byte.toUnsignedInt(data.getValue()[16]), Byte.toUnsignedInt(data.getValue()[17]), Byte.toUnsignedInt(data.getValue()[18]), Byte.toUnsignedInt(data.getValue()[19]), Byte.toUnsignedInt(data.getValue()[20]), Byte.toUnsignedInt(data.getValue()[21]));
        this.bleCallbacks.onBatteryInformationReceived(batteryInformation);
    }

    public void enableConfiguration(boolean enable, PowerConfiguration configuration) {
        FirmwareCommand firmwareCommand = FirmwareCommand.findFirmwareCommand(configuration, enable);
        sendBluetoothCommand(firmwareCommand.bytes, null);
        Log.d(Mudra.LOG_ID, "Update Configuration : " + firmwareCommand.name());
    }

    public void sendBluetoothCommand(byte[] command, OnDataReceivedCallback callback) {
        if (this.commandCharacteristic != null) {
            writeCharacteristic(command, callback);
        }
    }

    private void writeCharacteristic(byte[] command, OnDataReceivedCallback callback) {
        int writeType = callback == null ? 1 : 2;
        writeCharacteristic(this.commandCharacteristic, command, writeType).enqueue();
        if (callback != null) {
            readCharacteristic(this.commandCharacteristic).with((device, data) -> {
                readCharacteristicCallback(data, callback);
            }).enqueue();
        }
    }

    private void readCharacteristicCallback(Data data, OnDataReceivedCallback callback) {
        callback.run((data == null || data.getValue() == null) ? new byte[0] : data.getValue());
    }

    public BluetoothGattCharacteristic getCommandCharacteristic() {
        return this.commandCharacteristic;
    }

    public void disconnectDevice() {
        disconnect().done(new SuccessCallback() { // from class: mudraAndroidSDK.service.BlePeripheral.2
            public void onRequestCompleted(@NonNull BluetoothDevice device) {
                Log.d("BlePeripheral", "Device " + device.getAddress() + " disconnected successfully");
            }
        }).enqueue();
    }
}
