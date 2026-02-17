package mudraAndroidSDK.enums;

/* loaded from: MudraAndroidSDK.aar:classes.jar:mudraAndroidSDK/enums/ServerType.class */
public enum ServerType {
    Debug("https://app.mudra-server.com/api/v1/"),
    Production("https://www.mudra-server.com/api/v1/");

    public final String address;

    ServerType(String address) {
        this.address = address;
    }
}
