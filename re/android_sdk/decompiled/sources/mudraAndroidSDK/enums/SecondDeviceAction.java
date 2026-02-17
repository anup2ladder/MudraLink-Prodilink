package mudraAndroidSDK.enums;

/* loaded from: MudraAndroidSDK.aar:classes.jar:mudraAndroidSDK/enums/SecondDeviceAction.class */
public enum SecondDeviceAction {
    UNPAIR,
    PAIR,
    CHANGE;

    public static SecondDeviceAction getSecondDeviceAction(int num) {
        return num == 0 ? UNPAIR : num == 1 ? PAIR : CHANGE;
    }

    public static int getSecondDeviceAction(SecondDeviceAction secondDeviceAction) {
        if (secondDeviceAction == UNPAIR) {
            return 0;
        }
        return secondDeviceAction == PAIR ? 1 : 2;
    }
}
