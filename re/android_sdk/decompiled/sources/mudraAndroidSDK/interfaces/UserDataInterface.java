package mudraAndroidSDK.interfaces;

import android.content.Context;
import android.content.SharedPreferences;
import androidx.lifecycle.Observer;
import java.util.List;
import mudraAndroidSDK.cloud.model.Calibration;
import mudraAndroidSDK.cloud.model.FirmwareVersion;
import mudraAndroidSDK.cloud.model.User;
import mudraAndroidSDK.cloud.model.response.TokenResponse;
import mudraAndroidSDK.enums.ServerType;
import okhttp3.MultipartBody;
import okhttp3.ResponseBody;

/* loaded from: MudraAndroidSDK.aar:classes.jar:mudraAndroidSDK/interfaces/UserDataInterface.class */
public interface UserDataInterface {
    boolean isSignedIn();

    void signin(String str, String str2, String str3, Observer<TokenResponse> observer);

    void signOut(Context context);

    void loadLocally(Context context);

    void writeLocally(Context context);

    void updateCalibration(Context context, Calibration calibration, Observer<Boolean> observer);

    void updateCalibration(SharedPreferences sharedPreferences, Calibration calibration, Observer<Boolean> observer);

    User getUser();

    void validateToken(Observer<Boolean> observer);

    void refreshToken(Observer<Boolean> observer);

    void getUserInfo(Observer<User> observer);

    void sendVerificationEmail(String str, Observer<String> observer);

    void signup(String str, String str2, String str3, String str4, Observer<String> observer);

    void setCurrentHand(String str, Observer<Boolean> observer);

    void sendResetPasswordEmail(String str, Observer<String> observer);

    void resetPassword(String str, String str2, String str3, Observer<String> observer);

    void changePassword(String str, String str2, Observer<String> observer);

    void uploadRecording(MultipartBody.Part part, Observer<String> observer);

    void uploadLogging(MultipartBody.Part part, Observer<String> observer);

    void getFirmwareVersion(String str, Observer<ResponseBody> observer);

    void getVersionDetails(String str, Observer<String> observer);

    void getFirmwareLatestVersion(String str, Observer<String> observer);

    void getVersionList(String str, String str2, Observer<List<FirmwareVersion>> observer);

    void setServerType(ServerType serverType);
}
