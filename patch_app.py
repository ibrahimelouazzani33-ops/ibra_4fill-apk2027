#!/usr/bin/env python3
# 4Filo Pro - native build patcher (used by .github/workflows/build-apk.yml)
#   python3 patch_app.py native android
import re, sys, os, base64, json

def die(m):
    sys.exit("PATCH ERROR: " + m)

def warn(m):
    print("PATCH WARNING: " + m)

JAVA_MAIN = r'''package com.ibra.fill;

import android.os.Bundle;
import com.getcapacitor.BridgeActivity;

public class MainActivity extends BridgeActivity {
    @Override
    public void onCreate(Bundle savedInstanceState) {
        registerPlugin(IbraBioPlugin.class);
        registerPlugin(IbraGoogleAuthPlugin.class);
        registerPlugin(IbraSysPlugin.class);
        super.onCreate(savedInstanceState);
    }
}'''

JAVA_BIO = r'''package com.ibra.fill;

import androidx.annotation.NonNull;
import androidx.biometric.BiometricManager;
import androidx.biometric.BiometricPrompt;
import androidx.core.content.ContextCompat;
import androidx.fragment.app.FragmentActivity;
import com.getcapacitor.JSObject;
import com.getcapacitor.Plugin;
import com.getcapacitor.PluginCall;
import com.getcapacitor.PluginMethod;
import com.getcapacitor.annotation.CapacitorPlugin;
import java.util.concurrent.Executor;

@CapacitorPlugin(name = "IbraBio")
public class IbraBioPlugin extends Plugin {

    private static final int AUTH =
        BiometricManager.Authenticators.BIOMETRIC_STRONG | BiometricManager.Authenticators.BIOMETRIC_WEAK;

    @PluginMethod
    public void isAvailable(PluginCall call) {
        boolean ok = false;
        try {
            ok = BiometricManager.from(getContext()).canAuthenticate(AUTH) == BiometricManager.BIOMETRIC_SUCCESS;
        } catch (Exception e) {
            ok = false;
        }
        JSObject ret = new JSObject();
        ret.put("available", ok);
        call.resolve(ret);
    }

    @PluginMethod
    public void authenticate(final PluginCall call) {
        final FragmentActivity activity = getActivity();
        if (activity == null) {
            call.reject("no_activity");
            return;
        }
        final String title = call.getString("title", "IBRA 4FILL");
        final String cancel = call.getString("cancel", "Cancel");
        activity.runOnUiThread(new Runnable() {
            @Override
            public void run() {
                try {
                    Executor executor = ContextCompat.getMainExecutor(activity);
                    BiometricPrompt prompt = new BiometricPrompt(activity, executor, new BiometricPrompt.AuthenticationCallback() {
                        @Override
                        public void onAuthenticationSucceeded(@NonNull BiometricPrompt.AuthenticationResult result) {
                            call.resolve();
                        }

                        @Override
                        public void onAuthenticationError(int errorCode, @NonNull CharSequence errString) {
                            call.reject(String.valueOf(errString));
                        }
                    });
                    BiometricPrompt.PromptInfo info = new BiometricPrompt.PromptInfo.Builder()
                        .setTitle(title)
                        .setAllowedAuthenticators(AUTH)
                        .setNegativeButtonText(cancel)
                        .build();
                    prompt.authenticate(info);
                } catch (Exception e) {
                    call.reject(String.valueOf(e.getMessage()));
                }
            }
        });
    }
}'''

JAVA_GOOGLE = r'''package com.ibra.fill;

import android.app.Activity;
import android.app.PendingIntent;
import android.content.Intent;
import android.content.IntentSender;
import com.getcapacitor.JSObject;
import com.getcapacitor.Plugin;
import com.getcapacitor.PluginCall;
import com.getcapacitor.PluginMethod;
import com.getcapacitor.annotation.CapacitorPlugin;
import com.google.android.gms.auth.api.identity.AuthorizationRequest;
import com.google.android.gms.auth.api.identity.AuthorizationResult;
import com.google.android.gms.auth.api.identity.Identity;
import com.google.android.gms.common.api.ApiException;
import com.google.android.gms.common.api.Scope;
import java.util.ArrayList;
import java.util.List;

@CapacitorPlugin(name = "IbraGoogle", requestCodes = { 9317 })
public class IbraGoogleAuthPlugin extends Plugin {

    private static final int REQ = 9317;
    private static final String SCOPE = "https://www.googleapis.com/auth/drive.appdata";

    @PluginMethod
    public void getToken(final PluginCall call) {
        final boolean interactive = Boolean.TRUE.equals(call.getBoolean("interactive", false));
        try {
            List<Scope> scopes = new ArrayList<>();
            scopes.add(new Scope(SCOPE));
            AuthorizationRequest request = AuthorizationRequest.builder().setRequestedScopes(scopes).build();
            Identity.getAuthorizationClient(getActivity())
                .authorize(request)
                .addOnSuccessListener(result -> {
                    if (result.hasResolution()) {
                        if (!interactive) {
                            call.reject("needs_consent");
                            return;
                        }
                        PendingIntent pi = result.getPendingIntent();
                        if (pi == null) {
                            call.reject("no_resolution");
                            return;
                        }
                        saveCall(call);
                        try {
                            getActivity().startIntentSenderForResult(pi.getIntentSender(), REQ, null, 0, 0, 0, null);
                        } catch (IntentSender.SendIntentException ex) {
                            freeSavedCall();
                            call.reject("send_failed");
                        }
                    } else {
                        resolveToken(call, result);
                    }
                })
                .addOnFailureListener(e -> {
                    String m = String.valueOf(e.getMessage());
                    if (e instanceof ApiException) {
                        m = "code " + ((ApiException) e).getStatusCode() + ": " + m;
                    }
                    call.reject(m);
                });
        } catch (Exception e) {
            call.reject(String.valueOf(e.getMessage()));
        }
    }

    @Override
    protected void handleOnActivityResult(int requestCode, int resultCode, Intent data) {
        super.handleOnActivityResult(requestCode, resultCode, data);
        if (requestCode != REQ) {
            return;
        }
        PluginCall call = getSavedCall();
        if (call == null) {
            return;
        }
        try {
            if (data != null) {
                AuthorizationResult result = Identity.getAuthorizationClient(getActivity()).getAuthorizationResultFromIntent(data);
                freeSavedCall();
                if (result != null && result.getAccessToken() != null) {
                    resolveToken(call, result);
                    return;
                }
            } else {
                freeSavedCall();
            }
            call.reject("cancelled (resultCode=" + resultCode + ", data=" + (data != null) + ")");
        } catch (Exception e) {
            freeSavedCall();
            String m = String.valueOf(e.getMessage());
            if (e instanceof ApiException) {
                m = "code " + ((ApiException) e).getStatusCode() + ": " + m;
            }
            call.reject(m + " (resultCode=" + resultCode + ")");
        }
    }

    private void resolveToken(PluginCall call, AuthorizationResult result) {
        String token = result.getAccessToken();
        if (token == null) {
            call.reject("no_token");
            return;
        }
        JSObject ret = new JSObject();
        ret.put("accessToken", token);
        call.resolve(ret);
    }
}'''

JAVA_SYS = r'''package com.ibra.fill;

import android.content.ComponentName;
import android.content.Context;
import android.content.Intent;
import android.net.Uri;
import android.os.PowerManager;
import android.provider.Settings;
import com.getcapacitor.JSObject;
import com.getcapacitor.Plugin;
import com.getcapacitor.PluginCall;
import com.getcapacitor.PluginMethod;
import com.getcapacitor.annotation.CapacitorPlugin;

@CapacitorPlugin(name = "IbraSys")
public class IbraSysPlugin extends Plugin {

    private void launch(Intent i) {
        i.addFlags(Intent.FLAG_ACTIVITY_NEW_TASK);
        getContext().startActivity(i);
    }

    @PluginMethod
    public void batteryStatus(PluginCall call) {
        boolean ignoring = false;
        try {
            PowerManager pm = (PowerManager) getContext().getSystemService(Context.POWER_SERVICE);
            if (pm != null) {
                ignoring = pm.isIgnoringBatteryOptimizations(getContext().getPackageName());
            }
        } catch (Exception e) {
            ignoring = false;
        }
        JSObject ret = new JSObject();
        ret.put("ignoring", ignoring);
        call.resolve(ret);
    }

    @PluginMethod
    public void requestIgnoreBattery(PluginCall call) {
        try {
            Intent i = new Intent(Settings.ACTION_REQUEST_IGNORE_BATTERY_OPTIMIZATIONS);
            i.setData(Uri.parse("package:" + getContext().getPackageName()));
            launch(i);
            call.resolve();
        } catch (Exception e) {
            try {
                launch(new Intent(Settings.ACTION_IGNORE_BATTERY_OPTIMIZATION_SETTINGS));
                call.resolve();
            } catch (Exception e2) {
                call.reject(String.valueOf(e2.getMessage()));
            }
        }
    }

    @PluginMethod
    public void openAppSettings(PluginCall call) {
        try {
            Intent i = new Intent(Settings.ACTION_APPLICATION_DETAILS_SETTINGS);
            i.setData(Uri.parse("package:" + getContext().getPackageName()));
            launch(i);
            call.resolve();
        } catch (Exception e) {
            call.reject(String.valueOf(e.getMessage()));
        }
    }

    @PluginMethod
    public void openAutoStart(PluginCall call) {
        String[][] targets = new String[][] {
            { "com.miui.securitycenter", "com.miui.permcenter.autostart.AutoStartManagementActivity" },
            { "com.huawei.systemmanager", "com.huawei.systemmanager.startupmgr.ui.StartupNormalAppListActivity" },
            { "com.huawei.systemmanager", "com.huawei.systemmanager.optimize.process.ProtectActivity" },
            { "com.coloros.safecenter", "com.coloros.safecenter.permission.startup.StartupAppListActivity" },
            { "com.oppo.safe", "com.oppo.safe.permission.startup.StartupAppListActivity" },
            { "com.vivo.permissionmanager", "com.vivo.permissionmanager.activity.BgStartUpManagerActivity" },
            { "com.samsung.android.lool", "com.samsung.android.sm.ui.battery.BatteryActivity" },
            { "com.transsion.phonemaster", "com.cyin.himgr.autostart.AutoStartActivity" }
        };
        boolean opened = false;
        for (int n = 0; n < targets.length && !opened; n++) {
            try {
                Intent i = new Intent();
                i.setComponent(new ComponentName(targets[n][0], targets[n][1]));
                launch(i);
                opened = true;
            } catch (Exception ignored) {
                opened = false;
            }
        }
        if (!opened) {
            try {
                Intent i = new Intent(Settings.ACTION_APPLICATION_DETAILS_SETTINGS);
                i.setData(Uri.parse("package:" + getContext().getPackageName()));
                launch(i);
                opened = true;
            } catch (Exception e) {
                call.reject(String.valueOf(e.getMessage()));
                return;
            }
        }
        JSObject ret = new JSObject();
        ret.put("opened", opened);
        call.resolve(ret);
    }
}'''

ICONS_JSON = r'''{"mipmap-mdpi/ic_launcher.png": "iVBORw0KGgoAAAANSUhEUgAAADAAAAAwCAMAAABg3Am1AAAAYFBMVEViUQcJCQ2ujgPX19eUegQJCQ0tJg5aWlxHPAmXl5jRqwI+PkELCw3+/v4AAAFISErDw8QYFxbo6Ol5eXtmZmiEbAanp6k3NzolJSg7MQq4uLgICAmGhoh+foAKCg0KCg26VXA7AAAAIHRSTlP/af///4/////////+/wL///////////////8p//+w2MLvxsQAAAG7SURBVHjavZbtloIgEIbxI6tdJr5MTEnv/y53GMCtk7myP3p/cGiYB16QAHYhjcU08w3NUzGGTEblge/QYQHGme/SPAZg5Ls1EjDvB2YPHHiGDgjwLF1YkQcUbMoDJsYz9Sng7LDoBynlcFdYtVQ1KiZ1Uj0DFqDn/AgkiQETql3IMUstAT0Ali1UQrQAyqcMQhiKUivAMQOQHtDqFYiWvLtHS1i3Si+mngGcKqUZ0FJDpZKhB1NPlmQq70jhSrTJ0IOpdyN0nkJ3hixyvpgiQIHGUsSuvv0wjjpv+QAmWBGUkz6csL5s3dm5Fju0wgmUvTd9b7gNRCtet0ZHHS9DVTiGiqOt7SU1xIVsIzBwDZYWYBXoK8ohYIixLcBq+AW033t2E0Df2poEkNwW4OdZycp3bfymcs6ZfgvoYJHcNQfl112cQQqhXoAgs/IXFdqE+Zv0YXADiQ3gM6dGXda4j1lZNjgz/HFaB9g1qikbhrGasStGsVamlqt6BJpblPqqfagsv7D9dL2d6tRye2MpBFijGA3M1OePyuzjPvtCGfOAkV2yPE3+2s26E/91sWc/HfIfJ15/P39i4g+44HaTQ+qRtwAAAABJRU5ErkJggg==", "mipmap-mdpi/ic_launcher_round.png": "iVBORw0KGgoAAAANSUhEUgAAADAAAAAwCAMAAABg3Am1AAAAYFBMVEVlZWeCagWsjAMoIxJ7ZAZ+foALCg0AAAD+/v7ExMRSRAkVFBYKCg0KCg0KCg0JCQyrq6zp6ek2NjlnZ2kKCgsxKQslJSi1tbYJCQyXl5jX19hsWQaFhYe/v8BHOwlKSkzfBJdTAAAAIHRSTlP////////+Af////+FsM5r/////07///8y//////////VnjwAAAAHjSURBVHjapZbbmqsgDIVpOzsNAh7qsdrR93/LSaAqUqfF2evCD4QfFgGD4vqiShuTAqTG6Oq1VQT1zMBGJnsLaNiR/hXY7R4iK9Cl8KvS7hWo4K26EMjgg6ot8LE/QOYDHUSo8wCI0gqkcUA6AxoipZ8ARMsBOh7QFnBleQdQBSJKQbWeCn3pWtrcn0LMW4AS4IaFlFxQtlDYBoFYepshrsYHaBqJioAWIMeG3jc0ly24004A+ACrYIDVW6soBH6vnkQFgaUChbWEODlDrMVUJTQElvjBlv6xLTsELWcxpYV5sWRnaNlMyYa4seS6W4SYj0X+oODwaDlP31K/huLKwbatc2hTsT1HIlf8ZFC2TUnd7+X2PIlN9YF44/Gctds3KsVWN0N6ZdXiDLg17gKrpabHBeC17ALeGqYC+6nFcro4S7R/u8CS6SQ+Jd9ZMsvGQfMgSbw/Jh8At3NLqLTY5qOysGHtn0Hr3UFHvK9H48D35g7fNUjXUCc1PZPRFseg0awfECRO42k41ZCchgTq0zgMz9dq/YCuAXA+DwBf57OC+qsOgb0kMF7YDAngQtPsJIHDaSYmE6/5+E+p8ngyPp7uY5ZRHbyysvBS7A5eiu9jle5f7NknO//96/CHn5OI358fk0BGD4z9W3QAAAAASUVORK5CYII=", "mipmap-mdpi/ic_launcher_foreground.png": "iVBORw0KGgoAAAANSUhEUgAAAGwAAABsCAMAAAC4uKf/AAAAYFBMVEUAAAD/////////////////////////0AD/////////zwD/0QD/1QD/0AD/0AD/0AD/zwD/0AD/zAD/0AD/zwD/zwD/zwD/zwD//wD/zwD/4wAAAAAAAAAAAAAAAAAAAADadoTgAAAAIHRSTlMA/YYNscpK/XExQDATjq3TzE0Gbi5tkOkCtQkAAAAAAF0TL6UAAAJPSURBVHja7VfbduMgDDQIMDi+JOl19/8/dEGALex0t8V295wezUOigKtBowHcpmEwGAwGg8FgMBgMBuO/wEEKwCDm334qDUD5F+BquaQQMZcRGWaZitAFmxNCVZL5XLZMndlgGRCEDTRZTy2ZWuemZKqQomSvJNOhRTYvPJDJMKJocrdhryXLHLYILCFDEUWtkIWM0kPTylQYCbmpiNLVCvmoZ3rTM0tFBKxVHWUQmaeyP4CIqFKx5iAy4crKYL3zKh25MQhKZReDyKUyV3BVCLklg6RjIkPpbOFEUevIjRulSmmAVIi6yrmbeRSO6Bnacd5nJkoG5SlpKPUnobMaduUPnHLZFzp2jJ736utdc8rG1YLUEUrCdsrhcmxx02jldt1tdpYJrMywDi87WD2xDyBJF0S57WTsn/l6nz7gChbR1GzE4zpOyeWJfVxxFz0i83s6uUGSM3lPu1JiQma21juGbH4D+QYyPGGVLHuWdoI5lgyt4TsjH/cMjiSL1rBFqrPIUl6vWPoKwp0loxQbwGkGsRsufZ4bl1NQxystHH9/IZuX5PYKqv+9z1avRTt2Nj2IoVyHLf77IO93tWeWIVdModJyxcw3jznosvmh6Lvu8o7R3Ud9Gr34+ASysW3bt+cQDT5qMbpPIZxOIHtqfl+fkGxo7uMQotvVV9i3+2t7aynGZnztbtMNyX513YS0L2P4nIbi0QO4UcbhnmWc+liZ/3hvj+/a+JKj16G5tVhZP109TujZbMCm99Hz5VQ3MhgMBoPBYDAYDAbjx+APBKsQRgJzpMwAAAAASUVORK5CYII=", "mipmap-hdpi/ic_launcher.png": "iVBORw0KGgoAAAANSUhEUgAAAEgAAABICAMAAABiM0N1AAAAYFBMVEUJCQwrJg+zkgPXrwFWVlhiUgiJcAYKCg31yAC/v8AHBw6fn6ALCw7+/v4AAACGhoi4uLgVFBYnJylHOwrDw8RISEqXl5nCngN4eHlkZGYKCg2oqKnq6uvU1NQJCQ01NTfmwFY8AAAAIHRSTlNY////////s///JP/+/wH//////////////9H///+N/+KgiecAAAKqSURBVHja1ZgNk6ogFIbxc2sX4kMxtZT//y8vB1DRSi25M7vvNBOEPHBejqSgyyTUty3erbbtkd95LPX4A/UPIIQ/FJqDvvDH+vJBLT6gdgId4jgSOhbXFB064PPMcf3BAQSgPgSo1yAcRBeEwoAQ6sOAetSGAbXhQDiQfi9IVJSbgmQliNV8aLD1SvjdFGtegCpCalO4E6cuGhqc5NQr0lelz0E3Qih887EfYaaBjfX7NCf48c43QRWlFC7lrg/TdZjYGE1jwLdNkHDfyoFq900HP3Vg4EB6dEbQJrpFcCsedS88gsBqrEYXN0FjSPNVE1DWCbEI7hnIJA744EBdWXrenr2hvIV8ZTaOXMGaTcfhG+KLbYNq57ZbtdIND4GV1Ormp8SaR523/AA4WyAZ4/ErSxD2QNI11ENIyvCmu0wMK+KBUpd/0NEZmQ4Nwt10Z445myV0Q7rljLAYsktJ2UgpLZZLmUojhRXmupfwLjW11/uRKMdRpRdoBbdGbYMUezY2BZk2bS6e9bX1n03GrIFS0+sRdG9gKvtBNVmAKt/a/aBhCgdBHO7QTj4JzeTCbhDsMYRx9cyj8xsgs1ylziJIainFDPSzH6TIQtSAmEvH/SC6BLEPzRYLDvj7CsTcRiJX/7LV9vKPStdA3G2yNj29KKTdb/37pll9iEhvw5R5Vfl/OfXNbJI/5SDK/8BjzYOiorCPI7goioff3gDFyTWJoZCdrkli+ufJVRc3QXq4SRGOM8xPBqRxuqJ1AlxSzK97BOVXTzGO4zw2o2dJHhuEA82uu/Lt0OI84w5kY9SMoshO/E2P8mHWRY55HNkg9VSzv/N4/PveRYK9ZgV78Qv2Khru5TjY63q4A4RgRxrhDlku38dA3//hICrc0dinh3XoyanfwePDf+kaBOzqBcsNAAAAAElFTkSuQmCC", "mipmap-hdpi/ic_launcher_round.png": "iVBORw0KGgoAAAANSUhEUgAAAEgAAABICAMAAABiM0N1AAAAYFBMVEWkpKUvLB1kUwfNqALX19iQdgWrjAM+PkFHOwlfX2HvwwC/v8ALCw4AAAD+/v7Dw8QUExMKCg0JCQwKCg0lJSioqKkHBwyGhohISEoKCgzaswIKCgzm5uZ3d3lTU1VnZ2lnulSjAAAAIHRSTlP////////////////+AP///9JMrv//L///i/9u/////+o6ebQAAALrSURBVHjatZjZgqMgEEWLRNPpHgYV3Bg1/v9fNosLCO7MfQhi8FhVFAjA3y3RhjOWYZwxxhu62RRW/ym5INjKeHkWRBleEaMnQDTDG8roQVC5iVlDOaCS4QNi5R6I44NqtkEMHxbbAO1Hx4rUKojik6J+UINPq/GBKL4g6oJKfEmlA8qugbIliOGLYjaI48viJojiG6IGKLsDymbQLYMGk+C2QYNJcN8gbRKYBvXwJYsPJEJQpepmJStJ0c/P9e23axKYY6wlhSyAaEWSlA4VAmMrJCq5M+bAzEWiQQkhwoaWkE5UckJaUTMejkzqlJUChF1QqwkwFx0htW5UKft6myRB1AMiVVUJBysNSkRN3EOTY7XjXClA3Aeaw5KPlVbFPo2kNcK+ZDFOwEyiJUgaMYLaj+GYVGf3G5jz0ByjWqhQkRCgou5HX77ILMu5Ehq8Emxcq7fqYFfaF+lYorVwrvGDRtVTryWKWg0tphsGiLugMSFJpBNy6LxIZqwO+dCbZrTBnBqtISKGhYpCBar4JB/5U0+NzWuRkuAd+XlRjBdDSP50GBXSlw6QdwbwglA75nE3havFohdT6T74QZ6bMnGJmzYgQekcblseUE8s0JQuOyDHtaHPJlAvkzPfAzkxSiXnu3dcS3dB9pcxT1QangcxsD+NkTGWSJsfd41bQ0RNNobq48G2x5rIG51+wrAoSSp/r7W6DSxA3uXMx0hIG4RXpxHv1zEd35dH84tRVJnhLxYT252FiD3V0hCg0v4c2XrHsRroj/ihSjReeLT4QNp6Ph5PNJRDXV94l21grSEe/2aJB98mCL3k9WtuEFurCLBXNeks8ZB27ef185Z/PRFCT7PBchGxFu54aCosUS9H8UBeXdYEW2iFW/pdX2XPK224s38wdxGBF+zhthDhNjXhtlnBNn7htqLhNsent+vl/z9AOJOZfPeQJTvv1sqxDw1z7BPwICrg0VjAw7oRJs8P1fEhb2i52fQXKskGDrP48bsAAAAASUVORK5CYII=", "mipmap-hdpi/ic_launcher_foreground.png": "iVBORw0KGgoAAAANSUhEUgAAAKIAAACiCAMAAAD1LOYpAAAAYFBMVEUAAAD/////////////0AD/////////////////////zwD/zwD/0QD/1QD/0AD/0AD//wD/0AD/0AD/zwD/0gD/zwD/zwD/zwD/zAD/zgAAAAAAAAAAAAAAAAAAAAAAAAC4qJR3AAAAIHRSTlMA/shH/QuMdq4tgMRKFJJwAbTLRTHrs3MFKgAAAAAAAHpYGZ0AAANfSURBVHja7ZnrdqMgFEbDHaIxNbd23v9FxxhQ0GPsTEWdNd/+kS6C0R0OBzjp4QAAAAAAAAAAAAAAAAAAAAAAAAAA8H/jtBVRy/KANS6+Tpmuy2qhyHtpZl0GQ9YgklaPjkxs2kWpmKmOn9He1iatCN47DnqYob9t/JFVFJnu4jzsYUMVxQcfWUmxExkraupOOUJNKFrR8nqkSBRfPaKdl5wKc45QU4pdfkYNFQ+QGkc6hDlDqH+g6MZh5jlCPRdoMxnoZBR9mJ3IEOq5dBFTi04yF32YTVg+9ZqKblJRjMJs+8x3KyqGmKl3a44PczsJ9OKhnlPsVNj03hhnc4asnlVktKJLTg8Ebo1FR5noWf06Y4aRdJThgqF+o+hHTgyXwkHSUmFeNNTvFBU5iiFzRBJmHjNO+YUVufbwaIWOdUV8wnDEucfRZ6Fc6WKJPU/3PT7MYnj8XjDUs4qK2qP5IHk0fXZ0qyiaJHVUEkkTxmucvW7B2SgSDzG9y/FojfTfRQUXR3/1pdYdw3m0U5goL9NCr6kN4/KuK/aa9wUdHr14FROHaXBz5USKv8C5/oqcPmTs9dSJOto7nm/bfuXR6xmab+3B2l9o+iLbrSSo9HhrsIxcLm2/3PAld5M5Q8u+p2j84K6u2M+6GcVntm6i6Ohjv6V/INlCUbC9Kxq2c8WQysxwUjHadNQ2ilEq89l0UVsodqnsDt9QdBsourgm2qVil8rtGaF9nolOCzsItGGTmE7RhopGm/XTRbE3qF0sOv+AInlMiH8u2YGisuNC3S/T7g8U43tYk/UUzv9yAyTr7z0rMpV7ao4KgwlFMzmbcy/kfPRbu6K3JEXX37mrLScGJacS5L9Oo7eHVaxYq9YCYCdURVHUVRman8Wzff4I7V9V3V5w2s7wQ764+vbl1ax883b3/ffThoqP5uUm607xJRYGVX5+NX9OlSyzq5zOR4LbS/Hwdb/Eis2rj3QlX6NXyjN5gyXFz5KiGTtZHI/VQx79dYVsHvyQwbhXrMgbyPXm4uWUzMX7rVO8hVHccC5ertdbnwsXeS0LWZ+6wa+vDWW9wlycVqyTdiHb5HiEKRwyuvjYbtU5p8NzbQNadm+eymeanMsNDQEAAAAAAAAAAAAAAAAAAAAAAACQj9/kER9Ec2+0hgAAAABJRU5ErkJggg==", "mipmap-xhdpi/ic_launcher.png": "iVBORw0KGgoAAAANSUhEUgAAAGAAAABgCAMAAADVRocKAAAAYFBMVEVlZWfNpwIJCQyqiwSnp6guKA4KCg1gUAgICAyQdgU9PUDxxAB+foC/v8ALCw7+/v4AAABHOwrExMVISEoVFBX/0ACGhoi2trfm5uZoaGrV1dY3NzoKCg0KCg0pKSyXl5gygDzeAAAAIHRSTlP//2D///+N/zb///////7/AP//////////////zq7//7b1Vn8AAAOXSURBVHja7ZrbuqIgFIARTa32xh2S4pH3f8tBDgpojZQ0F7PXRZ8i8LOOmAp+HMnh0KMXpR9g7s4HrDOYorclhQ8BsEeHSA83AfmADpMhXwMgOlSgCxjQwTJYgLxHh0ufG4ABBZBhAaQoiKQaAFEggQqAgokEpOEAqQAgFFIFEFKByQsgTIguoQqCWojbCMCwAAjSsIAUDGEBA+jDAnqAAssvwAdQJqxThwTUWMg3MzqMlWzEdVWuJiJsHv0IQIui1q3FInjUHRKjNSHORDVvHJ8CymkcWU9V0HFZgcG152k22hxAZwBqc6pZL6uxsLw3yrYvHwCuJsFGqzCNaG3d5WJF7TwAlfSdMWxZt/CROYtWq/UGCN0vfwGITpQV86hdACoisnBM1M6t2DFQSVpjMV5OZptObuaRX8I5CF3ECog/QAdMsR2mnexTlmVtLscHQMkKYCRaa3cuSq8wlXEKzDCtzdxAqHLm18vZGUVygZUVRa3pgkuxEuYHwCuATFtZQEi7BlhGegxISiHMNhGYC48MF6YiCJkKmUbydTJYimGlB1lGZ46RdgGapZpK7cl0SLWHrbARNqNbgGkQ3tgPFm/UywouKhOAbSDz0r4dje9ebF7gyJK5e0PlNlHR2t16GlqPu/ZkYtVeUppCrA5kfGXTB1bxBcWqegAdSfzg2x/AbPclDqCVCQJ0KnaeAIKdiokdQC3nbXT4ln6AkRbPAXX3FqBc13zsbvPvAJoiLIDJ8rAGMBWj41sAIssEFtXggQ/YG4Cx1RvWE4AsGC8BLnS+Q3sCoC9roPKV6luT6Sbluzo5AFy+ChiLTakOi6JmG1AfBiB0EwCOy4MTqGYRa58Oyj2JZkQA21muqVcmm9LtA9RWV7YGJNoy+DVASc3dtmuNmzmnA7Bdl+z+Gzs+ObOarO10/P2nfzQgi6IoztRJzE/OJ30lNi+9DIivfJr7WebhnR9fr/JOK5tO+KXMA0BurhC+aLFyBcjUD5ezbOMauYNODwHx3ZWMz327ZVGsAbfb+X5S5pKA9aA78dJgGnHNFGCSGNkADw02fRAtIyYNYuUP7oPzbdIne9PJytRSw/uNNygnkzji6kQxOTwPTv9bJgd/MBv80XJgQBr+8X7wFxQ/Qb3cc0BQG8FPvOYKqQKUrxr7cB6QgDwUINeve2EwA33qhXUQN/Qf/Wjg+Nfu6caHGweaqc//xacnH/h4RjGO/fznDyqrCfVZeJZAAAAAAElFTkSuQmCC", "mipmap-xhdpi/ic_launcher_round.png": "iVBORw0KGgoAAAANSUhEUgAAAGAAAABgCAMAAADVRocKAAAAYFBMVEVcXF7d3d6ujgSmpqfWrgH7zQBtWggoIw6RdwVGOgo9PUB+foC/v8AKCg0AAAD+/v7Dw8QKCg0XFxZnZ2mDg4UICAwJCQyEbAcnJyrBnQMKCg02NjgKCgyUlJYJCQ23t7hWy/TrAAAAIHRSTlP//////////////////gD//87///8wS////6v/Zv+K//LPQikAAAQXSURBVHjavZrpgqMgDIDj1WN22QoVapXq+7/lCngAoqLFyZ9hsOaThIQT/vkJZbzCGKNOuj8VZ9TzRfD4DWukYltww0IAuFP5COHfAWiDNqWhhwG0Ql5S0UMAhpG3YLYbQHeolwi6D9Cg3dLsAOz9/LVGuAAcHRTuB6jQYak8ABR9JXQLwBAKS4DA+meOgDDu1YUtAxhCwQkQzr9uP8AJ+g2CBsDhANgFqFBAqeYAjoIKnwFQYLEBVWhAZQIoCi7MAODwAKwDODpBuAbAZwDwBGDoFGEjQG9AnRRElZ5tLqRNnsMzUDV5AsTQVEftdakJYDcgejyUwvoxSts/m2qiUnuFdO/8XUpJYMdA9/ZHNWBS9yhkTanV6Ao/ouK5EAtgB7EBkAYRr4+AaKipxzd+FLJ0hzPYLjYAUksxvF0OHwpdAXQDCcndbgY7S+wGCAO1kV5j2AjsNOf0QTTzwWgRkP/UC0YSAOYByIkN+OgGeqpm5i4bgT3PdQJUlQZIiN6DBgHHjBjsNGEAPoUQ8ZGkB7RFoXdKeBhSz2MN7JFm7mRZ+pmcDJO9hx5k+spwAlA/QK31os9o72SIDCEC9mcWzMDXALkRaQNAfnfRGyga01LpMhKHBvk4GYw4kKo6xbnpWMFLbC+DPRi7kl2fi8QzGOAi3UWWwnwOqGaAHztd520xBlUyfO8zEbao29bI22XbljPA6mAG01gw8oR030B62gR1D2urgKfmNSNPdJaCvlNGziSkAVYefpZD6iMfdvYgrr5pGGHxCWkfi4C8lsmHKEBxCFD2QaoD9E7+LaAeksBJAGWQwgL03fa5C4CXus8jqusFH5T+AHc3LfqZSRCAY96uuk+k0pz48ykPm6iCZsH+hiSHndwAdxvoYcXVUQAH6oiwMedYJloARFqKmg84a4uz2i8OJnk6hsy1tQHRBhSwJj49ABmAwjXor23PFdE0gCRRYRoyUulaG/fz0jVtOWn1MU28/p0JkHNTfJ5+LAGbS8z4/Y4vsnTpSi/VF+/xVF5baML2LgLJbq84k6ri9HVLFSuNX2N5bT8B5tsIl5chV5J1K7zsLgE3hF6xKF0l8RJbPybOJZTVj25vQzpA+k4zZaz0/VZf3QPS2PhtfJ2tY2F7HS5MdLn2gFeaElV5ud/vokUbK3GPhTjJxobfboikL2XINMuy+Oq3ED99K+GcaGa/uZ1zxoYUNbfUmtD6m9/eFAztZzrfmG3OMJCxtRxwZ7Ny777jwD3017f3gxHoyUcsfO2QiIfWH/6Yi20d1LGA9ncfNdIveqvjvBTCnPXa8btx3MvCmH/twLr6Kj34HLmzk4/c914a4IeuPTDfaw/s+MUND0R1/OJGfzlkxVS42bxD43N5hnJnQyruc0PHB/DV9Z//J3Dv3DYhvRQAAAAASUVORK5CYII=", "mipmap-xhdpi/ic_launcher_foreground.png": "iVBORw0KGgoAAAANSUhEUgAAANgAAADYCAMAAAC+/t3fAAAAYFBMVEUAAAD/////0AD/////zwD/////////////////////////zwD/1QD/zwD/0AD/0QD/zwD/0AD/0AD/0AD/0AD/zwD/zwD/zQD/zgD//wD/4wAAAAAAAAAAAAAAAAAAAADAHk5+AAAAIHRSTlMA/v7HQRBIiC9urYQR8nQvxE6Or85qrA01AgkAAAAAAG6eWFQAAASsSURBVHja7Ztre6MgEEajlGuiubXp5f//0I2JURAYTLtF7POeT7suMZzMOIPobjYAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAB8Ey604O4hpaWFUOFPWUO0Sn2LSg/5z6iqw/lWWU0xE/ON8IYwauLcXEdInlXM3Gduz6IKINxPscAQ+cyX/D79701Go0MHPjUNWuw7RPjXySFWJcWcbOXhIZGYjaN5iWKMpyI2uVQniZg7GWeLOYkUGRKcuI4m9DJi7FHLTSDRHoceEFeZm7Z8eTHpmXqTZd7sOZWIeZNxhhj3x3iqMlb3NFldSxPzIvZobCrc/7vT0QVmCTEl/SxyxDjn2j+N28nNkJKsuKoo01WRRRORj0VElyam0mI6lojCPq8qV4zPDBhzgi2zJuN8MbuWz1t4aPeTeZPxCTGZEBOxRJy59FpMzJp5ai15CxCLnojxssQMGTGRaM2Z2/SMBj10sirYoHV4HagqClWEmLcUdFceJrQOJBIxTzLOEnvU7bBYsNrJikYWIaaoVAy23iER2ZRcyRgVM2JATnNtugiW0wTjLBoYmSkZn6mKMibmeRCzJ5wXE1PR+zHl1nxF5ZvKk4xPiGniRlM760BDtiuZ5W56vhgjdyONfSJDr3ZZDjHmfUekszrb3Cy2f2zs+ClyW/2Xlx9izt69t2AKfErZxcLQE9c59nWUNHLy02rjth6pFU9/Shk2PncQxlAb2ol/Bt9Cs4r52aRMpLTcoyWu/2yGUHIZPMeicBPeKGTkrQh327LJ/5Al6cXCywNOLNjHViGcriAL8lKxLWlFi0mnkPP8z1hm9YBQj02I6ZAYK6dsVN8RE6WLcVOlxbzbrHvxK1nMvaePiBk61iWKKVb9STGR2LVeq5iu/qQYt9b1ghRjMvzCUZliVjlknD9T7mXRYlY5NHzzlNiw4ViimDXlbqH+nJgoV0xMNm2eE1PFiunpr/9HUtEqh5Ot6P5vRlNiqtTikXqCMFY+5e1/C2FtiBQmJqo58PU1aDlLTK1P7M9GbMNmeLE1rhVV2qx/S/s7Yt5dqdH5XltUYko/p77wqR+s7p95LzrDyvH/3bYs9QoLKRbZfpM/FVtwE5XcMNW0mCo4Yn1z8yZgyHlNtrjlku8cxc3YtXQE77KJ/8fSPbMYHxF2DyWSDxEBAAAUwvvbtqM9floHj/2xnTN037b3w/s1iB3rntfRYtf0x5qXceDn+TGybtoViL0M072MYqPCaNvWFvtVROyWZue6scW6me+2tsHlGr9bun691fXb8hPfvcT5uEWseQjuJmKbr7o+Did6rU/WH98Tp/19mppgO0Rs81Y3n1OxvS12qIcr61xvydOecoi9UjNob9dYV+ouTX2wU/F0PXaqrShOxMjT5klUImf2TvHYB4pHuwml4qXe7hKnLaF4NIcrl5PVs96vxf9wcL2uNq9fQzdoV1MV3YJzC9+xcfrYtRY2t77dXV8f5Yu9WGXeiliXTvuDfY1tVtagd6ejf7C9z/z97JSBj9O5y9pzu4olFQAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAADAg3/TKC2plVVMEAAAAABJRU5ErkJggg==", "mipmap-xxhdpi/ic_launcher.png": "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", "mipmap-xxhdpi/ic_launcher_round.png": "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", "mipmap-xxhdpi/ic_launcher_foreground.png": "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", "mipmap-xxxhdpi/ic_launcher.png": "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", "mipmap-xxxhdpi/ic_launcher_round.png": "iVBORw0KGgoAAAANSUhEUgAAAMAAAADACAMAAABlApw1AAAAYFBMVEVlZWegoKEsJg+HbgZlVAjWrgH2yACujgQ+PkF+foC/v8AKCg0AAAD+/v7/0ADDw8RISEonJyoKCg22trdHOwqGhogJCQwKCg0KCg0ICAsJCQ0WFRVnZ2nV1dXn5+c1NTfc1D7CAAAAIHRSTlP///////////////4A///////S////Ta2LMHD//////2e48LkAAAiQSURBVHja5Z1pe6sqEIDHNE17Lse61X37///ymjQLKjADYgI986VPrU3mhdkABfi7g9RFU1VlmaYpm2T6UZZV1RT1Ht8FVj9tUry8KC2TtJxAHAUoKqXqM4yqcAxAQ3nbEBYAipIZSlm8HsBce0sMmwDqilmQqn4RQJMyS5I2LwBomFVpngxQMevSPBFgB/UvzvAkgJ3UN0TQBihStqOkxd4AJdtZyl0BGvYEaXYD2Nd6DO0IHLIeIzsiA9Qpe6KktW2Ahj1ZGrsAJXu6lBYBnms+emYELpqPjhnBS0sHC6UFDpCyF0q5HeCl+k+OsBGgZi+XeguAA/pjBEqAgjkhhSmAI/qrCcBx+0EJwAf9VX4AXuivIABH4z85H4Af+ssJwBP9pVUFuFa/6VZ24HQCIARTIQBzVKgApasAJQ2gYc5KQwGomcNSEwBSlwFSHKBkTkuJARTMcSkQgNR1gFQN0DDnpVECMA9EBVD6AFDKAQrmhRRSgNQPgFQG0DBPpJEAMG9EDFD5A9AIARjzsQvAPw+YdwF42QFcFwDaAWOQBfH8UptnEScBxO36/7qAvyfLIUF0giAf9bsAsBwQh2fp+EvJEK6kW/5fvr4nUyIEwo9BcwFgSTi6fPeA6BaG0Vy7VnSPSr/u5w5yHxQLAGkSvrZ2u2yrlQwzM/oU3hOC7GuS6w29bhcANhC+fjDfvplYuWxteWtJlB09Sa45PAYsidEBZs0rA4gkDvy4g2pE1QwgtQEQEQDCWBjpuBv6VsuGAJtKkQNk+VWCW1RaAwz3e3qVF/Q8YqBlQ4CVQXKAbuWB4wqgX7m+SL2c0EkyGwIsC1MAbi7YqQBAGmZGZTxDsjFgIzESwLBqOilAJjegu5kFGqkAsKEwAaC9mUCrABh7WZgM7g0/6hlReQdgRgD9rc65d70gCv3c0Q+9NJXFnNa5nhHdAGozgJX8IYTRlWrtwNuNnhHVV4DGEkBMAAC5Ac38GaglKWCzQRoAgjCqLDeWBsRH1OFAdALAhjI6AD0GMCQyAwqXDpURnQCwFQ0dAC7ECAGCVmZAeqU37wSAzUZoAYRqgE5Rw9EL17kTADYfJwfI47t00fK2Wx64/DmQVJqHQQWQkZwAsNE8KROvi4lZImt7caWZhUoBihMANqNLBMgXTjDPxImw0uxCRBKCE9gCCBaNtiglOkGrJpj+stHPrBwCbEaRBpAsc9myFsrWrXq7FMVLAbIRVRNAaQrQP2Z97pVOKwO4B/xoZUCjYoQ5ol4M2KKAVhgN5NVovMgVibKV/yMaUToBMIsAiWI8kM9vCpQqJlQjsgugHJGx+agYiTQdsSz9C9i6WL8ar0vzf7YeJmaCVp0BSFs4o2WzGrBZ9WDd0R2leBnW+nV8nQmIjV8nYDEvbgBbl0nOObYf0RJsOXMLZwWydjX7MIzcL5Fi5DUOpDgK+NJwAqtmOHT5TCAWmHK8nlCP/+QJ97lq9doO8JFlCVvWtpNR+A3tGIvkrvrhc0aWfLbmKmwBGCPxXKy0Rv4xxDaYGdzFRIPWHMB4cTvWr/Ev495gHl0yrenEdSYzBpAGasUg6xJTFnFZc1nAGkAgrRhVAPEjAYzz5GAOYPRvbSYveTOkwJ9n4K0AzAjgEIVGABlzA2AcQhygj5YSdK0bALF61JQhsyIvB+hCvwHy0DGA1DB8OgKgmQe48DOAGiCbF3v7AejUQtxDEtEBtMJosBOAVjHHhZ+p0NcDeFT2rwOA+Sw06JUS+V4AlUH4AaYAyJ4KUFEBuOpn+GQGALAXAO1p3ZarfrqfAdYffgI9jkc1QLSTExdAeuMk6UNcOnktFOwWRmsgPewXhRQZX5DI/pIAYpL+VzN/OgAhFXc0gPz5ACk+vU5biuB0fipAiS9wYDMNq6cIzADks0jqmUV8ienqBcFqgNXPV6iz25ybGYBgFomCcF5iMn1zD6yW0+p1f3kUxZdZXwdAWekmLHRjsTWTFHNEgBbNK2ofxh81wEJTICn6RnVSHObrCEJpCT58BjB9dykTK5ogKxcwL05zwoqhwgXwx21U8/dBJnpgPsmzQDWzHwfT37ksGfwXCSSgPK1yfV7Ik7evhC5wAah8Bbg9clb4ClBTHrt0WUgPvjruAvijxw5LQXr4mybHt7Mcjy16kbHv23UbFoQ/fk9LCV9Xeece9zyILrL240t43WBCgvYCBG3O9KHUo7m/RRfZQ//p+uYYRHgFhQpwbs32+PV15AEuF9/4i9OdHz8NP79uMpqkvQSkA8DY+9fbEkBycZLTJoCK+BrWstvX8sYBnAS6tryiUx/d7WkCe1d98OmIWxD+ItzPN6nk48cwzpHl4+t04AEu4eadv7gAOCk/+YhbEP4q4qUNv1XS8k78xgROzCmyADioPviAJgHKy6A6Uej0zrfZt6ghD49f2y0+kNJfx9VyYjYHmC5OVnL6npnj+/HSvseZvZkUohZfiFYAsONppuj3iWbjlCxs8ZX0d0FOaq8XD+98Ipt+PQnszbQDftOmAD4NzKrfuTGGP11Q/dbNYfzfnsf7DZL836LKBz9ufvc2bf5vlOf9VoX+bxbp/3ad3m+Y6v+Wtc66QUre9bj2xQGkG2c3njiAfOvy0g8HUGweX3qi/+/dvt+xyjr9B4+wcKowrf/NY1z8P0jHEYINRxn5f5jU6wnQc+0cP1ANPY6McqRd6bL+pEMFXzZZRDntl3SsY+Fg+Py3Dtb8BUeb+n+4rP/H+z7zgOX67z4A3h9x/QsOGd/dmbWsxwxgVztq9LUxANittqhMdDEC2KUXGjNNDAGsIzSmehgDTAjW3DktzLXYADBFJCvOUNVbdNgEcM7OGxmqYqMCWwHODMbJrSy2f7sFgEs/aPtDWhVWvtoOgCaELeXtAlwgGowirZrC6lfaBbhjlOkknNqTlFVT7/Bl/wPIbZN/P7Ls7gAAAABJRU5ErkJggg==", "mipmap-xxxhdpi/ic_launcher_foreground.png": "iVBORw0KGgoAAAANSUhEUgAAAbAAAAGwCAMAAAD/kMAYAAAAYFBMVEUAAAD/////0AD/////////zwD/////////////////////zwD/0QD/zwD/zwD/0AD/1gD/0AD/0AD/0AD/zwD/zgD//wD/0AD/zQD/zwD/4wAAAAAAAAAAAAAAAAAAAABOuzVVAAAAIHRSTlMA/v7Hh0BHMAyscsQr8IOwD1SRbm8pAs0KsQkAAAAAAKT9Cb8AAAmYSURBVHja7d3rYqI6FIZhLSlJUKzWHuf+L3SP2t2q5HxwSnyff7vDpjafWSwC4mIBAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAACAuegHrQfp2UgOQndmWgvv/372u+x7Eb3K/Et0p0XfeFxKL4+Ec7DE0kcEDLbsfHvphvS/5HvvTUc2/AyW4+/0DnRQZDJkL13qcKuffciG59dZFDokVSfPWHdhe9FphfFs713Dx6/zkZL+967HEPy7nFJmyEXRFs0GJkKGWwaPtGOWhhwHQ6eq/zU2WxS7kNGOGGnXeztiL9EDrq7KbacaDezyr7RspGOGul9kF9YDlVEpWi6K5QOzDnVcYDqnIDbc21cITBcJLKooqgJz9H4Dsw11ZGBdTkFstyjWCEwXCSyipvWlWs07DcxSjGIDE1kFsdWiWCWwPr+tPwj9G3SZxqXZwCbvW9WHDZRnGzmklbS+5Pn3XQQ2OW3tkgKbNOdDXkFssyiWCex6qBMDu+r2RF5BbLMoFgrsaiE+YCpo//mvyCyITRbFUoEFbBIww1T09FBpHSuB/asZNimIXeNFcebHsMmVVSmjLtHRJd62S1SGk23RdlEscx7WBa1RxJ6H+Zd/r+vf4SqY6jIWJVnpqLrSMRiXndsuijdcS4wNzNsuSMvqoyhxi8g9BXar1XpTQTQcUdu6X6BGYP2iyAxTSQWx9aJYIzBVZIb1sQVxCMmSwEzXikscw3y9nbPuNVwUqzQdukBg6QXR1Y8QWMTF4qiSKDMKYtNFsU5g5uGp2SEWvafnDgPr8maYdzqI6FfUSlGsFJhpiqjcpsVREGt9wuJ+AjM1DcXu+VVdSmBtdIrVAuvTj2E1CmIzRTEhMPNHlANGZ2nZTexUkMtE8j4Ds9wmqn1th/WKcx9XFNUymSIwe+EMD2xa4oYKBbGRolgwMOV5N9sDmzYRjuLVLzP0BGbdTIYHNj0q2Q9japlFEZhtOaiPCGw6bUTYuyKaJjDbwSUqsGkOfYWC2EJR/B0l0VTpVIWC2EBRLBhYn9x0GA9jOqggdl6NFcVygfXL5LbefEFkCCiIAQWub6soJgQmjDpv1+C7Vdvf26uk86q27iy94VqiLzDl7e110tCrporiDVfrvR+G8PX2qVeRm7qJqlZg2ve7dEjx6vMLYmtFsVZgahE/wzy3xYvk61uqS436bgITi5TApsWrd0ywiIslsp0pVicw45s/5OOVgz14mTNLRDNXxoICEyXyCvlA3+S9YQ8s7oL/dVGcb2A65E07RAZmGY4u4Hcpaz+nsoZctlISg55I2peYX1dvjj5oZKUt7+jOfGjkJkUZdGky5i4l+yOWZVBFE7aBHbLugLr4G+Z8Ihb0GPTw214613cFiKCKpm1bdVnHINnKXcA6pO0KLIq+rwkQQQuw2rLVzySRWcVk7jconr5QQbsHQflbex3wfR6nj6/7Hkw/WF7R14sQiT2eFMuQ3z4DSkoVslVvJcPHMGhT2Ztf0eElZIy3OrzUBQAUPeqJbtnp0Cu3vY44K9DDZcVTQk9/mPY67tZ3/xF09FaxC5GdNHSnneHIo4aY13HH06uLOn1N+GSQNJ1NSMdZXUdigUsj/hXzIT6vn/FXrrUN2eJHzsvrIxdRs272HFyrvbqxj6VUX8hK+7B/1OVP7VrubfTBKZWWsUJXUYekwLQpE+16KwxkY2r4uugPXBUMrHMFxkHM3R5WDmwgsNLtYd3AFIEVbw9rBiYWBFa8PawZmCKwYqtRNwjsbKGJwMq1h0mB+T/MdXkRlMDKtYdJgcWuqxNYufaQwGbWHhLYzNpDAptZe0hgM2sPCWxm7SGBzaw9JLCZtIddnxHYYLsPVRFYpfZQK1lnacp45xOB5baHInagItYSewIr3h72i4qBGe7LILC89lAuqgY2vbuQwHLaw6+bb+sFNi2KBJbTHqpF7cAGAivZHi6qByYIrGR7SGAzaw/rB8YxrGh7WD8wusSi7WH1wHrOw4q0h9ePjL0cxYt/Giaf+B4yjmAEtihZv0I+Pxmzy561xFhiWURvD0wLC8uzGAgsvh4mkNbAuB5Wsp8vldfFyBLY759gF1OMwH77EewqFwKrRpcLbCCwec0wSuJcTsKmS0wENoMuUdAlzmuKKQKbU2KXa1O3CmwZ90nBRsiubD28ZWApdyA0kVnvc7U6ePkgWeWetf82sPl/w2xapL/y3vo7nmMtB3aXzxCbdWCCwOYVmL77wOIevycJ7F+viPRR8cY+N9T1XVmKkhioi4lAOeaIn3C9N1JOGu/yiel91DtW5AyX8/urEq643unTt6MeP352J7HOenNI9/yjq3dkEPWA/+979YXKmM7OLxpIuwPvrjrF6K/y6FK/Qsr7VR7BDSLPcQYAAAAAAAAANO/P/mn17Wmz29o2XG/OtnvePzr3ut5vPsN2i0iPD5fGvWXD1dWGT6/WfX58PkzsGOoyniZD+2mcDdvwDNYPJk9vDHadwB42oSmY69x2ZQzsYc9gFwvs+2hzGtq1LbD/N3sfT5PGuMfnU2ldnTn95JXRLhTY+NOCPNuCOAb28vOfoy3Z7eFfxstyuT0e1J4Z7eKBnXqLlT+wxevVf19ueF3+3t7//vCd0a4Q2N5ycJrkYJsz5h28HH76h+H+W23Wj0nWlsBeLKXueoYdp+KT5RA2Tn66O+12m/ZiH9s5/G0eUq3MgR3H+80f2Mdo6SddgT0nv9pmyulDup0psK1tdK5L4t52JuYKLOPVrhsJbCwa2Ho/OnuJ4z+8rd8+dk+j7UTMEdhrxqttpShmFxnDifPKtCbxGnoqXKckrmg67Csdj4ErHcZgaTpuvTQ1vgQuEL6/2uf81tjsrxnu8oFZYpiWxOcP84aPxmiOMbL8WyqwzZe943LYcc3qsNHXgWhcO5LdmNarVox2hZUOZ2CnLmO9cl5eeT9Gu9/9HIF2Gy6J/ZvAvg5vH0+uCybrsfVGb3aBLd5OU2b8iFh9GWk5ip3IfYacPowXRe10hm0O7O3FNL/Iq4xDAdsFJvt+1ubtRscFrvXnVVkcN1uGutSZ90vgWK53F235dr9zns+/bL7tmV0AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAC/x39bvXnOFTu0sgAAAABJRU5ErkJggg=="}'''

STAT_ICON = """<vector xmlns:android="http://schemas.android.com/apk/res/android"
    android:width="24dp"
    android:height="24dp"
    android:viewportWidth="24"
    android:viewportHeight="24">
    <path
        android:fillColor="#FFFFFFFF"
        android:pathData="M12,22c1.1,0 2,-0.9 2,-2h-4c0,1.1 0.89,2 2,2zM18,16v-5c0,-3.07 -1.64,-5.64 -4.5,-6.32V4c0,-0.83 -0.67,-1.5 -1.5,-1.5s-1.5,0.67 -1.5,1.5v0.68C7.63,5.36 6,7.92 6,11v5l-2,2v1h16v-1l-2,-2z" />
</vector>
"""

GRADLE_DEPS = """

dependencies {
    implementation "androidx.biometric:biometric:1.1.0"
    implementation "com.google.android.gms:play-services-auth:21.2.0"
}

android {
    lint {
        abortOnError false
        checkReleaseBuilds false
    }
}
"""

GRADLE_SIGNING = """

if (System.getenv("KS_FILE")) {
    android {
        signingConfigs {
            release {
                storeFile file(System.getenv("KS_FILE"))
                storePassword System.getenv("KS_PASS")
                keyAlias "ibra"
                keyPassword System.getenv("KS_PASS")
                storeType "pkcs12"
            }
        }
        buildTypes {
            release {
                signingConfig signingConfigs.release
            }
        }
    }
}
"""

def patch_native(root):
    jdir = os.path.join(root, "app", "src", "main", "java", "com", "ibra", "fill")
    if not os.path.isdir(jdir): die("java dir not found: " + jdir)
    for name, code in (("MainActivity.java", JAVA_MAIN), ("IbraBioPlugin.java", JAVA_BIO), ("IbraGoogleAuthPlugin.java", JAVA_GOOGLE), ("IbraSysPlugin.java", JAVA_SYS)):
        open(os.path.join(jdir, name), "w", encoding="utf-8").write(code)

    g = os.path.join(root, "app", "build.gradle")
    if not os.path.isfile(g): die("app/build.gradle not found")
    t = open(g, encoding="utf-8").read()
    run = os.environ.get("GITHUB_RUN_NUMBER", "1")
    run = run if run.isdigit() and int(run) > 0 else "1"
    t, n1 = re.subn(r"versionCode\s+\d+", "versionCode " + run, t, count=1)
    t, n2 = re.subn(r'versionName\s+"[^"]*"', 'versionName "1.' + run + '"', t, count=1)
    if n1 != 1 or n2 != 1: warn("versionCode/versionName not updated")
    if "androidx.biometric" not in t: t += GRADLE_DEPS
    if "KS_FILE" not in t: t += GRADLE_SIGNING
    open(g, "w", encoding="utf-8").write(t)

    res = os.path.join(root, "app", "src", "main", "res")
    icons = json.loads(ICONS_JSON)
    done = 0
    for rel, b64 in icons.items():
        folder = os.path.join(res, os.path.dirname(rel))
        if os.path.isdir(folder):
            open(os.path.join(res, rel), "wb").write(base64.b64decode(b64))
            done += 1
    bg = os.path.join(res, "values", "ic_launcher_background.xml")
    if os.path.isfile(bg):
        x = open(bg, encoding="utf-8").read()
        open(bg, "w", encoding="utf-8").write(re.sub(r'(<color name="ic_launcher_background">)[^<]*(</color>)', r"\g<1>#101720\g<2>", x))
    dr = os.path.join(res, "drawable")
    os.makedirs(dr, exist_ok=True)
    open(os.path.join(dr, "ic_stat_4filo.xml"), "w", encoding="utf-8").write(STAT_ICON)

    mf = os.path.join(root, "app", "src", "main", "AndroidManifest.xml")
    if os.path.isfile(mf):
        m = open(mf, encoding="utf-8").read()
        perms = [
            ("android.permission.POST_NOTIFICATIONS", ""),
            ("android.permission.USE_EXACT_ALARM", ""),
            ("android.permission.SCHEDULE_EXACT_ALARM", ' android:maxSdkVersion="32"'),
            ("android.permission.REQUEST_IGNORE_BATTERY_OPTIMIZATIONS", ""),
            ("android.permission.RECEIVE_BOOT_COMPLETED", ""),
        ]
        add = ""
        for name, extra in perms:
            if name not in m:
                add += '    <uses-permission android:name="' + name + '"' + extra + ' />\n'
        if add:
            m, n = re.subn(r"(<application\b)", lambda mo: add + "    " + mo.group(1), m, count=1)
            if n != 1: warn("could not add permissions")
            open(mf, "w", encoding="utf-8").write(m)
    else:
        warn("AndroidManifest.xml not found")
    print("native patched OK (version %s, icons %d/%d)" % (run, done, len(icons)))

if __name__ == "__main__":
    if len(sys.argv) < 2: die("usage: patch_app.py native PATH")
    if sys.argv[1] == "web": print("web patch no longer needed")
    elif sys.argv[1] == "native" and len(sys.argv) == 3: patch_native(sys.argv[2])
    else: die("usage: patch_app.py native PATH")
