package mudraAndroidSDK.enums;

/* loaded from: MudraAndroidSDK.aar:classes.jar:mudraAndroidSDK/enums/SecondDevice.class */
public enum SecondDevice {
    IPHONE,
    MAC,
    APPLE_TV,
    IPAD,
    ANDROID;

    public static SecondDevice getSecondDevice(int num) {
        return num == 0 ? IPHONE : num == 1 ? MAC : num == 2 ? APPLE_TV : num == 3 ? IPAD : ANDROID;
    }

    public static int getSecondDevice(SecondDevice secondDevice) {
        if (secondDevice == IPHONE) {
            return 0;
        }
        if (secondDevice == MAC) {
            return 1;
        }
        if (secondDevice == APPLE_TV) {
            return 2;
        }
        return secondDevice == IPAD ? 3 : 10;
    }
}
