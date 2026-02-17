package mudraAndroidSDK.model;

/* loaded from: MudraAndroidSDK.aar:classes.jar:mudraAndroidSDK/model/BatteryInformation.class */
public class BatteryInformation {
    private static final float CAPACITY_RES = 0.005f;
    private static final float VOLTAGE_RES = 7.8125E-5f;
    private static final float CURRENT_RES = 0.0015625f;
    private static final float CYCLES_RES = 0.01f;
    private static final float TIME_RES = 5.625f;
    private Float batteryVoltage;
    private Float batteryCapacity;
    private Float batteryCurrent;
    private Float batteryCycles;
    private Integer batteryTime;
    private Integer batterySoc;
    private Integer batteryAge;
    private Float batteryFullCapacity;
    private Integer pmicRegErcFlag;
    private Integer pmicRegIntChg;
    private Integer pmicRegIntGlbl0;
    private Integer pmicRegIntGlbl1;
    private Integer pmicRegStatChgA;
    private Integer pmicRegStatChgB;
    private Integer pmicRegStatGlbl;

    public BatteryInformation(int batterySoc, int batteryAge, float batteryVoltage, float batteryCapacity, float batteryCurrent, float batteryCycles, int batteryTime, float batteryFullCapacity, int pmicRegErcFlag, int pmicRegIntChg, int pmicRegIntGlbl0, int pmicRegIntGlbl1, int pmicRegStatChgA, int pmicRegStatChgB, int pmicRegStatGlbl) {
        this.batterySoc = Integer.valueOf(batterySoc);
        this.batteryAge = Integer.valueOf(batteryAge);
        this.batteryVoltage = Float.valueOf(batteryVoltage * VOLTAGE_RES);
        this.batteryCapacity = Float.valueOf(batteryCapacity * CAPACITY_RES);
        this.batteryCurrent = Float.valueOf(batteryCurrent * CURRENT_RES);
        this.batteryCycles = Float.valueOf(batteryCycles * CYCLES_RES);
        this.batteryTime = Integer.valueOf(batteryTime * 5);
        this.batteryFullCapacity = Float.valueOf(batteryFullCapacity * CAPACITY_RES);
        this.pmicRegErcFlag = Integer.valueOf(pmicRegErcFlag);
        this.pmicRegIntChg = Integer.valueOf(pmicRegIntChg);
        this.pmicRegIntGlbl0 = Integer.valueOf(pmicRegIntGlbl0);
        this.pmicRegIntGlbl1 = Integer.valueOf(pmicRegIntGlbl1);
        this.pmicRegStatChgA = Integer.valueOf(pmicRegStatChgA);
        this.pmicRegStatChgB = Integer.valueOf(pmicRegStatChgB);
        this.pmicRegStatGlbl = Integer.valueOf(pmicRegStatGlbl);
    }

    public Float getBatteryVoltage() {
        return this.batteryVoltage;
    }

    public Float getBatteryCapacity() {
        return this.batteryCapacity;
    }

    public Float getBatteryCurrent() {
        return this.batteryCurrent;
    }

    public Float getBatteryCycles() {
        return this.batteryCycles;
    }

    public Integer getBatteryTime() {
        return this.batteryTime;
    }

    public Integer getBatterySoc() {
        return this.batterySoc;
    }

    public Integer getBatteryAge() {
        return this.batteryAge;
    }

    public Float getBatteryFullCapacity() {
        return this.batteryFullCapacity;
    }

    public Integer getPmicRegErcFlag() {
        return this.pmicRegErcFlag;
    }

    public Integer getPmicRegIntChg() {
        return this.pmicRegIntChg;
    }

    public Integer getPmicRegIntGlbl0() {
        return this.pmicRegIntGlbl0;
    }

    public Integer getPmicRegIntGlbl1() {
        return this.pmicRegIntGlbl1;
    }

    public Integer getPmicRegStatChgA() {
        return this.pmicRegStatChgA;
    }

    public Integer getPmicRegStatChgB() {
        return this.pmicRegStatChgB;
    }

    public Integer getPmicRegStatGlbl() {
        return this.pmicRegStatGlbl;
    }
}
