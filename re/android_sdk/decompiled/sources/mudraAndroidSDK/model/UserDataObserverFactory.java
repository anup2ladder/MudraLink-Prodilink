package mudraAndroidSDK.model;

import androidx.annotation.NonNull;
import io.reactivex.Observer;
import io.reactivex.disposables.Disposable;
import java.util.List;
import mudraAndroidSDK.cloud.model.FirmwareVersion;
import mudraAndroidSDK.cloud.model.User;
import mudraAndroidSDK.cloud.model.response.TokenResponse;
import okhttp3.ResponseBody;

/* loaded from: MudraAndroidSDK.aar:classes.jar:mudraAndroidSDK/model/UserDataObserverFactory.class */
public class UserDataObserverFactory {
    static Observer<Boolean> getCalibrationObserver(final androidx.lifecycle.Observer<Boolean> observer) {
        return new Observer<Boolean>() { // from class: mudraAndroidSDK.model.UserDataObserverFactory.1
            public void onSubscribe(@NonNull Disposable d) {
            }

            public void onNext(@NonNull Boolean value) {
                if (observer != null) {
                    observer.onChanged(value);
                }
            }

            public void onError(@NonNull Throwable e) {
                if (observer != null) {
                    observer.onChanged((Object) null);
                }
            }

            public void onComplete() {
            }
        };
    }

    static Observer<Boolean> getCheckTokenObserver(final androidx.lifecycle.Observer<Boolean> observer, final UserData userData) {
        return new Observer<Boolean>() { // from class: mudraAndroidSDK.model.UserDataObserverFactory.2
            public void onSubscribe(@NonNull Disposable d) {
            }

            public void onNext(@NonNull Boolean value) {
                if (!value.booleanValue()) {
                    userData.setIsSignedIn(true);
                }
                if (observer != null) {
                    observer.onChanged(value);
                }
            }

            public void onError(@NonNull Throwable e) {
                if (observer != null) {
                    observer.onChanged((Object) null);
                }
            }

            public void onComplete() {
            }
        };
    }

    static Observer<Boolean> getBooleanObserver(final androidx.lifecycle.Observer<Boolean> observer) {
        return new Observer<Boolean>() { // from class: mudraAndroidSDK.model.UserDataObserverFactory.3
            public void onSubscribe(@NonNull Disposable d) {
            }

            public void onNext(@NonNull Boolean aBoolean) {
                if (observer != null) {
                    observer.onChanged(aBoolean);
                }
            }

            public void onError(@NonNull Throwable e) {
                if (observer != null) {
                    observer.onChanged((Object) null);
                }
            }

            public void onComplete() {
            }
        };
    }

    static Observer<TokenResponse> getRefreshTokenObserver(final androidx.lifecycle.Observer<Boolean> observer, final UserData userData) {
        return new Observer<TokenResponse>() { // from class: mudraAndroidSDK.model.UserDataObserverFactory.4
            public void onSubscribe(@NonNull Disposable d) {
            }

            public void onNext(@NonNull TokenResponse value) {
                userData.setToken(value.getAccessToken());
                userData.setRefreshToken(value.getRefreshToken());
                if (observer != null) {
                    observer.onChanged(Boolean.valueOf((value.getRefreshToken() == null || value.getRefreshToken().isEmpty()) ? false : true));
                }
            }

            public void onError(@NonNull Throwable e) {
                userData.setToken("");
                userData.setRefreshToken("");
                if (observer != null) {
                    observer.onChanged((Object) null);
                }
            }

            public void onComplete() {
            }
        };
    }

    static Observer<TokenResponse> getSinginObserver(final androidx.lifecycle.Observer<TokenResponse> observer, final UserData userData) {
        return new Observer<TokenResponse>() { // from class: mudraAndroidSDK.model.UserDataObserverFactory.5
            public void onSubscribe(@NonNull Disposable d) {
            }

            public void onNext(@NonNull TokenResponse tokenResponse) {
                UserData userData2 = userData;
                androidx.lifecycle.Observer observer2 = observer;
                userData2.signinFinished(tokenResponse, user -> {
                    if (observer2 != null) {
                        observer2.onChanged(tokenResponse);
                    }
                });
            }

            public void onError(@NonNull Throwable e) {
                if (observer != null) {
                    observer.onChanged(new TokenResponse(e.getMessage(), null));
                }
            }

            public void onComplete() {
            }
        };
    }

    static Observer<User> getUserInfoObserver(final androidx.lifecycle.Observer<User> observer, final UserData userData) {
        return new Observer<User>() { // from class: mudraAndroidSDK.model.UserDataObserverFactory.6
            public void onSubscribe(@NonNull Disposable d) {
            }

            public void onNext(@NonNull User user) {
                userData.setUser(user);
                if (observer != null) {
                    observer.onChanged(user);
                }
            }

            public void onError(@NonNull Throwable e) {
                if (observer != null) {
                    observer.onChanged((Object) null);
                }
            }

            public void onComplete() {
            }
        };
    }

    static Observer<String> getStringObserver(final androidx.lifecycle.Observer<String> observer) {
        return new Observer<String>() { // from class: mudraAndroidSDK.model.UserDataObserverFactory.7
            public void onSubscribe(@NonNull Disposable d) {
            }

            public void onNext(@NonNull String s) {
                if (observer != null) {
                    observer.onChanged(s);
                }
            }

            public void onError(@NonNull Throwable e) {
                if (observer != null) {
                    observer.onChanged((Object) null);
                }
            }

            public void onComplete() {
            }
        };
    }

    static Observer<String> getSignUpObserver(final androidx.lifecycle.Observer<String> observer) {
        return new Observer<String>() { // from class: mudraAndroidSDK.model.UserDataObserverFactory.8
            public void onSubscribe(@NonNull Disposable d) {
            }

            public void onNext(@NonNull String s) {
                if (observer != null) {
                    observer.onChanged(s);
                }
            }

            public void onError(@NonNull Throwable e) {
                if (observer != null) {
                    observer.onChanged(e.getMessage());
                }
            }

            public void onComplete() {
            }
        };
    }

    public static Observer<List<FirmwareVersion>> getFirmwareVersionObserver(final androidx.lifecycle.Observer<List<FirmwareVersion>> observer) {
        return new Observer<List<FirmwareVersion>>() { // from class: mudraAndroidSDK.model.UserDataObserverFactory.9
            public void onSubscribe(Disposable d) {
            }

            public void onNext(List<FirmwareVersion> strings) {
                if (observer != null) {
                    observer.onChanged(strings);
                }
            }

            public void onError(Throwable e) {
                if (observer != null) {
                    observer.onChanged((Object) null);
                }
            }

            public void onComplete() {
            }
        };
    }

    public static Observer<ResponseBody> getResponseBodyObserver(final androidx.lifecycle.Observer<ResponseBody> observer) {
        return new Observer<ResponseBody>() { // from class: mudraAndroidSDK.model.UserDataObserverFactory.10
            public void onSubscribe(Disposable d) {
            }

            public void onNext(ResponseBody responseBody) {
                if (observer != null) {
                    observer.onChanged(responseBody);
                }
            }

            public void onError(Throwable e) {
                if (observer != null) {
                    observer.onChanged((Object) null);
                }
            }

            public void onComplete() {
            }
        };
    }

    public static Observer<String> getChangeNameObserver(final androidx.lifecycle.Observer<String> observer, final UserData userData, final String newFirstName, final String newLastName) {
        return new Observer<String>() { // from class: mudraAndroidSDK.model.UserDataObserverFactory.11
            public void onSubscribe(Disposable d) {
            }

            public void onNext(String s) {
                userData.updateName(newFirstName, newLastName);
                if (observer != null) {
                    observer.onChanged(s);
                }
            }

            public void onError(@NonNull Throwable e) {
                if (observer != null) {
                    observer.onChanged((Object) null);
                }
            }

            public void onComplete() {
            }
        };
    }

    public static Observer<String> getResetPasswordObserver(final androidx.lifecycle.Observer<String> observer) {
        return new Observer<String>() { // from class: mudraAndroidSDK.model.UserDataObserverFactory.12
            public void onSubscribe(Disposable d) {
            }

            public void onNext(String s) {
                if (observer != null) {
                    observer.onChanged(s);
                }
            }

            public void onError(@NonNull Throwable e) {
                if (observer != null) {
                    observer.onChanged(e.getMessage());
                }
            }

            public void onComplete() {
            }
        };
    }
}
