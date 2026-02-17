package mudraAndroidSDK.enums;

/* loaded from: MudraAndroidSDK.aar:classes.jar:mudraAndroidSDK/enums/EventType.class */
public enum EventType {
    GestureEvent(0),
    ButtonEvent(1);

    public final int opCode;

    EventType(int opCode) {
        this.opCode = (byte) opCode;
    }
}
