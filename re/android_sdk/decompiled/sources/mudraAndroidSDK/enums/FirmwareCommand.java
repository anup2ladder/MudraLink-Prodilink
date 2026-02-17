package mudraAndroidSDK.enums;

import mudraAndroidSDK.model.Mudra;

/* loaded from: MudraAndroidSDK.aar:classes.jar:mudraAndroidSDK/enums/FirmwareCommand.class */
public enum FirmwareCommand {
    ENABLE_SNC(0, "EnableSnc"),
    DISABLE_SNC(1, "DisableSnc"),
    GET_SERIAL_NUMBER(2, "GetSerialNumber"),
    ENABLE_IMU_NORM(3, "EnableImuNorm"),
    DISABLE_IMU_NORM(4, "DisableImuNorm"),
    ENABLE_IMU_QUATERNION(5, "EnableImuQuaternion"),
    DISABLE_IMU_QUATERNION(6, "DisableImuQuaternion"),
    ENABLE_IMU_GYRO(7, "EnableImuGyro"),
    DISABLE_IMU_GYRO(8, "DisableImuGyro"),
    ENABLE_IMU_ACC_RAW(9, "EnableImuAccRaw"),
    DISABLE_IMU_ACC_RAW(10, "DisableImuAccRaw"),
    GET_FIRMWARE_VERSION(11, "GetFirmwareVersion"),
    GET_SECONDARY_DEVICES_LIST(12, "GetSecondaryDevicesList"),
    PAIR_SECONDARY_DEVICE(13, "PairSecondaryDevice"),
    UNPAIR_SECONDARY_DEVICE(14, "UnpairSecondaryDevice"),
    CHANGE_SECONDARY_DEVICE(15, "ChangeSecondaryDevice"),
    ENABLE_GESTURE(16, "EnableGesture"),
    DISABLE_GESTURE(17, "DisableGesture"),
    ENABLE_PRESSURE(18, "EnablePressure"),
    DISABLE_PRESSURE(19, "DisablePressure"),
    ENABLE_NAVIGATION(20, "EnableNavigation"),
    DISABLE_NAVIGATION(21, "DisableNavigation"),
    ENABLE_EMBEDDED_AIR_TOUCH(22, "EnableEmbeddedAirTouch"),
    DISABLE_EMBEDDED_AIR_TOUCH(23, "DisableEmbeddedAirTouch"),
    GET_GENERAL_STATUS(24, "GetGeneralStatus"),
    GET_AIR_MOUSE_STATUS(25, "GetAirMouseStatus"),
    SET_SAMPLE_TYPE(26, "SetSampleType"),
    RESET_FUEL_GAUGE(27, "ResetFuelGauge"),
    SEND_FIRMWARE_OUTPUT_TO(28, "SendFirmwareOutputTo"),
    SET_DEVICE_MODE(29, "SetDeviceMode"),
    SET_BAND_MODE(30, "SetBandMode"),
    SET_MAPPER_MODE(31, "SetMapperMode"),
    RESET_MAPPER_MODE(32, "ResetMapperMode"),
    AIR_MOUSE_SPEED(33, "AirMouseSpeed"),
    RESET_AIR_MOUSE(34, "ResetAirMouse"),
    OBJECT_SCALE(35, "ObjectScale"),
    RECENTER_IMU_CUBIC(36, "RecenterImuCubic"),
    STOP_ADVERTISING(37, "StopAdvertising"),
    BUTTON_COMMAND(38, "ButtonCommand"),
    KEYBOARD_COMMAND(39, "KeyBoardCommand"),
    HAND_TYPE(40, "HandType"),
    GENERIC_COMMAND(41, "GenericCommand"),
    SHIPPING_MODE(42, "ShippingMode"),
    BATTERY_INFORMATION(43, "BatteryInformation"),
    UPDATE_HID_MAPPING(44, "UpdateHIDMapping"),
    GET_MOUSE_HID_MAPPER(45, "GetMouseHidMapper"),
    GET_KEYBOARD_HID_MAPPER(46, "GetKeyboardHidMapper"),
    ENTER_TO_DFU_MODE(47, "EnterToDfuMode"),
    SCROLL_SPEED(48, "ScrollSpeed"),
    HID_FREQUENCY(49, "HidFrequency"),
    SCROLL_DIRECTION(50, "ScrollDirection"),
    GET_SCROLL_DIRECTION(51, "GetScrollDirection"),
    GET_MAPPER_MODE(52, "GetMapperMode");

    private final int opcode;
    private final String description;
    public final byte[] bytes;

    FirmwareCommand(int opcode, String description) {
        this.opcode = opcode;
        this.description = description;
        this.bytes = Mudra.getInstance().getFirmwareCommand(opcode);
    }

    public int getOpcode() {
        return this.opcode;
    }

    public String getDescription() {
        return this.description;
    }

    public byte[] commandFromArray(int[] array) {
        byte[] command = this.bytes;
        command[1] = (byte) (array[0] & 255);
        command[2] = (byte) ((array[0] >> 8) & 255);
        command[3] = (byte) (array[1] & 255);
        command[4] = (byte) ((array[1] >> 8) & 255);
        return command;
    }

    public static FirmwareCommand findFirmwareCommand(PowerConfiguration configuration, boolean enable) {
        switch (configuration) {
            case SNC:
                return enable ? ENABLE_SNC : DISABLE_SNC;
            case ImuNorm:
                return enable ? ENABLE_IMU_NORM : DISABLE_IMU_NORM;
            case ImuQuaternion:
                return enable ? ENABLE_IMU_QUATERNION : DISABLE_IMU_QUATERNION;
            case ImuGyro:
                return enable ? ENABLE_IMU_GYRO : DISABLE_IMU_GYRO;
            case ImuAccRaw:
                return enable ? ENABLE_IMU_ACC_RAW : DISABLE_IMU_ACC_RAW;
            case EmbeddedGesture:
                return enable ? ENABLE_GESTURE : DISABLE_GESTURE;
            case EmbeddedPressure:
                return enable ? ENABLE_PRESSURE : DISABLE_PRESSURE;
            case Navigation:
                return enable ? ENABLE_NAVIGATION : DISABLE_NAVIGATION;
            case EmbeddedAirTouch:
                return enable ? ENABLE_EMBEDDED_AIR_TOUCH : DISABLE_EMBEDDED_AIR_TOUCH;
            default:
                return ENABLE_SNC;
        }
    }
}
