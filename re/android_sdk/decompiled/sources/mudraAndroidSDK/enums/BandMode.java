package mudraAndroidSDK.enums;

/* loaded from: MudraAndroidSDK.aar:classes.jar:mudraAndroidSDK/enums/BandMode.class */
public enum BandMode {
    MUDRA_BAND,
    MUDRA_LINK;

    public byte modeByte() {
        switch (this) {
            case MUDRA_LINK:
                return (byte) 1;
            default:
                return (byte) 0;
        }
    }

    public static BandMode fromValue(int value) {
        switch (value) {
            case 1:
                return MUDRA_LINK;
            default:
                return MUDRA_BAND;
        }
    }
}
