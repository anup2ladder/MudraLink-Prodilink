package mudraAndroidSDK.service;

import android.annotation.SuppressLint;
import android.bluetooth.BluetoothDevice;
import android.bluetooth.BluetoothManager;
import android.content.Context;
import android.util.Log;
import androidx.annotation.RequiresPermission;
import java.util.ArrayList;
import java.util.List;
import no.nordicsemi.android.support.v18.scanner.BluetoothLeScannerCompat;
import no.nordicsemi.android.support.v18.scanner.ScanCallback;
import no.nordicsemi.android.support.v18.scanner.ScanFilter;
import no.nordicsemi.android.support.v18.scanner.ScanSettings;

/* loaded from: MudraAndroidSDK.aar:classes.jar:mudraAndroidSDK/service/BleService.class */
public class BleService {
    private static final int SCAN_REPORT_DELAY = 1000;
    private static final String MUDRA_DEVICE_NAME = "mudra";
    private static final String DFU_TARGET_NAME = "dfutarg";
    private ScanCallback scanCallback;

    @RequiresPermission("android.permission.BLUETOOTH")
    @SuppressLint({"MissingPermission", "NewApi"})
    public ArrayList<BluetoothDevice> getBondedDevices(Context context) {
        BluetoothManager bluetoothManager = (BluetoothManager) context.getSystemService("bluetooth");
        boolean noDevices = bluetoothManager == null || bluetoothManager.getAdapter() == null || bluetoothManager.getAdapter().getBondedDevices() == null || bluetoothManager.getAdapter().getBondedDevices().isEmpty();
        return noDevices ? new ArrayList<>() : new ArrayList<>(bluetoothManager.getAdapter().getBondedDevices());
    }

    @RequiresPermission("android.permission.BLUETOOTH")
    public boolean isEnabled(Context context) {
        BluetoothManager bluetoothManager = (BluetoothManager) context.getSystemService("bluetooth");
        return (bluetoothManager == null || bluetoothManager.getAdapter() == null || !bluetoothManager.getAdapter().isEnabled()) ? false : true;
    }

    @RequiresPermission(allOf = {"android.permission.BLUETOOTH_ADMIN", "android.permission.BLUETOOTH"})
    public void scan(Context context, ScanCallback scanCallback) {
        if (!isEnabled(context)) {
            return;
        }
        if (this.scanCallback != null) {
            stopScan();
        }
        this.scanCallback = scanCallback;
        List<ScanFilter> filters = new ArrayList<>();
        filters.add(new ScanFilter.Builder().build());
        BluetoothLeScannerCompat.getScanner().startScan(filters, getScannerSetting(), scanCallback);
    }

    private ScanSettings getScannerSetting() {
        return new ScanSettings.Builder().setLegacy(false).setScanMode(2).setReportDelay(1000L).setUseHardwareBatchingIfSupported(false).build();
    }

    @RequiresPermission("android.permission.BLUETOOTH_ADMIN")
    public void stopScan() {
        if (this.scanCallback == null) {
            return;
        }
        try {
            BluetoothLeScannerCompat scanner = BluetoothLeScannerCompat.getScanner();
            scanner.stopScan(this.scanCallback);
            this.scanCallback = null;
        } catch (Exception e) {
            Log.d("stopScan", "You must start scanning before stopping");
        }
    }

    public static boolean isMudraDevice(String deviceName) {
        return deviceName != null && deviceName.toLowerCase().contains(MUDRA_DEVICE_NAME);
    }

    public static boolean isDfuTarget(String deviceName) {
        return deviceName != null && deviceName.toLowerCase().contains(DFU_TARGET_NAME);
    }
}
