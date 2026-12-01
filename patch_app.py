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

ICONS_JSON = r'''{"mipmap-mdpi/ic_launcher.png": "iVBORw0KGgoAAAANSUhEUgAAADAAAAAwCAMAAABg3Am1AAAAYFBMVEUPFiD/0AAAAAHEogdMRReOeA62lwn0xwEOFB03NRrluwItLRsPFh8PFiAPFiB/bREKFRgPFx8PFiAPFh8PFiBpXBOAbhGmiwsPFR4QFSAdIR4PFx8QECFDPxnXsAUAAACVYm45AAAAIHRSTlP+/wD//////yj////Xca//GO2Msdn///9TMP+eH///AEeFFRAAAAD/SURBVHja7ZbLkoMgEEUvggqIjmIS85r5/88cxDxIYqzuqSymUjkLZXGPSEvZIIvoul9hAdfXekpivLQeBA7tWdAOJJyeBA0yOgqOLrhR8GDgM7Rg0aLmCTUansCMvytKBvI4zOUNZjb/XYqAjONC3KDm8ibm6cKYL4tEGNSV/ZO82iRCvrjeKQ+yYGzMY51UaU3IY19VFaH+lzy+5qt095DqkqcJSZ4kmB9rbZFPSCFsuC1WSYkHytcKJt2V43KkLAhfGo+L/ieCGoYNZS99eN3/u+E3lB1P2CFjvVMTuuiR1RNjY++o8U7/7egQ8IRJOn89zQS2i8efbtVvT8FfxkEJlGvvdvoAAAAASUVORK5CYII=", "mipmap-mdpi/ic_launcher_round.png": "iVBORw0KGgoAAAANSUhEUgAAADAAAAAwCAMAAABg3Am1AAAAYFBMVEVvYBOnjAsPFiAAAAD/0ADIpAcSGB4oKhwPFiAPFiC6mwgEExcPFiAPFiD0xwEOFSAMFCANFh4PFh7luwMAACAPFR8PFh8PFh84NhqIcxAOFh4OFSBSShZjVxREPxlbUBYqDGrZAAAAIHRSTlP///4A///6/63P/xOFav9NFzSE/whvvM3//1Iv/////9N/4q4AAAFrSURBVHjalZbrkoMgDIXZKBELXqt1bbe77/+Wi1ZBuQnnhzMO+YQQPIRkpoamZ48SsXywvhmsYXJ+5SODk1jFQ4AAWyh8ABcIbgnuAl4leDV1NvCEkLAzgQohrOcZqOBS1RHoIEKdBjhEie8AL+OAadgAAZESH6CFaLUrIOIBsQAJEwC2EjBL8KZSSxkLetReDJIZ5/mvzqVWID/qcxJYRowa/NR5CICMNFb8jSrgZmXRkNMe/S7xGAIEOabwvcZDCGCktOKDKg+Aiqd1bSWNCtDx9/371LFLamIFFCr+ANSqbhrYl3SX2gbl0ij9cietcsDcEPUBLA1gqnCFlsxBPn2Fa+y9Dh8NngZw63gvOzfPC4Dz/LZScPxAF25GMo6Jv2iyCcT63uZ9JM6JtR+v3hprldq944BEu8dX4oXyNK6sq/jRvBQ7jFjP6dptp4BXtM5OYPRMgqO3dehd4X2wOanM5mQMNicR7c8/h6sfPmv3bBAAAAAASUVORK5CYII=", "mipmap-mdpi/ic_launcher_foreground.png": "iVBORw0KGgoAAAANSUhEUgAAAGwAAABsCAMAAAC4uKf/AAAAYFBMVEUAAAD/0AD/zwD/zwD/zwD/zwD/zgD/0QD/0AD/0AD/zwD/0QD/0AD/0AD/1AD//wD/zwAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAADU6YAZAAAAIHRSTlMA/sCHsHdFTGHI8zGHtwYENQAAAAAAAAAAAAAAAAAAABgSIO8AAADdSURBVHja7ddJDoMgAEBRUAEVWnv/09aJOhHTVCA1+W9h1M0PChiFAAAAAAAAuIO6mBh/wxVhr+stLWe1v1PJMBOvlSFmZL6YafPF5lbVDEe1ianY89C3uuI4stix+X1VnUgfW1rpY6tW8phdtYQqe58NwgxXNmZrmhuPLsN+6FvP6VK5nt2M7MBcfIa+JZovFrWLM66ksUMrYWz/DFPGAq1QrNQ7v6wF3Y7k5hs85pvhTEdd1EaeUsT+L2ZDW9E0P/2mlOZLfTb1iRFbuKanNz8Wmj8uAAAAAABwD2+cPgkYHuevuQAAAABJRU5ErkJggg==", "mipmap-hdpi/ic_launcher.png": "iVBORw0KGgoAAAANSUhEUgAAAEgAAABICAMAAABiM0N1AAAAYFBMVEUhJB0OFRwOFh+KdQ8PFh8PFiD/0AAAAADJpQc3NRpMRRcWHB70xgGliQsPFiBmWRMBExQPFiBBPhkPFiAPFR8OFh4PFCAPFSC2lwkPFx9cUhV6aRGZgQ3aswTrvwIAACAbb/QGAAAAIHRSTlP/JHP/u/7/AP////r//8//D4n/spJISWv/3v//////CDa9TLoAAAFTSURBVHja7djbtkMwEAZg7d6DiEqcd5Xd93/LkshyLs3MRS/8V1h8C4ksM443JM+iOxzOPcry0cWO2ZAZh8+TLaAr2IWXE+iZgnXS5wDJCBCJpIFwTi91UArIpBoqAZ2ygyQQRLZQTAHFLQQk8ZyCBiqcmAaKnYgGiuggIMoJfQPEa1/lYfb91QR7EL+5OjdzwF2N2IOMg4Vqlwb6USeFaEg7/2IB+Z+N2kM7LEFCxgEkJPT7YYCERGgcHDRyUJ9INXY4a2NO4MFK2BYUTO6H7c6jvw2odxJAQjPHGkpmji3EtBPAG6g58LKrUKUZLVqNkvvl6/A8Eu6biBNSG2yRSo1w/53YLGzbw39CC6ib6jUBdP4fndBh6PtqEbIyi6zwIytF6YpjsnKdrIFA19Kga7J4F5TDL0MjSv4inktOWmM5t7ydYt6s82ILil+XXT9s+/AFayRzoQgYK4wAAAAASUVORK5CYII=", "mipmap-hdpi/ic_launcher_round.png": "iVBORw0KGgoAAAANSUhEUgAAAEgAAABICAMAAABiM0N1AAAAYFBMVEUPFiAAAAD/0AA6OBkTGh4PFiCqjgsOFSAPFiBSShYPFSAPFiD7zAAOFCCNdw+cgw0OFR4CExUPFh8NFBwPFh8PFh9CPhl0ZBFdUxXnvQNmWRMPFh4nKRwAAAAAAAAAAABhbMdfAAAAIHRSTlP+AP///dL/Tav/bI3/Mf//ShDQLrSH//////94/wAAAIazi54AAAIGSURBVHjatdjrmoIgEAbg8cBCEIWC5dbe/3UumZaag4zY98t96nmXOAkDWSCVkY1wDKB2opGmCn0X0E9s44VpWKOpkBGARHACZBgEwkwkpGtYSW0iIC0gIs6uQaqEqJT3IFQ5iI6rcMgyIIRVGGSAltIsQ/cSqJJcggzZ8RL/hCxsip1DFdsGvXp8gARsjJtCCjZHjSEOCeEjqE6B2BtKalDfpA5iaRAboMQGPZsEqT3UbXRPSEJyZAchc7H8ybv0S7D/a5LX6hQdhPyXnzweeihYV59zCqQ9tLw6TjkJUh5iqHM8zaBzYCqBxp1DEQ15Zmnwr08HCJBcggaHBinEaf3T38mnh1r/eAjsSvAxHW9De0gRMB+02/HtFL8+6PCfJsM2h9qR89FHQWiaw9ihQEGHBo3bdO2cazGk6/eLfyhXh3/SR2WO5RIBiX0gMZ6QKZAaL5EUaLrWilnaB1JEdbZc3kaQ4Q9uI6G3Y0HZ2EIHkXhI4Zs/DdKB19FjGA8+PVT4xwL9ZugFSdqNOoinQ3zfQ8R+x5rUJtX7H/3SBk6MTrU2BbLfOLBnmUv7YV+41GR6p2vWxoufWbqKbjgmy30ux2Cw67qmXddtoBKxUwGBMjOb1SJL1M9jOqLsw9fLPjyyEMXDhShOKY05ZHqWju9SrLMbqn6Play5VMJ7TCjJdbB8+A8C5Bcjfr/fjAAAAABJRU5ErkJggg==", "mipmap-hdpi/ic_launcher_foreground.png": "iVBORw0KGgoAAAANSUhEUgAAAKIAAACiCAMAAAD1LOYpAAAAYFBMVEUAAAD/0AD/zwD/0QD/0AD/2QD/zwD/0AD/zwD/0AD/zwD/0AD/0AD/zwD/zgD/zwD/zwD/4wAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAACcdNRCAAAAIHRSTlMA/kEp1AnCkYC59k1mMxVwoQkAAAAAAAAAAAAAAAAAAIALMiQAAAEnSURBVHja7djLdoIwFEbhJIeLJdrL+7+sA5GAkNB2teS33d8McbDXAU3AOQAAAAAAAAAAAAAAAAD4FyxMbHEi7LNDCs8+6ecnWr9vOLpQM3FRKJkYvHpi9OqJcVBPXBXKJc6ucr+V6MYPu2r/i6lwiFaa4kutNeUyK3SSiZbuw+gkEy3dh8FJJs5mGJxk4sMMBRMfZ6iXmH7L/nyvKe0X7fDCdl0o5gkKm61Ca27eFt/t9lx+pbDbnKF9bxsRD5uhUmKuUCcxWyiTmC9USfzIF4okFmaYSZx23aecn113LBX2tnLfgb+Px22NNXrwX2E1Ej2JJJL4hxK7pmRqG4+rJH7ukVDrhQmJJJJIIomlp4Zxt/2q8doJAAAAAAAAAAAAAAAAAOq4AsAxDrbVYCpFAAAAAElFTkSuQmCC", "mipmap-xhdpi/ic_launcher.png": "iVBORw0KGgoAAAANSUhEUgAAAGAAAABgCAMAAADVRocKAAAAYFBMVEWrjwoHCyIOFR5eUxUPFiD/0AAAAACJdA9MRRfzxgFrXhMXHR7EoQckJxwPFiAPFh8PFiA6OBkNFR0PFiCBbxAOFB4AExMPFiAPEiHYsQUPFh8PFh8PFCAeIh1DPhl2ZRFDCDj4AAAAIHRSTlP/H2z//v8A//////7//82sc/82iP9LDbIR/5nQT////z9zK4AAAAHJSURBVHja7drpcoIwFAXgaK8sogkGWSpY3/8tW0BKWOJ6Txcn55cyer6JAQdNhDeKjpWkByNVrMd9YvAsPdDTOaRWIC2JJWU6C2hFbFF6CiyJNcsRkClijspMQEtij9QGkBMgqgcSgiTpgJRASVugIFiKBkhwQFIDwAHUQxDIARDFX0COBHJPZARNJiosUIkECyQixwK5kFhACgLHAQ54CeDodwn6gzv/UoJ7gGiz6uL3R9erS9nfARj9EMDsRwCDfgAw7AcA4vyGMLQAz51F0Xf/zgZEz1wHRj8hALMfApj9CGDQDwD8QT8/MOqnoMm2f8G2PfIoMO7n/ro+TfptI5jN8Row7bfOwWyCK0D33vCDIMA6nPZzAm9z/YxA0PUPX8UGWPqtwGYuOysQrcNzgu0wZ6B5fHz8SvZXt+T9cWDvgNcHAuvdbHuabprHJ667ilsuNAc44A8B3PdF7oe4Axzw3wD4H7Pwv5bBQCJiLBCLIkL2R4XwoLMsPeFBP6N6kQi6iJPVC3UxcgA1sChxM9AulmoUoLvl3hj2AXUL1grRr8w1fYmZgJ/bNMC/7H6Y2bjBeLbKxfzWE6aZKKvf2jzTpEp4t/98As05pj+aHX92AAAAAElFTkSuQmCC", "mipmap-xhdpi/ic_launcher_round.png": "iVBORw0KGgoAAAANSUhEUgAAAGAAAABgCAMAAADVRocKAAAAYFBMVEUPFh8PFh/guAQOEiBkVxTuwwIPFiAAAAD/0AASGR5JQhcPFiCcgwzGowc9OhkPFiANFB0dIR0PFSAPFSAPFh+Icw96aREPFiANFR7WsAUOFSAEFBajiAu1lgkgJB0AACK5HNLJAAAAIHRSTlOla/8S///+AP/5/8v///+pLv9KZdP//4dN/zUR////BwU66iAAAALNSURBVHjavZrRguIgDEVx3Y1logNCXTqto///l1urVaelJUDY+9QHzWkhCZAgdjTpxirEWgLIGlHZRhP/KMI/2RqHveGpJDrDAOg2CCtCmwdohYSQRJsM0AJIEjoJ0NRAVt1EA3SE+QGhowAdYeynTuUiALGvv/YRPsAGErUhAToFyVJdGKAlZEjqEKCBTOl1QCNzAWDXABYY1CwDGN7/Ng/NEqAFJmk/QHPZ/+FLL8AW2QBQbz0ABYxSc4AFVtkZQPICYApQzPafgySYPXQWbw8A8gPwHWChgOwbAEsA8AUwUETmCcAyABwBhT4AoH0AQjFw+XjoGYzyY1HTWBDhIL58VQ89f/hZLUpOwlkER+hyqJIBZgCsj9DxUKUD1ABYXzsOVQYArj3AkO0nAEwPcAT7X98+wN+wo7oegAT7x30iAHsAxT6kAuAqWor9dEArFjO1/H7ZTwdY4Sj20wFOKIr9jKV5AcBlvwcgyf7p102vITosaPY+6AXI8/T973NwDEbyZQ4g2U8HgA8wt88L2HvmlxNw8vmPF/B9mkkGAWN++HPev+u+ag6Pv6MCDaZeJKuQzlEALA9QZQFqmuy4AW6arrkBdrbg+Pdr99w0PH5GLjhXUlL0xgFtyaRtrVMBGNi2ZANcaOOVC7htvEgn5ESAHPamWA6AA6DIEfN50OwBnSxlXxKPUFnlhKKHQPO/jrHlD+K7uoT9+q1WYYp9wFjOqUt9wAjQ7LEwljbHkprjBrhJzY47nGU3rToaVoJs54VZV2KAftSuBW8S8lTfkTVHeABcvir1UoOCqTzbFm6x2LUm0SZ7lKQt3OYyoUZdZmLV4VajzvBWT7/U0yy9Jse0uBLbvWnDJE1EwzphJ+PpxK613JvINQ51/KWBiMmubdK1B0O99tAkX9zQKhzZSufdbWndymzUIniHhnB5Ztdar1OpTctzOyfv+s8/wM76tOqYOWYAAAAASUVORK5CYII=", "mipmap-xhdpi/ic_launcher_foreground.png": "iVBORw0KGgoAAAANSUhEUgAAANgAAADYCAMAAAC+/t3fAAAAYFBMVEUAAAD/0AD/0AD/0QD/zwD/0AD/zwD/0AD/zwD/1QD/zwD/zAD/0AD//wD/zwD/0AD/zwD/zwD/4wAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAACzZF+0AAAAIHRSTlMA/o0lgV1Ax8MV8AWyAqxpNXoJAAAAAAAAAAAAAAAAAPjwkUMAAAF+SURBVHja7dvbboJAFEBRARXHS9X+/8e2iantKMiYPsgZ13okmLADjAeMiwUAAAAAAAAAAAAAAAAAAAAA72a9zBzvduiWz1nNo2u1bTL9/R7Nc9p5dN0eViVhp6bOsG5bZ1g3cFg1hA111RA2cB1WEdYNH1b4sOHzFT8sP1/9vixsXaJ7ZVfKujapLQub/Xx427WoJCz1N12VhKVNdn99d9URNtBVRVh+HV66agjLu5pLVwVhw13xw0a6wod9jnRFD0v7rOvP7NNdB6LT/afmMSw9sBvtiu2QdW3r6fp40HXY/ThU1VW6eExLr+26u7/ihk2sG2HD2on1MGrYcmo9DBo22RU0rJ3+/goZ1hbMGxHDjiVzVMCwoq7SsM2k9JKu8fkw2mPLOp+jlu2YP89p123nGYftm/+YcVgrTJgwYcKECZtfWOoK/Y5e/XVbivOKu+TUxv5xXZgwYcKECRMm7IVW15duj/4Ccl4AAAAAAAAAAAAAAAAAAAAA8H6+ANIfFbC8bscUAAAAAElFTkSuQmCC", "mipmap-xxhdpi/ic_launcher.png": "iVBORw0KGgoAAAANSUhEUgAAAJAAAACQCAMAAADQmBKKAAAAYFBMVEUjJRwPFR8PFh8GCSDZswRCPhmAbhBeUxWagQ0PFiD/0AAAAABORxfFogciJhwSGB5wYBKWfg2migsPFiC4mAkPFiAPFiAOFSDjuQP1yABoWxMMFB0OFR4OFiAFExgPFR9r1j7gAAAAIHRSTlPsaa0R///////+/wD////3////rf+OzEv///8sTTUWi8eYXTkAAAK1SURBVHja7dzrkqIwEAXgKDOzGy9EJyZxJMD7v+U6jhduhuhK+uxWn59gFV8lQICyWyzvxZtaCytfHmHnxvi7hxXDm91cyUmj5i4e5KfWnE3aR4FKLZNlXoyCijSjcxulIgxySTknkguAMiMJYrJ7oMpKkthqGJR+uoam7QaqyTxHUd0HeUka3wWVihakyjaokuRpgTJLDxJNkJEAMQ2QhMgNZDBA5gIqFAZIFWeQliDRPyAnYeJOII0D0ieQBMo3yCGB3BFkkEDmCFJIILUUpYRKKWZYoJkwWCAjNBZI44EsFsgKCRYGMYhBDGLQ/whatSLCu8MRrwBtF62sOrvzxQPZvQDU8ZCDuh5q0GaBBep7aEEDHlLQYYEFOnxhgVrjs48A7dej2f4F6FdzfD43EaDtpEvHquVR5KCOR1KDWp6dktSgnocY1PfQgt77HlKQGPBQggY9hKBhDx2o5Vkn+GIrwDwjoHyf2hMGBTzicEn+9GtQ/igoND6bFzwPbR4EBeeLAJS/hc6f9KCwJz0oXzc9QlKDxIgnNUi1PLmkBrU8b7mkBkV4okBjr0GrSFCMJ+Vqv2neD792n8O5oa+/+JgItF48mfVEoB2DGMQgBhGD3qMe0H9fD/tx3Zb2CxrdWsYgBjGIQQx6Kof9Je8YIKpvjAxiEIMYxCAGMejfB8H9BR4MBFi1AFdoAleKA1esBFfOhVfwBlcSWCGBMMtK4QpvlxZogH6Kt1FAl+JtlLNIX+vtMerbVXbrSAAxRM0WCRXAeX1u2HLuJUE/aaroNCIhX+a7rVqIn4tm/WY2hv6E7rT78XTtfvxwQySqhjaquNcyqiJ5bbRZoKnWPL2nDrcdc4lvkdaPNmZLSbI+qnWdS7S0aRff3K+sxaSXnBJ18VC3we9Lzs9q/frpU1bXM5/dPewfiBv8RiHMmi0AAAAASUVORK5CYII=", "mipmap-xxhdpi/ic_launcher_round.png": "iVBORw0KGgoAAAANSUhEUgAAAJAAAACQCAMAAADQmBKKAAAAYFBMVEUHCyHguAMPFh4eIR1DPhldUhWAbRGhhwwPFiAAAAD/0ADFogcPFh5lWBRRSRYjJhwPFiA3NhoNFB0PFiBxYhIPFiAPFCAPFh/0xwAGFBkOFR4PFh8PFiAPFh+IcxAOEiCdDkYIAAAAIHRSTlMP/2z///////4A///2////iv8trf/PSNX/FE+xa5T/JfjtPS4AAAQiSURBVHja1dztVuMgEAZgturuWKeWQkkkH5v7v8uttrHpMSRAGJh9f3nssT4HCIEEEK9boqpdW9cGbjF13e4qtekrRewfDrveIMwGjdwNWUG26Q2sxPSNzQISVV+DZ2pZUYOU9NaMJkUHUusVNV95AwlI9RCdXiUHqRZhQ7AdkoJUC1uDrUoH2s75SpsI1CAkCjYJQFZDwmi7FdQhJA12m0C2heRpbTxI1UCQWsWCdkAT3MWBNJBFR4BsDYSpbShIkXoWGpIDpBCIgyoE1ECGNP6gCqCYSJDevCJubTMgBdmifEAK84FmWvYPkM3omeuPfoAMZI1ZA0nIHLkMaiB7miWQhQIRC6C2BKh1gyQUiXSBFJYB4eAA1VAo7Tyog2Lp5kAWy4HQzoAkFIz8CVJYEnRv1yLDHCNoHiJYFNBkICJ4FNC9iASPArpfaILBJfZwoV1BAsuDUExADApoLCJR9i72ML6+g4Inhr/fJnl6+Oj5zS8z31p9g0Jr7Pd+muPDZ+97v6Cjzr5AgZ7zngYEI6ja5EkIqm4gvcmTEKRvoG2ehKDPrkgE1thhTwj6rDMRdo1Nyudj/OEpHUh+gQJm84dvxf7tvAI6xc30RUgTmnqeDitVFgO6zGJFQBN6mXiOQAKqLiAZ56EByQvItxd6v3t+HYEIpC8gE+ehAZkLCOM8NCB8FUOkhwYEg6giPUSgSnSRHqrHDkKy8oAUmpUH9Dro2eF52TCmPi6ATKTnfuOPGH64QWYNdHLWFxUo1kMEAuHtOUF50JKnBGji+ThBedCyJz9oxbMKOry7szSIdVz2eJ54zoeZ/Bk/Hj89pbi5Ovsh3AfnnAakeYE0P5DkBZKuAVopUOcawpYCVa5BfinQ4JoGFQKhc6KIh7V8d4yHhB2jCZhKh946oqfSkhNIBj2OyQD6fBwjOIFCH+lRg0zwQ09ikAx/LEwLuj4WFnxAUa8WCEE67uXLOOb+ewvO//oYVWPX11MM3riONXYFaR4eGf+KkyYV35fA/F6TW24LCdgttWBQRLcCYrtch9+CJnZLvl4HZFFAjJcNlr3QLLOlp9X84ty2lMexOLdYu37YTMF6gTe/JfDRs9hEV9jcNorszQir/2ujSfatOO36ZqWs42uPzUrstnPx2/DGb0tgrj1U2PhvK91lKCPHRndBfQqBb4e4ujW5QHte3rytcl/vq9vbrcnZH/rst7c9lae3kUckEF3+zYZTLQimj3rbMRupe6TF8xq8DiIRzA4i+WxJyQYkxuM8G6/DbBJNITuf/+V5/pDc3JRQJj6haRvJlxN0hlU8yZ8TeMpXHCmEE3HsGIZqCI8du/UCAR2TJj+Y7fo3w279IQDqTkV9efRBg12vHT1mrfsu+sjBaNDtkVLT9b029aVlYW1033fNsO0b/wECuMTqKAQWawAAAABJRU5ErkJggg==", "mipmap-xxhdpi/ic_launcher_foreground.png": "iVBORw0KGgoAAAANSUhEUgAAAUQAAAFECAMAAABoNLf0AAAAYFBMVEUAAAD/0AD/zwD/0AD/2QD/0AD/zwD/zwD/0AD/zwD/0AD/zgD/zwD/0AD/0AD//wD/zAD/4wAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAABFBfZEAAAAIHRSTlMA/kVID3CwgCkpkcL2z7MCBwkAAAAAAAAAAAAAAAAAAJtu4y4AAAIOSURBVHja7dzbVoJAGIBRTioiWb7/y9ZFXYiDDMxoC9j70rK1+PzHYqYqCgAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAGD72iroNv6MKo/zhhr2ZdD4JTZlJttpOHaFIibPoYgZ5lDEHA1FTF7LIsZ6HkPE9IYiZmgoYkzDDxGTG15KEV/eUMTktSxiloYiLmjYd4MH2uiIpx1uhYUbtvXiSTzsbw/2FlzLbSFi6vvhz9oVMb7hdaShiNG+RhuKGOvzGvyeUog4o+Ex1PC3lojpDUXM0FDEKNfnN3ciRuhCDetCxIwNRZx2mmooYvocipijoYgTDhENi+pyrxm/dxx8ZqUhGv5fw15DDd+s0vCdDc/dvebJT+7J1vQy1jPmsFp8ZLpAt6KG/Yy1LGJ6QxEzNBQx9f1QxLDz3PsUER8bhv4woCpEnKGd3VDEh4bl7IYips+hiDFzOLn9LGJ6QxEn13LEMYiIyXMo4tQFRh3HLY+4tdO+5Q1F/FvKdXDp1FGGZ9ODDzd7iVi+0GEvEXsRTaKIIooooogiiiiiiCKKKKKIIoq4AtdjguH/bBp8sXo/O9sJ7GyLKKKIIooooogiiiiiiCKKKKKIIooooogiirguzfjvFz/0vteIBwAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAALvwDeDGKak/4iHcAAAAAElFTkSuQmCC", "mipmap-xxxhdpi/ic_launcher.png": "iVBORw0KGgoAAAANSUhEUgAAAMAAAADACAMAAABlApw1AAAAYFBMVEUPFh+iiAxnWhMQFh8JCSEOFR7aswRDPhmAbREPFiD/0AAAAADGoweJdA8eIh33yQARFx5MRRclJxw2NBrguAMPFiAPFiADFBYPFSCylAkPFiAMFB0PFh4OFCAOFCB0ZBL/4r19AAAAIHRSTlOg///GFXP////+/wD/////+P////+P0hFw/6wsSStP/3ODL4UAAAOsSURBVHja7d1td6IwEAXgVHR3x2hNbUMiBPz//3LVrV2QAMG2Mnd37lc9nvs08lZaRunRVMF7pbKcHpg8U8r7UI23UyOvB0WzRoVPAFxQhmaPKYK7C1AqYpOinAxwHH74jWVQ1TSAJXax6QBnDXGMdWmAKiemyasUQCDGCeMAbzgDzGoMoIh51CDAZcQ+2QCgMgSQ9qbcAhBIegDLDAWQxQEFwcTGAJ6A4ruAYJAApr4FlASW8gaQowGyNqAmuNQtAF5/ypcNgAcEvO+JFOoCXA/IiukFZPLh7AwoDSbAlO+AgkBT/AE4go27AGpcQH0BFLiA4gLA7U/mDAD+BhFVJ4BFBtgTIEcG5FpVBJ1K1diAWnlsgFcWG2DxAQU2oFA5NiDHBxB4BCAAAQhAAAIQgAAEIABswMtu3Un8nZv13dl9HyDWHwnwM9YfCBDvjwN4jfeHAfT1RwH09gcB9PfHAAz0hwDs39bQgMH+AIDh/vwBnf67xdtEwOJlUr4WsP/R6U9TAfsZz0Y7/dcLQgJ0+x8JCfC8ifXHAZh4fxhAX38UQG9/EEB/fwzAQH8IQLf/L0ICmMNAfwBAt/+WoADD/elp00j8E1pveX4wYOTnz/5Xi+aJZf90ANP+yQCu/VMBKf2P20biH7PY3pWXTwO2t/2fIm96+7Zr4u1nAUn9GQPS+vMFHNP6swWk9ucK6PY3UIBFcn+egMUuuT9LwJT+HAGT+jMEdG4AHwb/Y44dYGL/yYBNco53Aab2Z3ZJ+brY3eTwOpIWoPnCfg7Abv11OQhAAAIQgAAEIAABCOCxgOfpaZ2NNl8wfG7yAV0PCEAAAhCAAAQgAAEI4P8CTP1TA8MNME8EIAABCEAAAhCAAAQgAAEIQACzAeRpl3MD4B+YCv/IWvinHsMD4B+c7Qxyf+PwHx6voTcCfwJAP/7+PEBBA28ElxEWyCMg7L8xxgV4kM4/MsoIbx7fNddhUqhLUHzMI6sg96Rm+XciHOSe1DZG2kHuiFpTES3qAlwBgEvg2pNBA9h2bMLtcFmws2rfHe9rATcA2AHLRXRCtIO5uMxdfMg4yvW9cX1T0kFGhJa9Y961BhiUnrUb3wD474usHgZoz/prZLweA7A+Jn8cf4cAesl2d/o+1XoMoPXKYHx9egGnbZkdwdh40x6AdoXhVd/paYDTUY3RuVFR9tbsB5xWoWZxF9kGN1ByCHBZh3nvw2a2HCk4BjgvRBn8Sqn8gRuFyZVarULpxtv9Bnb7RokrNdv/AAAAAElFTkSuQmCC", "mipmap-xxxhdpi/ic_launcher_round.png": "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", "mipmap-xxxhdpi/ic_launcher_foreground.png": "iVBORw0KGgoAAAANSUhEUgAAAbAAAAGwCAMAAAD/kMAYAAAAYFBMVEUAAAD/0AD/zwD/0gD/0AD/0AD/0AD//wD/zQD/zwD/1gD/zwD/zwD/0AD/0AD/zwD/4wD/zwAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAABNtn0NAAAAIHRSTlMA/oAtu0OJAQxCEin00GysCdsAAAAAAAAAAAAAAAAAAAF4CZwAAALBSURBVHja7d3RUqMwFIDhUEqxgFrf/2V3Zp3xYjeDoUKTU7/vmnpx/kmCDsWUAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAyvRLt+ZS8CPO3bF6lYp7CdaY6bthCRarl2DBegnWVK9XwUL1+ugEe7ZegoXaDwUL10uwYL0EC9ZLsGC9BGvBrbyXYLHWl2At9No0X8Fqe9k2XsEqGzdOV7DKtg73JFjV9fW+Mpdh12Cn/Ux6ZSz9vOuW6K8Tx+6HS58Ea81ltZdggXr9PdcFa8vpu/swwUKtL8FCnV+CxdkPlzkJ1pq3gl6ChejVffUSLESvIQkWtJdgwXoJ1oZraS/BmjAU9xKsiV5LcS/B2u61/NtLsGC9BGv5/Mr0EixYL8Eqmzf2EqyufsP94afbNaPkEbM+87lZgaN7UbXXyu/LV+MJtb700ovj9sM34wm1vvR6ol7jS46BHmy6ez/sm/t+WK+XYK31er3//BIsVi/BKvT6+Mn9oWCh1pdg0XoJFqyXYMF6CdZMr0sSrDW3n/cSLFgvwULth4I90NoL2sp7CdZCr1MSrDXjTr0Ee1Cv9516CVa91yUJFmk/3NhLsEfYsdfOwbzZMmflhUTnVDdY4n8rLyQ6j4K1dnyNa+tr3C4fLHelYHfou3oEE+z5DYJZYYIJhmCCCSaYYIIJJphgggkmmGCCCSaYYIIJJphgggkmmGCC/QbTsLvs41eZ62bB2l2znksUDMEEE0wwBBNMMMEQDMEEE0wwBBNMMMEQTDDBBEMwwQQTDMEEE0ww7pD9L7OTuQAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAENMfREw/THxLkcAAAAAASUVORK5CYII="}'''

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
    for name, code in (("MainActivity.java", JAVA_MAIN), ("IbraBioPlugin.java", JAVA_BIO), ("IbraGoogleAuthPlugin.java", JAVA_GOOGLE)):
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
        if "POST_NOTIFICATIONS" not in m:
            m, n = re.subn(r"(<application\b)", '<uses-permission android:name="android.permission.POST_NOTIFICATIONS" />\n    \\1', m, count=1)
            if n != 1: warn("could not add POST_NOTIFICATIONS permission")
            open(mf, "w", encoding="utf-8").write(m)
    else:
        warn("AndroidManifest.xml not found")
    print("native patched OK (version %s, icons %d/%d)" % (run, done, len(icons)))

if __name__ == "__main__":
    if len(sys.argv) < 2: die("usage: patch_app.py native PATH")
    if sys.argv[1] == "web": print("web patch no longer needed")
    elif sys.argv[1] == "native" and len(sys.argv) == 3: patch_native(sys.argv[2])
    else: die("usage: patch_app.py native PATH")
