package mudraAndroidSDK.model;

import mudraAndroidSDK.interfaces.callback.OnDataReceivedCallback;

/* loaded from: MudraAndroidSDK.aar:classes.jar:mudraAndroidSDK/model/CallbackCommand.class */
public class CallbackCommand {
    private final byte[] command;
    private final OnDataReceivedCallback callback;

    public CallbackCommand(byte[] command, OnDataReceivedCallback callback) {
        this.command = command;
        this.callback = callback;
    }

    public byte[] getCommand() {
        return this.command;
    }

    public OnDataReceivedCallback getCallback() {
        return this.callback;
    }
}
