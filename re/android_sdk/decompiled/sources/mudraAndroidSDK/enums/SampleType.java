package mudraAndroidSDK.enums;

/* loaded from: MudraAndroidSDK.aar:classes.jar:mudraAndroidSDK/enums/SampleType.class */
public enum SampleType {
    _16Bit,
    _24Bit;

    public byte opCode() {
        switch (this) {
            case _16Bit:
                return (byte) 0;
            case _24Bit:
                return (byte) 1;
            default:
                return (byte) 0;
        }
    }

    public static SampleType fromValue(int sampleType) {
        return sampleType == 0 ? _16Bit : _24Bit;
    }
}
