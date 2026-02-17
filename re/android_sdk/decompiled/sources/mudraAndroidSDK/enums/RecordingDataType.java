package mudraAndroidSDK.enums;

/* loaded from: MudraAndroidSDK.aar:classes.jar:mudraAndroidSDK/enums/RecordingDataType.class */
public enum RecordingDataType {
    SNC_TS(0),
    SNC_APP_TS(1),
    SNC_BUTTON(2),
    SNC1(3),
    SNC2(4),
    SNC3(5),
    SNC_NO_FACTOR1(6),
    SNC_NO_FACTOR2(7),
    SNC_NO_FACTOR3(8),
    ACC_TS(9),
    ACC_APP_TS(10),
    ACC_BUTTON(11),
    ACC1(12),
    ACC2(13),
    ACC3(14),
    ACC_NO_FACTOR1(15),
    ACC_NO_FACTOR2(16),
    ACC_NO_FACTOR3(17),
    GYR_TS(18),
    GYR_APP_TS(19),
    GYR_BUTTON(20),
    GYRO1(21),
    GYRO2(22),
    GYRO3(23),
    GYRO_NO_FACTOR1(24),
    GYRO_NO_FACTOR2(25),
    GYRO_NO_FACTOR3(26),
    BUTTON(27),
    FSR(28),
    NEURAL_OUTPUT_SNC_A(29),
    NEURAL_OUTPUT_SNC_B(30),
    PRESSURE(31);

    private final int value;

    RecordingDataType(int value) {
        this.value = value;
    }

    public int getValue() {
        return this.value;
    }

    public static RecordingDataType fromValue(int value) {
        for (RecordingDataType type : values()) {
            if (type.value == value) {
                return type;
            }
        }
        throw null;
    }
}
