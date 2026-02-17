package mudraAndroidSDK.model;

import android.annotation.SuppressLint;
import android.bluetooth.BluetoothDevice;
import android.content.Context;
import android.content.SharedPreferences;
import android.content.res.AssetManager;
import android.util.Log;
import androidx.lifecycle.Observer;
import java.util.HashMap;
import mudraAndroidSDK.cloud.model.Calibration;
import mudraAndroidSDK.enums.AirMouseCommand;
import mudraAndroidSDK.enums.BandMode;
import mudraAndroidSDK.enums.ConnectionState;
import mudraAndroidSDK.enums.DeviceMode;
import mudraAndroidSDK.enums.Feature;
import mudraAndroidSDK.enums.FirmwareCommand;
import mudraAndroidSDK.enums.FirmwareTarget;
import mudraAndroidSDK.enums.GestureType;
import mudraAndroidSDK.enums.HandType;
import mudraAndroidSDK.enums.ModelType;
import mudraAndroidSDK.enums.PowerConfiguration;
import mudraAndroidSDK.enums.PressureCalibrationMode;
import mudraAndroidSDK.enums.RecordingDataType;
import mudraAndroidSDK.enums.SampleType;
import mudraAndroidSDK.enums.ScrollDirection;
import mudraAndroidSDK.enums.SecondDevice;
import mudraAndroidSDK.enums.WindowQuality;
import mudraAndroidSDK.interfaces.BleCallbacks;
import mudraAndroidSDK.interfaces.DeviceType;
import mudraAndroidSDK.interfaces.callback.OnAirMouseCalibrationFinished;
import mudraAndroidSDK.interfaces.callback.OnBatteryInformationReceived;
import mudraAndroidSDK.interfaces.callback.OnBatteryLevelChanged;
import mudraAndroidSDK.interfaces.callback.OnButtonChanged;
import mudraAndroidSDK.interfaces.callback.OnCalibrationChanged;
import mudraAndroidSDK.interfaces.callback.OnCalibrationFinished;
import mudraAndroidSDK.interfaces.callback.OnChargingStatusChanged;
import mudraAndroidSDK.interfaces.callback.OnDataReceivedCallback;
import mudraAndroidSDK.interfaces.callback.OnFirmwareStatusChanged;
import mudraAndroidSDK.interfaces.callback.OnFirmwareVersionRead;
import mudraAndroidSDK.interfaces.callback.OnGestureReady;
import mudraAndroidSDK.interfaces.callback.OnImuAccNormReady;
import mudraAndroidSDK.interfaces.callback.OnImuAccRawReady;
import mudraAndroidSDK.interfaces.callback.OnImuGyroReady;
import mudraAndroidSDK.interfaces.callback.OnImuQuaternionReady;
import mudraAndroidSDK.interfaces.callback.OnNavigationReady;
import mudraAndroidSDK.interfaces.callback.OnPressureReady;
import mudraAndroidSDK.interfaces.callback.OnSampleTypeChanged;
import mudraAndroidSDK.interfaces.callback.OnSecondaryDeviceCallBacks;
import mudraAndroidSDK.interfaces.callback.OnSerialNumberRead;
import mudraAndroidSDK.interfaces.callback.OnSncReady;
import mudraAndroidSDK.interfaces.callback.OnTensorFlowDataReady;
import mudraAndroidSDK.service.BlePeripheral;

/* loaded from: MudraAndroidSDK.aar:classes.jar:mudraAndroidSDK/model/MudraDevice.class */
public class MudraDevice {
    private long nativeComputationManagerWrapperPointer;
    private static final float MAX_WIDTH = 0.6f;
    private static final int CONNECT_RETRY_DELAY = 100;
    private static final int NUMBER_OF_CONNECT_RETRY = 3;
    private static final byte FIRMWARE_PRESS_BUTTON = 0;
    private static final byte FIRMWARE_RELEASE_BUTTON = 1;
    private BlePeripheral blePeripheral;
    private final BluetoothDevice bluetoothDevice;
    private ConnectionState connectionState;
    private SharedPreferences sharedPreferences;
    private BatteryInformation batteryInformation;
    private OnSncReady onSncCallback;
    private OnTensorFlowDataReady onTensorFlowCallback;
    private OnImuAccNormReady onImuAccNormCallback;
    private OnImuQuaternionReady onImuQuaternionCallback;
    private OnImuGyroReady onImuGyroCallback;
    private OnImuAccRawReady onImuAccRawCallback;
    private OnGestureReady onGestureCallback;
    private OnPressureReady onPressureReady;
    private OnBatteryLevelChanged onBatteryLevelChanged;
    private OnFirmwareVersionRead onFirmwareVersionRead;
    private OnSerialNumberRead onSerialNumberRead;
    private OnAirMouseCalibrationFinished onAirMouseCalibrationFinished;
    private OnButtonChanged onButtonChanged;
    private OnChargingStatusChanged onChargingStatusChanged;
    private OnSampleTypeChanged onSampleTypeChanged;
    private OnFirmwareStatusChanged onFirmwareStatusChanged;
    private OnNavigationReady onNavigationReady;
    private OnSecondaryDeviceCallBacks onSecondaryDeviceCallBacks;
    private OnBatteryInformationReceived onBatteryInformationReceived;
    private OnCalibrationChanged onCalibrationChanged;
    private OnCalibrationFinished onCalibrationFinished;
    private int batteryLevel = FIRMWARE_PRESS_BUTTON;
    private boolean isCharging = false;
    private ModelType modelType = null;
    private SampleType sampleType = SampleType._16Bit;
    private String firmwareVersion = "";
    private FirmwareStatus firmwareStatus = new FirmwareStatus();
    private Long serialNumberLeftPart = null;
    private Long serialNumberRightPart = null;
    private final HashMap<PowerConfiguration, Boolean> stateEnabled = getStateEnabled();
    private final HashMap<SecondDevice, Boolean> secondaryDevices = initSecondaryDevices();
    private DeviceType deviceType = getDeviceTypeByName();
    private String deviceName = getBluetoothDeviceName();

    public native void enableRecording();

    public native void disableRecording();

    private native boolean startRecording(String str, int[] iArr, int i);

    private native void stopCoreRecording();

    public native String getJsonRecording();

    public native void recordFSR(int i);

    public native void recordEvent(int i, String str);

    private native void recordPressure(int i);

    public native void setConfidenceConfiguration(float f, float f2);

    native void handleSnc(byte[] bArr);

    native void handleImu(byte[] bArr);

    native void setHand(int i);

    native void setModel(int i);

    public native String getModelVersion();

    native void calibrateGesture(int i);

    public native void clearCurrentGestureCalibration();

    public native void clearGestureCalibration(int i);

    public native void refineGestureCalibration();

    public native float getCalibrationProgress();

    public native void deleteLastGestureEmbedding();

    public native void setCalibration(String str);

    native void setPressureCalibrationMode(int i);

    native void setOnPressureReady(boolean z);

    native void setOnSncReady(boolean z);

    native void setOnTensorFlowDataReady(boolean z);

    native void setOnImuAccNormReady(boolean z);

    native void setOnButtonChangedReady(boolean z);

    native void setOnImuQuaternionReady(boolean z);

    native void setOnImuGyroReady(boolean z);

    native void setOnImuAccRawReady(boolean z);

    native void setOnGestureReady(boolean z);

    native void setOnCalibrationFinished(boolean z);

    native void setOnCalibrationChanged(boolean z);

    public native void setIsPressureCalibrationEnabled(boolean z);

    public native void setIsGestureCalibrationEnabled(boolean z);

    public native boolean isGestureCalibrationEnabled();

    public native boolean isPressureCalibrationEnabled();

    public native boolean isGestureCalibrationReady();

    native long newComputationManagerWrapper(AssetManager assetManager, Context context);

    native boolean isDataNeeded(int i);

    native boolean hasLicense(int i);

    native void setNavigationCallbackEnabled(boolean z);

    native void setEmbeddedAirTouchCallbackEnabled(boolean z);

    native void Clear();

    public MudraDevice(BluetoothDevice bluetoothDevice, Context context) {
        this.connectionState = ConnectionState.DISCONNECTED;
        this.connectionState = ConnectionState.DISCONNECTED;
        this.bluetoothDevice = bluetoothDevice;
        this.blePeripheral = new BlePeripheral(context, getBleCallbacks(), getDeviceTypeByName());
    }

    private HashMap<PowerConfiguration, Boolean> getStateEnabled() {
        HashMap<PowerConfiguration, Boolean> state = new HashMap<>();
        PowerConfiguration[] powerConfigurationArrValues = PowerConfiguration.values();
        int length = powerConfigurationArrValues.length;
        for (int i = FIRMWARE_PRESS_BUTTON; i < length; i += FIRMWARE_RELEASE_BUTTON) {
            PowerConfiguration powerConfiguration = powerConfigurationArrValues[i];
            state.put(powerConfiguration, false);
        }
        return state;
    }

    private HashMap<SecondDevice, Boolean> initSecondaryDevices() {
        HashMap<SecondDevice, Boolean> state = new HashMap<>();
        SecondDevice[] secondDeviceArrValues = SecondDevice.values();
        int length = secondDeviceArrValues.length;
        for (int i = FIRMWARE_PRESS_BUTTON; i < length; i += FIRMWARE_RELEASE_BUTTON) {
            SecondDevice secondDevice = secondDeviceArrValues[i];
            state.put(secondDevice, false);
        }
        return state;
    }

    public void connectDevice(Context context) {
        if (this.connectionState != ConnectionState.CONNECTED) {
            this.nativeComputationManagerWrapperPointer = newComputationManagerWrapper(context.getAssets(), context);
            startConnection(context);
        }
    }

    private DeviceType getDeviceTypeByName() {
        if (getBluetoothDeviceName().contains("Mudra Band")) {
            return DeviceType.MUDRA_BAND;
        }
        return null;
    }

    public String getDeviceNumberByName() {
        String[] splitName = getBluetoothDeviceName().split(" ");
        if (splitName.length > NUMBER_OF_CONNECT_RETRY) {
            return splitName[NUMBER_OF_CONNECT_RETRY];
        }
        if (splitName.length > 2) {
            return splitName[2];
        }
        return "0";
    }

    private void startConnection(Context context) {
        this.blePeripheral.connect(this.bluetoothDevice).useAutoConnect(true).retry(NUMBER_OF_CONNECT_RETRY, CONNECT_RETRY_DELAY).enqueue();
        if (Mudra.checkSelfPermission()) {
            this.bluetoothDevice.createBond();
        }
    }

    public void disconnect() {
        this.blePeripheral.disconnectDevice();
    }

    public void setHand(HandType handType) {
        setHand(handType.ordinal());
        sendFirmwareHandType(handType);
    }

    public void setOnCalibrationChange(OnCalibrationChanged callback) {
        this.onCalibrationChanged = callback;
        setOnCalibrationChanged(callback != null);
        updateStateEnabled();
    }

    public void setOnCalibrationFinished(Context context, OnCalibrationFinished callback) {
        if (callback == null) {
            this.onCalibrationFinished = null;
            setOnCalibrationFinished(false);
        } else {
            if (context == null) {
                return;
            }
            this.sharedPreferences = UserData.getSharedPreferences(context);
            this.onCalibrationFinished = callback;
            setOnCalibrationFinished(true);
            updateStateEnabled();
        }
    }

    private void onCalibrationFinished(String calibrationJson) {
        Mudra.getInstance().getUserData().updateCalibration(this.sharedPreferences, new Calibration(calibrationJson), (Observer<Boolean>) null);
        new Thread(() -> {
            setCalibration(calibrationJson);
        });
        this.onCalibrationFinished.run(calibrationJson);
        this.sharedPreferences = null;
    }

    private void onCalibrationChanged(int gesture, int quality) {
        if (this.onCalibrationChanged == null) {
            return;
        }
        this.onCalibrationChanged.run(GestureType.values()[gesture], WindowQuality.values()[quality]);
    }

    private boolean canChangeModel() {
        return this.onGestureCallback == null && this.onPressureReady == null;
    }

    public boolean setModelType(ModelType modelType) {
        if (!canChangeModel()) {
            Log.d(Mudra.LOG_ID, "Can't change model until turning off gesture & pressure");
            return false;
        }
        if (!hasLicense(Feature.BasicModel.ordinal()) && (modelType == ModelType.Basic || modelType == ModelType.BasicWithoutQuaternion)) {
            Log.d(Mudra.LOG_ID, "This model is not supported.");
            return false;
        }
        if (this.modelType != modelType) {
            this.modelType = modelType;
            setModel(modelType.ordinal());
            updateStateEnabled();
            return true;
        }
        return true;
    }

    public ModelType getModelType() {
        return this.modelType;
    }

    public boolean isConnected() {
        return this.connectionState == ConnectionState.CONNECTED;
    }

    public int getBatteryLevel() {
        return this.batteryLevel;
    }

    public BatteryInformation getBatteryInformation() {
        return this.batteryInformation;
    }

    public boolean isCharging() {
        return this.isCharging;
    }

    public String getBleAddress() {
        return this.bluetoothDevice.getAddress();
    }

    public String getShortAddress() {
        return this.bluetoothDevice.getAddress().substring(this.bluetoothDevice.getAddress().length() - 5);
    }

    public String getBluetoothDeviceName() {
        return Mudra.checkSelfPermission() ? this.bluetoothDevice.getName() : "";
    }

    public String getFirmwareVersion() {
        return this.firmwareVersion;
    }

    public long getSerialNumber() {
        if (this.serialNumberLeftPart == null || this.serialNumberRightPart == null) {
            return 0L;
        }
        return this.serialNumberLeftPart.longValue() + this.serialNumberRightPart.longValue();
    }

    public String getIdentifier() {
        boolean check = Mudra.checkSelfPermission() && this.bluetoothDevice != null && this.bluetoothDevice.getUuids() != null && this.bluetoothDevice.getUuids().length > 0;
        return check ? String.valueOf(this.bluetoothDevice.getUuids()[FIRMWARE_PRESS_BUTTON]) : "";
    }

    public ConnectionState getConnectionState() {
        return this.connectionState;
    }

    public void disableAllCallbacks() {
        setOnGestureReady((OnGestureReady) null);
        setOnPressureReady((OnPressureReady) null);
        setOnSncReady((OnSncReady) null);
        setOnTensorFlowDataReady((OnTensorFlowDataReady) null);
        setOnImuAccNormReady((OnImuAccNormReady) null);
        setOnImuQuaternionReady((OnImuQuaternionReady) null);
        setOnImuGyroReady((OnImuGyroReady) null);
        setOnImuAccRawReady((OnImuAccRawReady) null);
        setOnBatteryLevelChanged(null);
        setOnBatteryInformationReceived(null);
        setOnFirmwareVersionRead(null);
        setOnSerialNumberRead(null);
        setOnSecondaryDeviceCallBacks(null);
        setOnChargingStatusChange(null);
        setOnSampleTypeChanged(null);
        setOnFirmwareStatusChanged(null);
        setOnButtonChanged(null);
        setOnNavigationReady(null);
        setOnCalibrationChange(null);
        setOnCalibrationFinished(null, null);
    }

    private BleCallbacks getBleCallbacks() {
        return new BleCallbacks() { // from class: mudraAndroidSDK.model.MudraDevice.1
            @Override // mudraAndroidSDK.interfaces.BleCallbacks
            public void handleIMU(byte[] data) {
                MudraDevice.this.handleImu(data);
            }

            @Override // mudraAndroidSDK.interfaces.BleCallbacks
            public void handleSNC(byte[] data) {
                MudraDevice.this.handleSnc(data);
            }

            @Override // mudraAndroidSDK.interfaces.BleCallbacks
            public void onPressureReady(float pressure) {
                MudraDevice.this.onPressureReady(pressure);
            }

            @Override // mudraAndroidSDK.interfaces.BleCallbacks
            public void onGestureReady(GestureType gesture) {
                MudraDevice.this.onGestureReady(gesture.ordinal());
            }

            @Override // mudraAndroidSDK.interfaces.BleCallbacks
            @SuppressLint({"SuspiciousIndentation"})
            public void onFirmwareStatusUpdated(byte[] data) {
                Log.d(Mudra.LOG_ID, "onFirmwareStatusUpdated");
                if (MudraDevice.this.firmwareStatus != null) {
                    MudraDevice.this.firmwareStatus.update(data);
                }
                if (MudraDevice.this.onFirmwareStatusChanged != null) {
                    MudraDevice.this.onFirmwareStatusChanged.run(true);
                }
            }

            @Override // mudraAndroidSDK.interfaces.BleCallbacks
            public void onNavigationReadyDelta(int delta_x, int delta_y) {
                if (MudraDevice.this.onNavigationReady != null) {
                    MudraDevice.this.onNavigationReady.run(delta_x, delta_y);
                }
            }

            @Override // mudraAndroidSDK.interfaces.BleCallbacks
            public void onBatteryLevelChanged(int level) {
                if (MudraDevice.this.onBatteryLevelChanged != null) {
                    MudraDevice.this.onBatteryLevelChanged.run(level);
                }
                MudraDevice.this.batteryLevel = level;
            }

            @Override // mudraAndroidSDK.interfaces.BleCallbacks
            public void onBatteryInformationReceived(BatteryInformation batteryInformation) {
                if (MudraDevice.this.onBatteryInformationReceived != null) {
                    MudraDevice.this.onBatteryInformationReceived.run(batteryInformation);
                }
                MudraDevice.this.batteryInformation = batteryInformation;
            }

            @Override // mudraAndroidSDK.interfaces.BleCallbacks
            public void onFirmwareVersionReady(String version) {
                MudraDevice.this.firmwareVersion = version;
                if (MudraDevice.this.onFirmwareVersionRead != null) {
                    MudraDevice.this.onFirmwareVersionRead.run(version);
                }
            }

            @Override // mudraAndroidSDK.interfaces.BleCallbacks
            public void onAirMouseCalibrationFinished() {
                if (MudraDevice.this.onAirMouseCalibrationFinished != null) {
                    MudraDevice.this.onAirMouseCalibrationFinished.run();
                }
            }

            @Override // mudraAndroidSDK.interfaces.BleCallbacks
            public void onChargingStatusChanged(boolean isCharging) {
                MudraDevice.this.isCharging = isCharging;
                if (MudraDevice.this.onChargingStatusChanged != null) {
                    MudraDevice.this.onChargingStatusChanged.run(isCharging);
                }
            }

            @Override // mudraAndroidSDK.interfaces.BleCallbacks
            public void onSampleTypeChanged(SampleType sampleType) {
                MudraDevice.this.sampleType = sampleType;
                if (MudraDevice.this.onSampleTypeChanged != null) {
                    MudraDevice.this.onSampleTypeChanged.run(sampleType);
                }
            }

            @Override // mudraAndroidSDK.interfaces.BleCallbacks
            public void onConnectionStateChanged(ConnectionState connectionState) {
                Log.d(Mudra.LOG_ID, "OnMudraConnectionStateChanged - " + MudraDevice.this.getBluetoothDeviceName() + " : " + connectionState.name());
                MudraDevice.this.connectionState = connectionState;
                switch (AnonymousClass3.$SwitchMap$mudraAndroidSDK$enums$ConnectionState[connectionState.ordinal()]) {
                    case MudraDevice.FIRMWARE_RELEASE_BUTTON /* 1 */:
                        Mudra.getInstance().onDeviceConnecting(MudraDevice.this);
                        break;
                    case 2:
                        Mudra.getInstance().onDeviceConnectedByAndroidOS(MudraDevice.this);
                        break;
                    case MudraDevice.NUMBER_OF_CONNECT_RETRY /* 3 */:
                        Mudra.getInstance().onDeviceFailedToConnect(MudraDevice.this);
                        break;
                    case 4:
                        Mudra.getInstance().onDeviceConnected(MudraDevice.this);
                        MudraDevice.this.updateAllConfigurations();
                        break;
                    case 5:
                        Mudra.getInstance().onDeviceDisconnecting(MudraDevice.this);
                        break;
                    case 6:
                        Mudra.getInstance().onDeviceDisconnected(MudraDevice.this);
                        MudraDevice.this.modelType = null;
                        break;
                }
            }

            @Override // mudraAndroidSDK.interfaces.BleCallbacks
            public void onSecondaryDevicePairedSuccess(SecondDevice secondDevice) {
                MudraDevice.this.secondaryDevices.put(secondDevice, true);
                if (MudraDevice.this.onSecondaryDeviceCallBacks != null) {
                    MudraDevice.this.onSecondaryDeviceCallBacks.onPaired(secondDevice, true);
                }
            }

            @Override // mudraAndroidSDK.interfaces.BleCallbacks
            public void onSecondaryDevicePairedFailed(SecondDevice secondDevice) {
                if (MudraDevice.this.onSecondaryDeviceCallBacks != null) {
                    MudraDevice.this.onSecondaryDeviceCallBacks.onPaired(secondDevice, false);
                }
            }

            @Override // mudraAndroidSDK.interfaces.BleCallbacks
            public void onSecondaryDeviceUnpairedSuccess(SecondDevice secondDevice) {
                MudraDevice.this.secondaryDevices.put(secondDevice, false);
                if (MudraDevice.this.onSecondaryDeviceCallBacks != null) {
                    MudraDevice.this.onSecondaryDeviceCallBacks.onUnpaired(secondDevice, true);
                }
            }

            @Override // mudraAndroidSDK.interfaces.BleCallbacks
            public void onSecondaryDeviceUnpairedFailed(SecondDevice secondDevice) {
                if (MudraDevice.this.onSecondaryDeviceCallBacks != null) {
                    MudraDevice.this.onSecondaryDeviceCallBacks.onUnpaired(secondDevice, false);
                }
            }

            @Override // mudraAndroidSDK.interfaces.BleCallbacks
            public void onSecondaryDeviceChangedSuccess(SecondDevice secondDevice) {
                if (MudraDevice.this.onSecondaryDeviceCallBacks != null) {
                    MudraDevice.this.onSecondaryDeviceCallBacks.onChanged(secondDevice, true);
                }
            }

            @Override // mudraAndroidSDK.interfaces.BleCallbacks
            public void onSecondaryDeviceChangedFailed(SecondDevice secondDevice) {
                if (MudraDevice.this.onSecondaryDeviceCallBacks != null) {
                    MudraDevice.this.onSecondaryDeviceCallBacks.onChanged(secondDevice, false);
                }
            }

            @Override // mudraAndroidSDK.interfaces.BleCallbacks
            public void onSecondaryDevicesListInitialized() {
                if (MudraDevice.this.onSecondaryDeviceCallBacks != null) {
                    MudraDevice.this.onSecondaryDeviceCallBacks.onListInitialized();
                }
            }

            @Override // mudraAndroidSDK.interfaces.BleCallbacks
            public void onButtonChanged(AirMouseCommand airMouseCommand) {
                if (MudraDevice.this.onButtonChanged != null) {
                    MudraDevice.this.onButtonChanged.run(airMouseCommand);
                }
            }

            @Override // mudraAndroidSDK.interfaces.BleCallbacks
            public void onSerialNumberLeftPartReceived(long leftSerialNumber) {
                MudraDevice.this.serialNumberLeftPart = Long.valueOf(leftSerialNumber);
                if (MudraDevice.this.serialNumberRightPart != null && MudraDevice.this.onSerialNumberRead != null) {
                    MudraDevice.this.onSerialNumberRead.run(MudraDevice.this.getSerialNumber());
                }
            }

            @Override // mudraAndroidSDK.interfaces.BleCallbacks
            public void onSerialNumberRightPartReceived(long rightSerialNumber) {
                MudraDevice.this.serialNumberRightPart = Long.valueOf(rightSerialNumber);
                if (MudraDevice.this.serialNumberLeftPart != null && MudraDevice.this.onSerialNumberRead != null) {
                    MudraDevice.this.onSerialNumberRead.run(MudraDevice.this.getSerialNumber());
                }
            }
        };
    }

    /* renamed from: mudraAndroidSDK.model.MudraDevice$3, reason: invalid class name */
    /* loaded from: MudraAndroidSDK.aar:classes.jar:mudraAndroidSDK/model/MudraDevice$3.class */
    static /* synthetic */ class AnonymousClass3 {
        static final /* synthetic */ int[] $SwitchMap$mudraAndroidSDK$enums$ConnectionState = new int[ConnectionState.values().length];

        static {
            try {
                $SwitchMap$mudraAndroidSDK$enums$ConnectionState[ConnectionState.CONNECTING.ordinal()] = MudraDevice.FIRMWARE_RELEASE_BUTTON;
            } catch (NoSuchFieldError e) {
            }
            try {
                $SwitchMap$mudraAndroidSDK$enums$ConnectionState[ConnectionState.CONNECTED_BY_ANDROID_OS.ordinal()] = 2;
            } catch (NoSuchFieldError e2) {
            }
            try {
                $SwitchMap$mudraAndroidSDK$enums$ConnectionState[ConnectionState.FAILED_TO_CONNECT.ordinal()] = MudraDevice.NUMBER_OF_CONNECT_RETRY;
            } catch (NoSuchFieldError e3) {
            }
            try {
                $SwitchMap$mudraAndroidSDK$enums$ConnectionState[ConnectionState.CONNECTED.ordinal()] = 4;
            } catch (NoSuchFieldError e4) {
            }
            try {
                $SwitchMap$mudraAndroidSDK$enums$ConnectionState[ConnectionState.DISCONNECTING.ordinal()] = 5;
            } catch (NoSuchFieldError e5) {
            }
            try {
                $SwitchMap$mudraAndroidSDK$enums$ConnectionState[ConnectionState.DISCONNECTED.ordinal()] = 6;
            } catch (NoSuchFieldError e6) {
            }
        }
    }

    public void setOnSncReady(OnSncReady callback) {
        this.onSncCallback = callback;
        setOnSncReady(callback != null);
        updateStateEnabled();
    }

    public OnSncReady getOnSncCallback() {
        return this.onSncCallback;
    }

    public OnTensorFlowDataReady getOnTensorFlowDataReady() {
        return this.onTensorFlowCallback;
    }

    public void setOnTensorFlowDataReady(OnTensorFlowDataReady callback) {
        this.onTensorFlowCallback = callback;
        setOnTensorFlowDataReady(callback != null);
        updateStateEnabled();
    }

    public void setOnImuAccNormReady(OnImuAccNormReady callback) {
        this.onImuAccNormCallback = callback;
        setOnImuAccNormReady(callback != null);
        updateStateEnabled();
    }

    public void setOnImuGyroReady(OnImuGyroReady callback) {
        this.onImuGyroCallback = callback;
        setOnImuGyroReady(callback != null);
        updateStateEnabled();
    }

    public void setOnImuAccRawReady(OnImuAccRawReady callback) {
        this.onImuAccRawCallback = callback;
        setOnImuAccRawReady(callback != null);
        updateStateEnabled();
    }

    public void setOnImuQuaternionReady(OnImuQuaternionReady callback) {
        this.onImuQuaternionCallback = callback;
        setOnImuQuaternionReady(callback != null);
        updateStateEnabled();
    }

    public OnImuQuaternionReady getOnImuQuaternionCallback() {
        return this.onImuQuaternionCallback;
    }

    public void setOnGestureReady(OnGestureReady callback) {
        this.onGestureCallback = callback;
        setOnGestureReady(callback != null);
        updateStateEnabled();
    }

    public OnGestureReady getOnGestureCallback() {
        return this.onGestureCallback;
    }

    public void setOnButtonChanged(OnButtonChanged callback) {
        this.onButtonChanged = callback;
        setOnButtonChangedReady(callback != null);
        updateStateEnabled();
    }

    public void setOnNavigationReady(OnNavigationReady onNavigationReady) {
        if (onNavigationReady != null && !this.firmwareStatus.isSendsNavigationToHIDEnabled() && !this.firmwareStatus.isSendsNavigationToAppEnabled()) {
            setFirmwareTarget(FirmwareTarget.NAVIGATION_TO_APP, true);
        }
        this.onNavigationReady = onNavigationReady;
        setNavigationCallbackEnabled(onNavigationReady != null);
        updateStateEnabled();
    }

    public void setOnFirmwareStatusChanged(OnFirmwareStatusChanged onFirmwareStatusChanged) {
        this.onFirmwareStatusChanged = onFirmwareStatusChanged;
    }

    public void setOnChargingStatusChange(OnChargingStatusChanged onChargingStatusChanged) {
        this.onChargingStatusChanged = onChargingStatusChanged;
    }

    public void setOnSampleTypeChanged(OnSampleTypeChanged onSampleTypeChanged) {
        this.onSampleTypeChanged = onSampleTypeChanged;
    }

    public OnPressureReady getOnPressureReady() {
        return this.onPressureReady;
    }

    public void setOnPressureReady(OnPressureReady callback) {
        this.onPressureReady = callback;
        setOnPressureReady(callback != null);
        updateStateEnabled();
    }

    public void setOnBatteryLevelChanged(OnBatteryLevelChanged onBatteryLevelChanged) {
        this.onBatteryLevelChanged = onBatteryLevelChanged;
    }

    public void setOnBatteryInformationReceived(OnBatteryInformationReceived onBatteryInformationReceived) {
        this.onBatteryInformationReceived = onBatteryInformationReceived;
    }

    public void setOnFirmwareVersionRead(OnFirmwareVersionRead onFirmwareVersionRead) {
        this.onFirmwareVersionRead = onFirmwareVersionRead;
    }

    public void setOnSerialNumberRead(OnSerialNumberRead onSerialNumberRead) {
        this.onSerialNumberRead = onSerialNumberRead;
    }

    public void setOnSecondaryDeviceCallBacks(OnSecondaryDeviceCallBacks onSecondaryDeviceCallBacks) {
        this.onSecondaryDeviceCallBacks = onSecondaryDeviceCallBacks;
    }

    public void onSncDataReady(long timestamp, float[] data, int frequency, float frequencyStd, float[] rms) {
        if (this.onSncCallback != null) {
            this.onSncCallback.run(timestamp, data, frequency, frequencyStd, rms);
        }
    }

    public void onImuAccNormDataReady(long timestamp, float[] data, int frequency, float frequencyStd) {
        if (this.onImuAccNormCallback != null) {
            this.onImuAccNormCallback.run(timestamp, data, frequency, frequencyStd);
        }
    }

    public void onImuQuaternionDataReady(long timestamp, float[] data, int frequency, float frequencyStd) {
        if (this.onImuQuaternionCallback != null) {
            this.onImuQuaternionCallback.run(timestamp, data, frequency, frequencyStd);
        }
    }

    public void onImuGyroDataReady(long timestamp, float[] data, int frequency, float frequencyStd) {
        if (this.onImuGyroCallback != null) {
            this.onImuGyroCallback.run(timestamp, data, frequency, frequencyStd);
        }
    }

    public void onImuAccRawReady(long timestamp, float[] data, int frequency, float frequencyStd) {
        if (this.onImuAccRawCallback != null) {
            this.onImuAccRawCallback.run(timestamp, data, frequency, frequencyStd);
        }
    }

    public void onTensorFlowDataReady(float[] data) {
        if (this.onTensorFlowCallback != null) {
            this.onTensorFlowCallback.run(data);
        }
    }

    public void onGestureReady(int gesture) {
        if (this.onGestureCallback != null && gesture >= 0 && gesture <= GestureType.values().length) {
            this.onGestureCallback.run(GestureType.values()[gesture]);
        }
    }

    public void onPressureReady(float pressure) {
        if (this.onPressureReady != null) {
            this.onPressureReady.run(pressure);
        }
        recordPressure((int) pressure);
    }

    public void onButtonChangedReady(byte buttons) {
        if (this.onButtonChanged != null) {
            this.onButtonChanged.run(buttons == 0 ? AirMouseCommand.Press : AirMouseCommand.Release);
        }
    }

    public boolean isOnSncCallbackSet() {
        return this.onSncCallback != null;
    }

    public boolean isOnTensorFlowCallbackSet() {
        return this.onTensorFlowCallback != null;
    }

    public boolean isOnImuAccNormCallbackSet() {
        return this.onImuAccNormCallback != null;
    }

    public boolean isOnImuQuaternionCallbackSet() {
        return this.onImuQuaternionCallback != null;
    }

    public boolean isOnImuGyroCallbackSet() {
        return this.onImuGyroCallback != null;
    }

    public boolean isOnImuAccRawCallbackSet() {
        return this.onImuAccRawCallback != null;
    }

    public boolean isOnGestureCallbackSet() {
        return this.onGestureCallback != null;
    }

    public boolean isOnPressureReadySet() {
        return this.onPressureReady != null;
    }

    public boolean isOnBatteryLevelChangedSet() {
        return this.onBatteryLevelChanged != null;
    }

    public boolean isOnBatteryInformationReceivedSet() {
        return this.onBatteryInformationReceived != null;
    }

    public boolean isOnFirmwareVersionReadSet() {
        return this.onFirmwareVersionRead != null;
    }

    public boolean isOnSerialNumberReadSet() {
        return this.onSerialNumberRead != null;
    }

    public boolean isOnAirMouseCalibrationFinishedSet() {
        return this.onAirMouseCalibrationFinished != null;
    }

    public boolean isOnSecondaryDeviceCallBacksSet() {
        return this.onSecondaryDeviceCallBacks != null;
    }

    public boolean isOnButtonChangedSet() {
        return this.onButtonChanged != null;
    }

    public boolean isOnChargingChangeSet() {
        return this.onChargingStatusChanged != null;
    }

    private void sendFirmwareHandType(HandType handType) {
        byte commend = (byte) (handType == HandType.LEFT ? FIRMWARE_PRESS_BUTTON : FIRMWARE_RELEASE_BUTTON);
        sendGeneralCommand(new byte[]{FirmwareCommand.HAND_TYPE.bytes[FIRMWARE_PRESS_BUTTON], commend}, null);
    }

    public void sendFirmwareAirTouchScale(byte scale) {
        sendGeneralCommand(new byte[]{FirmwareCommand.OBJECT_SCALE.bytes[FIRMWARE_PRESS_BUTTON], scale}, null);
    }

    public void cancelSecondDevice_Advertising() {
        sendGeneralCommand(FirmwareCommand.STOP_ADVERTISING.bytes, null);
    }

    public void requestForSecondaryDevicesList() {
        sendGeneralCommand(FirmwareCommand.GET_SECONDARY_DEVICES_LIST.bytes, null);
    }

    public HashMap<SecondDevice, Boolean> getSecondaryDevicesList() {
        return this.secondaryDevices;
    }

    public void changeSecondDevice(SecondDevice secondDevice) {
        byte[] bytes = FirmwareCommand.CHANGE_SECONDARY_DEVICE.bytes;
        bytes[FIRMWARE_RELEASE_BUTTON] = (byte) SecondDevice.getSecondDevice(secondDevice);
        sendGeneralCommand(bytes, null);
    }

    public void pairSecondDevice(SecondDevice secondDevice) {
        byte[] bytes = FirmwareCommand.PAIR_SECONDARY_DEVICE.bytes;
        bytes[FIRMWARE_RELEASE_BUTTON] = (byte) SecondDevice.getSecondDevice(secondDevice);
        sendGeneralCommand(bytes, null);
    }

    public void unPairSecondDevice(SecondDevice secondDevice) {
        byte[] bytes = FirmwareCommand.UNPAIR_SECONDARY_DEVICE.bytes;
        bytes[FIRMWARE_RELEASE_BUTTON] = (byte) SecondDevice.getSecondDevice(secondDevice);
        sendGeneralCommand(bytes, null);
    }

    public void sendAirMouseButton(AirMouseCommand airMouseCommand) {
        sendGeneralCommand(new byte[]{FirmwareCommand.BUTTON_COMMAND.bytes[FIRMWARE_PRESS_BUTTON], (byte) airMouseCommand.ordinal()}, null);
    }

    public FirmwareStatus getFirmwareStatus() {
        return this.firmwareStatus;
    }

    public void setOnAirMouseCalibrationFinished(OnAirMouseCalibrationFinished onAirMouseCalibrationFinished) {
        this.onAirMouseCalibrationFinished = onAirMouseCalibrationFinished;
    }

    public void setAirTouchActive(boolean active) {
        if (this.modelType != ModelType.Embedded) {
            setNavigationCallbackEnabled(active);
            if (active) {
                setOnButtonChanged(new OnButtonChanged() { // from class: mudraAndroidSDK.model.MudraDevice.2
                    @Override // mudraAndroidSDK.interfaces.callback.OnButtonChanged
                    public void run(AirMouseCommand airMouseCommand) {
                        MudraDevice mudraDevice = MudraDevice.this;
                        byte[] bArr = new byte[2];
                        bArr[MudraDevice.FIRMWARE_PRESS_BUTTON] = FirmwareCommand.BUTTON_COMMAND.bytes[MudraDevice.FIRMWARE_PRESS_BUTTON];
                        bArr[MudraDevice.FIRMWARE_RELEASE_BUTTON] = airMouseCommand == AirMouseCommand.Press ? (byte) 0 : (byte) 1;
                        mudraDevice.sendGeneralCommand(bArr, null);
                        MudraDevice.this.onButtonChangedReady(airMouseCommand == AirMouseCommand.Press ? (byte) 0 : (byte) 1);
                    }
                });
            } else {
                setOnButtonChangedReady(false);
                sendGeneralCommand(new byte[]{FirmwareCommand.BUTTON_COMMAND.bytes[FIRMWARE_PRESS_BUTTON], FIRMWARE_RELEASE_BUTTON}, null);
            }
        } else {
            setEmbeddedAirTouchCallbackEnabled(active);
        }
        updateStateEnabled();
    }

    public void setDeviceMode(DeviceMode deviceMode) {
        byte[] bytes = FirmwareCommand.SET_DEVICE_MODE.bytes;
        bytes[FIRMWARE_RELEASE_BUTTON] = deviceMode.modeByte();
        this.blePeripheral.sendBluetoothCommand(bytes, null);
    }

    public void setBandMode(BandMode bandMode) {
        byte[] bytes = FirmwareCommand.SET_BAND_MODE.bytes;
        bytes[FIRMWARE_RELEASE_BUTTON] = bandMode.modeByte();
        this.blePeripheral.sendBluetoothCommand(bytes, null);
    }

    public void switchToScrollDirection(ScrollDirection scrollDirection) {
        byte[] bytes = FirmwareCommand.SCROLL_DIRECTION.bytes;
        bytes[FIRMWARE_RELEASE_BUTTON] = scrollDirection.modeByte();
        this.blePeripheral.sendBluetoothCommand(bytes, null);
    }

    public void setFirmwareTarget(FirmwareTarget firmwareTarget, boolean active) {
        byte[] bytes = FirmwareCommand.SEND_FIRMWARE_OUTPUT_TO.bytes;
        bytes[FIRMWARE_RELEASE_BUTTON] = (byte) firmwareTarget.ordinal();
        bytes[2] = (byte) (active ? FIRMWARE_RELEASE_BUTTON : FIRMWARE_PRESS_BUTTON);
        this.blePeripheral.sendBluetoothCommand(bytes, null);
    }

    public void requestForFirmwareStatus() {
        this.blePeripheral.sendBluetoothCommand(FirmwareCommand.GET_GENERAL_STATUS.bytes, null);
        this.blePeripheral.sendBluetoothCommand(FirmwareCommand.GET_AIR_MOUSE_STATUS.bytes, null);
    }

    public void resetAirMouse(int[] dimensions) {
        sendGeneralCommand(FirmwareCommand.RESET_AIR_MOUSE.commandFromArray(dimensions), null);
    }

    public void readBatteryInformation() {
        sendGeneralCommand(FirmwareCommand.BATTERY_INFORMATION.bytes, null);
    }

    public void calibrateGesture(GestureType gestureType) {
        new Thread(() -> {
            calibrateGesture(gestureType.ordinal());
        }).start();
    }

    public void setPressureCalibration(PressureCalibrationMode mode) {
        setPressureCalibrationMode(mode.ordinal());
    }

    private void updateAllConfigurations() {
        updateConfiguration(PowerConfiguration.SNC);
        updateConfiguration(PowerConfiguration.ImuNorm);
        updateConfiguration(PowerConfiguration.ImuQuaternion);
        updateConfiguration(PowerConfiguration.ImuGyro);
        updateConfiguration(PowerConfiguration.ImuAccRaw);
        updateConfiguration(PowerConfiguration.EmbeddedGesture);
        updateConfiguration(PowerConfiguration.EmbeddedPressure);
        updateConfiguration(PowerConfiguration.Navigation);
        updateConfiguration(PowerConfiguration.EmbeddedAirTouch);
    }

    private void updateConfiguration(PowerConfiguration dataType) {
        this.blePeripheral.enableConfiguration(unboxingDataType(dataType), dataType);
    }

    private void updateDataEnabled(PowerConfiguration dataType) {
        boolean isNeeded = checkIfIsNeeded(dataType);
        if (isNeeded != unboxingDataType(dataType)) {
            this.stateEnabled.put(dataType, Boolean.valueOf(isNeeded));
            updateConfiguration(dataType);
        }
    }

    private boolean checkIfIsNeeded(PowerConfiguration dataType) {
        if (this.nativeComputationManagerWrapperPointer == 0 || this.blePeripheral == null || this.blePeripheral.getCommandCharacteristic() == null) {
            return false;
        }
        return isDataNeeded(dataType.ordinal());
    }

    private void updateStateEnabled() {
        updateDataEnabled(PowerConfiguration.SNC);
        updateDataEnabled(PowerConfiguration.ImuNorm);
        updateDataEnabled(PowerConfiguration.ImuQuaternion);
        updateDataEnabled(PowerConfiguration.ImuGyro);
        updateDataEnabled(PowerConfiguration.ImuAccRaw);
        updateDataEnabled(PowerConfiguration.EmbeddedGesture);
        updateDataEnabled(PowerConfiguration.EmbeddedPressure);
        updateDataEnabled(PowerConfiguration.Navigation);
        updateDataEnabled(PowerConfiguration.EmbeddedAirTouch);
    }

    private boolean unboxingDataType(PowerConfiguration dataType) {
        Boolean res = this.stateEnabled.get(dataType);
        return res != null && res.booleanValue();
    }

    public void sendGeneralCommand(byte[] hexCommand, OnDataReceivedCallback callback) {
        this.blePeripheral.sendBluetoothCommand(hexCommand, callback);
    }

    public DeviceType getDeviceType() {
        return this.deviceType;
    }

    public void calibrateGesture() {
        clearCurrentGestureCalibration();
    }

    public void setPointerSpeed(int speed) {
        byte[] bytes = FirmwareCommand.AIR_MOUSE_SPEED.bytes;
        bytes[2] = (byte) speed;
        bytes[4] = (byte) speed;
        this.blePeripheral.sendBluetoothCommand(bytes, null);
    }

    public void applicationEnableRecording() {
        enableRecording();
        updateStateEnabled();
    }

    public void applicationDisableRecording() {
        disableRecording();
        updateStateEnabled();
    }

    public boolean startRecording(String Information, RecordingDataType[] recordingTypes, int recordingMaxTime) {
        int[] recordingTypesInt = new int[recordingTypes.length];
        for (int i = FIRMWARE_PRESS_BUTTON; i < recordingTypes.length; i += FIRMWARE_RELEASE_BUTTON) {
            recordingTypesInt[i] = recordingTypes[i].getValue();
        }
        boolean result = startRecording(Information, recordingTypesInt, recordingMaxTime);
        updateStateEnabled();
        return result;
    }

    public void stopRecording() {
        stopCoreRecording();
        updateStateEnabled();
    }

    public void setSampleType(SampleType sampleType) {
        byte[] bytes = FirmwareCommand.SET_SAMPLE_TYPE.bytes;
        bytes[FIRMWARE_RELEASE_BUTTON] = sampleType.opCode();
        sendGeneralCommand(bytes, null);
    }

    public SampleType getSampleType() {
        return this.sampleType;
    }
}
