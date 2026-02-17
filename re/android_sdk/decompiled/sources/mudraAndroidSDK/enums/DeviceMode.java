package mudraAndroidSDK.enums;

/* loaded from: MudraAndroidSDK.aar:classes.jar:mudraAndroidSDK/enums/DeviceMode.class */
public enum DeviceMode {
    IPHONE,
    MAC,
    APPLE_TV,
    IPAD,
    ANDROID,
    CUSTOM;

    public byte modeByte() {
        switch (this) {
            case IPHONE:
                return (byte) 1;
            case MAC:
                return (byte) 5;
            case APPLE_TV:
                return (byte) 2;
            case IPAD:
                return (byte) 8;
            case CUSTOM:
                return (byte) 7;
            case ANDROID:
                return (byte) 16;
            default:
                return (byte) 0;
        }
    }
}
