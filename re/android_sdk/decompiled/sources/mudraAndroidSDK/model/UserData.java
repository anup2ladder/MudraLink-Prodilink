package mudraAndroidSDK.model;

import android.content.Context;
import android.content.SharedPreferences;
import androidx.annotation.RequiresPermission;
import androidx.lifecycle.Observer;
import com.google.gson.Gson;
import java.util.List;
import java.util.Objects;
import mudraAndroidSDK.cloud.CloudClient;
import mudraAndroidSDK.cloud.model.Calibration;
import mudraAndroidSDK.cloud.model.FirmwareVersion;
import mudraAndroidSDK.cloud.model.User;
import mudraAndroidSDK.cloud.model.response.TokenResponse;
import mudraAndroidSDK.enums.HandType;
import mudraAndroidSDK.enums.ServerType;
import mudraAndroidSDK.interfaces.callback.OnSignIn;
import okhttp3.MultipartBody;
import okhttp3.ResponseBody;

/* loaded from: MudraAndroidSDK.aar:classes.jar:mudraAndroidSDK/model/UserData.class */
public class UserData {
    private static final String SHARE_ID = "Mudra_calibration";
    private static final String SHARE_ID_USER = "Mudra_calibration_userInfo";
    private static final String SHARE_ID_TOKEN = "Mudra_calibration_token";
    private static final String SHARE_ID_REFRESH_TOKEN = "Mudra_calibration_refreshToken";
    private static UserData instance;
    private final CloudClient cloudClient = new CloudClient();
    private User user = new User();
    private String refreshToken = "";
    private String token = "";
    private boolean isSignedIn;
    private Object Observer;

    public static UserData getInstance() {
        if (instance == null) {
            instance = new UserData();
        }
        return instance;
    }

    private UserData() {
        setIsSignedIn(false);
    }

    public boolean isSignedIn() {
        return this.isSignedIn;
    }

    @RequiresPermission("android.permission.INTERNET")
    public void signin(String email, String password, String platform, Observer<TokenResponse> observer) {
        this.cloudClient.signin(email, password, platform, UserDataObserverFactory.getSinginObserver(observer, this));
    }

    @RequiresPermission("android.permission.INTERNET")
    public void signin(String email, String password, String platform, OnSignIn sIgnInCallback) {
        Objects.requireNonNull(sIgnInCallback);
        Observer<TokenResponse> observer = sIgnInCallback::run;
        this.cloudClient.signin(email, password, platform, UserDataObserverFactory.getSinginObserver(observer, this));
    }

    public void signOut(Context context) {
        instance = new UserData();
        writeLocally(context);
    }

    public void removeUser() {
        this.user = new User();
    }

    public void loadLocally(Context context) {
        if (context == null) {
            return;
        }
        SharedPreferences sharedPref = getSharedPreferences(context);
        String userInfo = sharedPref.getString(SHARE_ID_USER, "");
        this.user = userInfo.isEmpty() ? new User() : (User) new Gson().fromJson(userInfo, User.class);
        this.refreshToken = sharedPref.getString(SHARE_ID_REFRESH_TOKEN, "");
        this.token = sharedPref.getString(SHARE_ID_TOKEN, "");
        if (!this.refreshToken.isEmpty()) {
            setIsSignedIn(true);
        }
    }

    public void writeLocally(Context context) {
        writeLocally(getSharedPreferences(context));
    }

    private void writeLocally(SharedPreferences sharedPreferences) {
        if (sharedPreferences == null) {
            return;
        }
        SharedPreferences.Editor editor = sharedPreferences.edit();
        editor.putString(SHARE_ID_USER, new Gson().toJson(this.user));
        editor.putString(SHARE_ID_TOKEN, this.token);
        editor.putString(SHARE_ID_REFRESH_TOKEN, this.refreshToken);
        editor.apply();
    }

    static SharedPreferences getSharedPreferences(Context context) {
        return context.getSharedPreferences(SHARE_ID, 0);
    }

    public void updateCalibration(Context context, Calibration calibration, Observer<Boolean> observer) {
        updateCalibration(getSharedPreferences(context), calibration, observer);
    }

    public void updateCalibration(SharedPreferences sharedPreferences, Calibration calibration, Observer<Boolean> observer) {
        this.user.setCalibration(calibration);
        if (this.isSignedIn) {
            this.cloudClient.uploadCalibration(this.token, calibration, UserDataObserverFactory.getCalibrationObserver(observer));
        }
        writeLocally(sharedPreferences);
    }

    void setToken(String accessToken) {
        this.token = accessToken;
        setIsSignedIn(!accessToken.isEmpty());
    }

    void setRefreshToken(String refreshToken) {
        this.refreshToken = refreshToken;
        setIsSignedIn(!refreshToken.isEmpty());
    }

    @RequiresPermission("android.permission.INTERNET")
    void signinFinished(TokenResponse value, Observer<User> observer) {
        setToken(value.getAccessToken());
        this.refreshToken = value.getRefreshToken();
        getUserInfo(observer);
    }

    void setUser(User user) {
        this.user = user;
    }

    void setIsSignedIn(boolean signedIn) {
        this.isSignedIn = signedIn;
    }

    public User getUser() {
        return this.user;
    }

    @RequiresPermission("android.permission.INTERNET")
    public void validateToken(Observer<Boolean> observer) {
        this.cloudClient.checkToken(this.token, UserDataObserverFactory.getCheckTokenObserver(observer, this));
    }

    @RequiresPermission("android.permission.INTERNET")
    public void refreshToken(Observer<Boolean> observer) {
        if (this.refreshToken.isEmpty() || this.user == null || this.user.getEmail() == null || this.user.getEmail().isEmpty()) {
            return;
        }
        this.cloudClient.refreshToken(this.user.getEmail(), this.refreshToken, UserDataObserverFactory.getRefreshTokenObserver(observer, this));
    }

    @RequiresPermission("android.permission.INTERNET")
    public void getUserInfo(Observer<User> observer) {
        this.cloudClient.getUserInfo(this.token, UserDataObserverFactory.getUserInfoObserver(observer, this));
    }

    @RequiresPermission("android.permission.INTERNET")
    public void sendVerificationEmail(String email, Observer<String> observer) {
        this.cloudClient.verification(email, UserDataObserverFactory.getStringObserver(observer));
    }

    @RequiresPermission("android.permission.INTERNET")
    public void signup(String firstName, String lastName, String email, String password, Observer<String> observer) {
        this.cloudClient.signup(firstName, lastName, email, password, UserDataObserverFactory.getSignUpObserver(observer));
    }

    @RequiresPermission("android.permission.INTERNET")
    public void setCurrentHand(String handType, Observer<Boolean> observer) {
        this.user.setCurrentHand(handType.contains("RIGHT") ? HandType.RIGHT : HandType.LEFT);
        this.cloudClient.uploadCurrentHand(this.token, handType, UserDataObserverFactory.getBooleanObserver(observer));
    }

    @RequiresPermission("android.permission.INTERNET")
    public void sendResetPasswordEmail(String email, Observer<String> observer) {
        this.cloudClient.sendResetPasswordEmail(email, UserDataObserverFactory.getResetPasswordObserver(observer));
    }

    @RequiresPermission("android.permission.INTERNET")
    public void resetPassword(String email, String password, String resetCode, Observer<String> observer) {
        this.cloudClient.resetPassword(email, password, resetCode, UserDataObserverFactory.getStringObserver(observer));
    }

    @RequiresPermission("android.permission.INTERNET")
    public void changePassword(String oldPassword, String newPassword, Observer<String> observer) {
        this.cloudClient.changePassword(this.token, oldPassword, newPassword, UserDataObserverFactory.getStringObserver(observer));
    }

    @RequiresPermission("android.permission.INTERNET")
    public void changeName(String newFirstName, String newLastName, Observer<String> observer) {
        this.cloudClient.changeName(this.token, newFirstName, newLastName, UserDataObserverFactory.getChangeNameObserver(observer, this, newFirstName, newLastName));
    }

    @RequiresPermission("android.permission.INTERNET")
    public void uploadRecording(MultipartBody.Part file, Observer<String> observer) {
        this.cloudClient.uploadRecording(this.token, file, UserDataObserverFactory.getStringObserver(observer));
    }

    @RequiresPermission("android.permission.INTERNET")
    public void uploadLogging(MultipartBody.Part file, Observer<String> observer) {
        this.cloudClient.uploadLogging(this.token, file, UserDataObserverFactory.getStringObserver(observer));
    }

    public void getFirmwareVersion(String version, Observer<ResponseBody> observer) {
        this.cloudClient.getFirmwareVersion(this.token, version, UserDataObserverFactory.getResponseBodyObserver(observer));
    }

    public void getVersionDetails(String version, Observer<String> observer) {
        this.cloudClient.getVersionDetails(this.token, version, UserDataObserverFactory.getStringObserver(observer));
    }

    public void getFirmwareLatestVersion(String versionFilter, Observer<String> observer) {
        this.cloudClient.getFirmwareLatestVersion(this.token, versionFilter, UserDataObserverFactory.getStringObserver(observer));
    }

    public void getVersionList(String earliestVersion, String latestVersion, Observer<List<FirmwareVersion>> observer) {
        this.cloudClient.getVersionList(this.token, earliestVersion, latestVersion, UserDataObserverFactory.getFirmwareVersionObserver(observer));
    }

    public void setServerType(ServerType serverType) {
        this.cloudClient.setServerType(serverType);
    }

    @RequiresPermission("android.permission.INTERNET")
    public void uploadTesting(MultipartBody.Part file, Observer<String> observer) {
        this.cloudClient.uploadLogging(this.token, file, UserDataObserverFactory.getStringObserver(observer));
    }

    @RequiresPermission("android.permission.INTERNET")
    public void givePermission(String email, int permissionLevel, Observer<String> observer) {
        this.cloudClient.givePermission(this.token, email, permissionLevel, UserDataObserverFactory.getStringObserver(observer));
    }

    public void updateName(String newFirstName, String newLastName) {
        this.user.setFirstName(newFirstName);
        this.user.setLastName(newLastName);
    }
}
