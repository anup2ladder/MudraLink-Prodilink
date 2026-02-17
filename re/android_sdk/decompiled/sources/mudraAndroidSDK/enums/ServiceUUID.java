package mudraAndroidSDK.enums;

import java.util.UUID;

/* loaded from: MudraAndroidSDK.aar:classes.jar:mudraAndroidSDK/enums/ServiceUUID.class */
public enum ServiceUUID {
    MAIN("0000fff0-0000-1000-8000-00805f9b34fb"),
    BATTERY("0000180F-0000-1000-8000-00805f9b34fb"),
    DEVICE_INFORMATION("0000180A-0000-1000-8000-00805f9b34fb");

    public final UUID uuid;

    ServiceUUID(String srt) {
        this.uuid = UUID.fromString(srt);
    }
}
