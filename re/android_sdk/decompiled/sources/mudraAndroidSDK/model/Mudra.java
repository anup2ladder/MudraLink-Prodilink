package mudraAndroidSDK.model;

import android.app.Activity;
import android.bluetooth.BluetoothDevice;
import android.content.Context;
import android.os.Build;
import android.util.Log;
import androidx.activity.result.ActivityResultCallback;
import androidx.activity.result.contract.ActivityResultContracts;
import androidx.annotation.NonNull;
import androidx.annotation.RequiresPermission;
import androidx.core.app.ActivityCompat;
import androidx.fragment.app.Fragment;
import java.io.DataOutputStream;
import java.io.IOException;
import java.io.InputStream;
import java.net.HttpURLConnection;
import java.net.URL;
import java.util.ArrayList;
import java.util.HashMap;
import java.util.Iterator;
import java.util.List;
import java.util.Map;
import mudraAndroidSDK.enums.Feature;
import mudraAndroidSDK.enums.LoggingSeverity;
import mudraAndroidSDK.enums.ModelType;
import mudraAndroidSDK.enums.ServerType;
import mudraAndroidSDK.interfaces.MudraDelegate;
import mudraAndroidSDK.interfaces.callback.OnGetEmailLicensesCallback;
import mudraAndroidSDK.service.BleService;
import no.nordicsemi.android.support.v18.scanner.ScanCallback;
import no.nordicsemi.android.support.v18.scanner.ScanResult;
import org.json.JSONException;
import org.json.JSONObject;

/* loaded from: MudraAndroidSDK.aar:classes.jar:mudraAndroidSDK/model/Mudra.class */
public class Mudra {
    public static final String LOG_ID = "MudraSDK";
    private static final BleService bleService = new BleService();
    private static final HashMap<String, MudraDevice> mudraDevices = new HashMap<>();
    public ConfigurationSettings configuration = new ConfigurationSettings();
    private static Mudra instance;
    private MudraDelegate mudraDelegate;
    private ScanCallback scanCallback;
    private static boolean isPermissionsRequested;

    private native void initNative();

    private native byte[] getFirmwareCommandBytes(int i);

    private native void setLicense(int i, String str);

    private native void setLicenseForApp(String str);

    private native boolean hasLicense(int i);

    private native String getLicenseKey(int i);

    private native String getMudraBundleIdentifierForAndroid();

    private native String getLicensesRequestURL();

    private native void setLoggingSeverity(int i);

    private native int getLoggingSeverity();

    private Mudra() {
        System.loadLibrary("MudraAndroid");
        initNative();
    }

    public static Mudra getInstance() {
        if (instance == null) {
            instance = new Mudra();
        }
        return instance;
    }

    public void setMudraDelegate(MudraDelegate mudraDelegate) {
        this.mudraDelegate = mudraDelegate;
    }

    public void onDeviceDiscovered(MudraDevice mudraDevice) {
        if (this.mudraDelegate != null) {
            this.mudraDelegate.onDeviceDiscovered(mudraDevice);
        }
    }

    public void onDeviceConnecting(MudraDevice mudraDevice) {
        if (this.mudraDelegate != null) {
            this.mudraDelegate.onDeviceConnecting(mudraDevice);
        }
    }

    public void onDeviceConnectedByAndroidOS(MudraDevice mudraDevice) {
        if (this.mudraDelegate != null) {
            this.mudraDelegate.onDeviceConnectedByAndroidOS(mudraDevice);
        }
    }

    public void onDeviceFailedToConnect(MudraDevice mudraDevice) {
        if (this.mudraDelegate != null) {
            this.mudraDelegate.onDeviceFailedToConnect(mudraDevice);
        }
    }

    public void onDeviceConnected(MudraDevice mudraDevice) {
        if (getUserData().getUser() != null && getUserData().getUser().getCurrentHand() != null) {
            mudraDevice.setHand(getUserData().getUser().getCurrentHand());
        }
        if (this.mudraDelegate != null) {
            this.mudraDelegate.onDeviceConnected(mudraDevice);
        }
        mudraDevice.requestForFirmwareStatus();
        mudraDevice.setModelType(ModelType.Embedded);
    }

    public void onDeviceDisconnecting(MudraDevice mudraDevice) {
        if (this.mudraDelegate != null) {
            this.mudraDelegate.onDeviceDisconnecting(mudraDevice);
        }
    }

    public void onDeviceDisconnected(MudraDevice mudraDevice) {
        if (this.mudraDelegate != null) {
            this.mudraDelegate.onDeviceDisconnected(mudraDevice);
        }
    }

    public boolean isBluetoothOn(Context context) {
        return bleService.isEnabled(context);
    }

    public UserData getUserData() {
        return UserData.getInstance();
    }

    public ArrayList<MudraDevice> getBondedDevices(Context context) {
        ArrayList<MudraDevice> mudraDevices2 = new ArrayList<>();
        Iterator<BluetoothDevice> it = bleService.getBondedDevices(context).iterator();
        while (it.hasNext()) {
            BluetoothDevice bluetoothDevice = it.next();
            if (checkSelfPermission() && isMudraDevice(bluetoothDevice.getName())) {
                mudraDevices2.add(getMudraFromBluetooth(bluetoothDevice, context));
            }
        }
        return mudraDevices2;
    }

    public MudraDevice autoConnectPaired(Context context) {
        ArrayList<MudraDevice> mudraDevices2 = getBondedDevices(context);
        if (mudraDevices2.isEmpty()) {
            return null;
        }
        MudraDevice device = mudraDevices2.get(0);
        device.connectDevice(context);
        return device;
    }

    public static boolean checkSelfPermission() {
        if (!isPermissionsRequested) {
            Log.i(LOG_ID, "Don't forget to request permissions");
            return true;
        }
        return true;
    }

    public ArrayList<MudraDevice> getConnectedDevices(Context context) {
        ArrayList<MudraDevice> res = new ArrayList<>();
        Iterator<MudraDevice> it = getBondedDevices(context).iterator();
        while (it.hasNext()) {
            MudraDevice device = it.next();
            if (device.isConnected()) {
                res.add(device);
            }
        }
        return res;
    }

    private String[] getPermissions() {
        if (Build.VERSION.SDK_INT >= 31) {
            return new String[]{"android.permission.ACCESS_FINE_LOCATION", "android.permission.ACCESS_COARSE_LOCATION", "android.permission.BLUETOOTH_SCAN", "android.permission.BLUETOOTH_CONNECT"};
        }
        return new String[]{"android.permission.ACCESS_FINE_LOCATION", "android.permission.ACCESS_COARSE_LOCATION", "android.permission.BLUETOOTH", "android.permission.BLUETOOTH_ADMIN"};
    }

    public static int getQuaternionSize() {
        return 16;
    }

    public void requestAccessPermissions(Activity activity) {
        if (activity == null) {
            return;
        }
        ActivityCompat.requestPermissions(activity, getPermissions(), 1);
        isPermissionsRequested = true;
    }

    public void requestAccessPermissions(Fragment fragment, ActivityResultCallback<Map<String, Boolean>> callback) {
        if (fragment == null) {
            return;
        }
        fragment.registerForActivityResult(new ActivityResultContracts.RequestMultiplePermissions(), callback).launch(getPermissions());
    }

    @RequiresPermission(allOf = {"android.permission.BLUETOOTH_ADMIN", "android.permission.BLUETOOTH"})
    public void scan(final Context context) {
        bleService.scan(context, new ScanCallback() { // from class: mudraAndroidSDK.model.Mudra.1
            public void onScanResult(int callbackType, @NonNull ScanResult result) {
            }

            public void onBatchScanResults(@NonNull List<ScanResult> results) {
                if (results.size() > 0) {
                    Mudra.this.scanResult(results, context);
                }
            }

            public void onScanFailed(int errorCode) {
            }
        });
    }

    private void scanResult(List<ScanResult> results, Context context) {
        for (ScanResult result : results) {
            if (checkSelfPermission() && result.isConnectable() && (isMudraDevice(result.getDevice().getName()) || isDfuTarget(result.getDevice().getName()))) {
                onDeviceDiscovered(getMudraFromBluetooth(result.getDevice(), context));
            }
        }
    }

    private MudraDevice getMudraFromBluetooth(BluetoothDevice bluetoothDevice, Context context) {
        String address = bluetoothDevice.getAddress();
        MudraDevice mudraDevice = mudraDevices.containsKey(address) ? mudraDevices.get(address) : new MudraDevice(bluetoothDevice, context);
        mudraDevices.put(address, mudraDevice);
        return mudraDevice;
    }

    @RequiresPermission("android.permission.BLUETOOTH_ADMIN")
    public void stopScan() {
        bleService.stopScan();
    }

    public static boolean isMudraDevice(String deviceName) {
        return BleService.isMudraDevice(deviceName);
    }

    public static boolean isDfuTarget(String deviceName) {
        return BleService.isDfuTarget(deviceName);
    }

    public byte[] getFirmwareCommand(int command) {
        byte[] out = getFirmwareCommandBytes(command);
        return out == null ? new byte[0] : out;
    }

    public void setLicense(Context context) {
        setLicenseForApp(context.getPackageName());
    }

    private void setLicense(Feature feature, String license) {
        setLicense(feature.ordinal(), license);
    }

    public void getLicenseForEmailFromCloud(final String email, final OnGetEmailLicensesCallback onGetEmailLicensesCallback) {
        new Thread(new Runnable() { // from class: mudraAndroidSDK.model.Mudra.2
            @Override // java.lang.Runnable
            public void run() throws JSONException, IOException {
                String licensesString = Mudra.this.sendGetEmailLicensesRequest(email, onGetEmailLicensesCallback);
                if (licensesString.startsWith("Error")) {
                    onGetEmailLicensesCallback.run(false, licensesString);
                    return;
                }
                try {
                    JSONObject jsonObject = new JSONObject(licensesString);
                    Feature[] features = Feature.values();
                    for (Feature feature : features) {
                        if (jsonObject.has(Mudra.this.getLicenseKey(feature.ordinal())) && jsonObject.getBoolean(Mudra.this.getLicenseKey(feature.ordinal()))) {
                            Mudra.this.setLicense(feature, Mudra.this.getLicenseKey(feature.ordinal()));
                        }
                    }
                    onGetEmailLicensesCallback.run(true, "Success");
                } catch (JSONException e) {
                    onGetEmailLicensesCallback.run(false, e.toString());
                }
            }
        }).start();
    }

    private String sendGetEmailLicensesRequest(String email, OnGetEmailLicensesCallback onGetEmailLicensesCallback) throws JSONException, IOException {
        InputStream inputStream;
        try {
            URL apiUrl = new URL(getLicensesRequestURL());
            HttpURLConnection connection = (HttpURLConnection) apiUrl.openConnection();
            connection.setRequestMethod("POST");
            connection.setRequestProperty("Content-Type", "application/json");
            connection.setDoOutput(true);
            JSONObject jsonParams = new JSONObject();
            jsonParams.put("email", email);
            DataOutputStream outputStream = new DataOutputStream(connection.getOutputStream());
            try {
                outputStream.writeBytes(jsonParams.toString());
                outputStream.close();
                int responseCode = connection.getResponseCode();
                if (responseCode == 200) {
                    inputStream = connection.getInputStream();
                } else {
                    inputStream = connection.getErrorStream();
                }
                byte[] responseData = new byte[1024];
                StringBuilder responseBuilder = new StringBuilder();
                while (true) {
                    int bytesRead = inputStream.read(responseData);
                    if (bytesRead != -1) {
                        responseBuilder.append(new String(responseData, 0, bytesRead));
                    } else {
                        return responseBuilder.toString();
                    }
                }
            } finally {
            }
        } catch (IOException | JSONException e) {
            return "Error during email license request : " + e;
        }
    }

    public void setCoreLoggingSeverity(LoggingSeverity severity) {
        setLoggingSeverity(severity.ordinal());
    }

    public LoggingSeverity getCoreLoggingSeverity() {
        return LoggingSeverity.values()[getLoggingSeverity()];
    }

    public boolean hasLicense(Feature feature) {
        return hasLicense(feature.ordinal());
    }

    public void setServerType(ServerType serverType) {
        UserData.getInstance().setServerType(serverType);
    }

    public void setIsPermissionsRequested(boolean isPermissionsRequested2) {
        isPermissionsRequested = isPermissionsRequested2;
    }
}
