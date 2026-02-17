package mudraAndroidSDK.enums;

/* loaded from: MudraAndroidSDK.aar:classes.jar:mudraAndroidSDK/enums/ScrollDirection.class */
public enum ScrollDirection {
    NORMAL,
    REVERSE;

    public byte modeByte() {
        switch (this) {
            case REVERSE:
                return (byte) -1;
            default:
                return (byte) 0;
        }
    }

    public static ScrollDirection fromValue(int value) {
        switch (value) {
            case 255:
                return REVERSE;
            default:
                return NORMAL;
        }
    }
}
