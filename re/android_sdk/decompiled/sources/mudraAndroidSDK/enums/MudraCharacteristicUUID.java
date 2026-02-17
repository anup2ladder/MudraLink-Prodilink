package mudraAndroidSDK.enums;

import java.util.UUID;

/* loaded from: MudraAndroidSDK.aar:classes.jar:mudraAndroidSDK/enums/MudraCharacteristicUUID.class */
public enum MudraCharacteristicUUID {
    SNC("0000fff4-0000-1000-8000-00805f9b34fb"),
    IMU("0000fff5-0000-1000-8000-00805f9b34fb"),
    COMMAND("0000fff1-0000-1000-8000-00805f9b34fb"),
    LOGGING("0000FFF2-0000-1000-8000-00805f9b34fb"),
    MESSAGE("0000FFF6-0000-1000-8000-00805f9b34fb"),
    BATTERY("00002A19-0000-1000-8000-00805f9b34fb"),
    FIRMWARE_VERSION("00002A26-0000-1000-8000-00805f9b34fb"),
    CHARGING_STATE("00002A1A-0000-1000-8000-00805f9b34fb"),
    SERIAL_RIGHT_PART("00002A25-0000-1000-8000-00805f9b34fb"),
    SERIAL_LEFT_PART("00002A27-0000-1000-8000-00805f9b34fb"),
    CONFIG("8EC90003-F315-4F60-9FB8-838830DAEA50");

    public final UUID uuid;

    MudraCharacteristicUUID(String srt) {
        this.uuid = UUID.fromString(srt);
    }
}
