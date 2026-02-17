package mudraAndroidSDK.enums;

/* loaded from: MudraAndroidSDK.aar:classes.jar:mudraAndroidSDK/enums/MessageValue.class */
public enum MessageValue {
    ON_AIR_MOUSE_CALIBRATION_FINISHED(3),
    ON_SECONDARY_DEVICE_PAIRED(6),
    ON_SECONDARY_DEVICE_UNPAIRED(7),
    ON_SECONDARY_DEVICE_CHANGED(8),
    ON_SECONDARY_DEVICE_ACTION_FAILED(9),
    ON_SECONDARY_DEVICE_LIST_INIT(10),
    ON_BATTERY_INFORMATION(19),
    ERROR(-1);

    public final byte message;

    MessageValue(int message) {
        this.message = (byte) message;
    }

    public static MessageValue getMessageFromBytes(byte[] bytes) {
        return bytes[0] == ON_SECONDARY_DEVICE_PAIRED.message ? ON_SECONDARY_DEVICE_PAIRED : bytes[0] == ON_SECONDARY_DEVICE_UNPAIRED.message ? ON_SECONDARY_DEVICE_UNPAIRED : bytes[0] == ON_SECONDARY_DEVICE_CHANGED.message ? ON_SECONDARY_DEVICE_CHANGED : bytes[0] == ON_SECONDARY_DEVICE_ACTION_FAILED.message ? ON_SECONDARY_DEVICE_ACTION_FAILED : bytes[0] == ON_SECONDARY_DEVICE_LIST_INIT.message ? ON_SECONDARY_DEVICE_LIST_INIT : bytes[0] == ON_BATTERY_INFORMATION.message ? ON_BATTERY_INFORMATION : ERROR;
    }
}
