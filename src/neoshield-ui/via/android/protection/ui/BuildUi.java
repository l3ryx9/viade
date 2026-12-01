package via.android.protection.ui;

import android.app.Activity;
import android.content.Context;
import android.os.Environment;
import android.view.View;
import android.widget.EditText;
import android.widget.RadioButton;
import android.widget.TextView;
import android.widget.Toast;

/** Pont entre le smali de MainActivity/StepLoading/R et la page de logs. */
public final class BuildUi {

    /** Racine du repertoire de build (relative a la racine du stockage). */
    public static final String OUT_ROOT = "/Download/NEOSHIELD";

    private static final String[] RADIO_IDS = {
            "apkV1", "apkV2", "apkV4", "apkV5", "apkV6", "apkV7", "apkV8", "apkV88",
            "apkV9", "apkV3", "res0Free", "res14V1", "res15V2", "deteksi_httpCanary",
            "dialog_cancelable_true", "deteksi_emulator", "check_internet",
            "hapus_deteksi_vpn_proxy", "hapus_deteksi_httpCanary", "hapus_software_bundling",
            "hapus_peringatan_pembaruan", "sembunyikan_root", "anti_screenshots",
            "deteksi_vpn_proxy", "deteksi_xposed_framework", "loginv1", "loginv2"
    };

    private static final String[] STEP_NAMES = {
            "Parsing Apk", "Processing XML", "Encrypting Dex", "Save File", "Finished"
    };

    private static final int[] lastStepStatus = new int[32];

    private BuildUi() {
    }

    private static int id(Context c, String name) {
        try {
            return c.getResources().getIdentifier(name, "id", c.getPackageName());
        } catch (Throwable t) {
            return 0;
        }
    }

    /** Absolue du repertoire de build. */
    public static String outDir() {
        return Environment.getExternalStorageDirectory().getAbsolutePath() + OUT_ROOT;
    }

    /** Appele au tout depart de MainActivity.apkStart(View). */
    public static void onBuildStart(Activity a) {
        if (a == null) {
            return;
        }
        String option = null;
        for (int i = 0; i < RADIO_IDS.length; i++) {
            int rid = id(a, RADIO_IDS[i]);
            if (rid == 0) {
                continue;
            }
            View v = null;
            try {
                v = a.findViewById(rid);
            } catch (Throwable ignored) {
            }
            if (v instanceof RadioButton && ((RadioButton) v).isChecked()) {
                CharSequence t = ((TextView) v).getText();
                option = t == null ? RADIO_IDS[i] : t.toString();
                break;
            }
        }
        if (option == null) {
            Toast.makeText(a, "Select an option first", Toast.LENGTH_SHORT).show();
            return;
        }

        java.util.Arrays.fill(lastStepStatus, 0);
        BuildLog.clear();
        BuildLog.log("==== NEOSHIELD BUILD ====");
        BuildLog.log("option : " + option);

        String input = "";
        int ei = id(a, "apkEdit");
        if (ei != 0) {
            try {
                View ev = a.findViewById(ei);
                if (ev instanceof EditText) {
                    input = ((EditText) ev).getText().toString();
                }
            } catch (Throwable ignored) {
            }
        }
        BuildLog.log("input  : " + (input.length() == 0 ? "(aucun)" : input));
        BuildLog.log("sortie : " + outDir());
        BuildLog.log("-------------------------");

        int pg = id(a, "buildLogPage");
        if (pg != 0) {
            try {
                View page = a.findViewById(pg);
                if (page != null) {
                    page.setVisibility(View.VISIBLE);
                }
            } catch (Throwable ignored) {
            }
        }
        int mc = id(a, "mainContent");
        if (mc != 0) {
            try {
                View c = a.findViewById(mc);
                if (c != null) {
                    c.setVisibility(View.GONE);
                }
            } catch (Throwable ignored) {
            }
        }
        OutputSigner.start(a.getApplicationContext());
    }

    /** Log general (hook showToast / messages divers). */
    public static void log(String s) {
        BuildLog.log(s);
    }

    /** Hook StepLoading.setStepStatus(id, status) :2=en cours,1=ok,0=etape. */
    public static void onStep(int stepId, int status) {
        if (stepId < 0 || stepId >= lastStepStatus.length) {
            return;
        }
        if (lastStepStatus[stepId] == status) {
            return;
        }
        lastStepStatus[stepId] = status;
        String name = (stepId >= 1 && stepId <= STEP_NAMES.length)
                ? STEP_NAMES[stepId - 1] : ("etape " + stepId);
        if (status == 2) {
            BuildLog.log("... " + name);
        } else if (status == 1) {
            BuildLog.log("[ok] " + name);
        } else {
            BuildLog.log("[..] " + name);
        }
    }

    /** Hook MainActivity.showToast(String). */
    public static void onToast(CharSequence msg) {
        if (msg != null) {
            BuildLog.log("* " + msg.toString());
        }
    }

    /** Hook MainActivity.apkBuild(Context, String) : message de resultat. */
    public static void onResult(String msg) {
        if (msg != null) {
            BuildLog.log("[resultat] " + msg);
        }
    }

    /** Hook protect/dump/R.run() : depart du moteur de protection. */
    public static void onEngineStart() {
        BuildLog.log("moteur de protection : demarrage");
    }

    /** Hook protect/dump/R.run() : fin sans exception. */
    public static void onEngineDone() {
        BuildLog.log("moteur de protection : termine");
    }

    /** Hook protect/dump/R.run() : exception attrapee. */
    public static void onEngineError(Throwable t) {
        BuildLog.log("moteur de protection : ERREUR " + t);
    }

    /** Applique Orbitron apres setContentView des autres activites. */
    public static void applyFont(Context ctx) {
        NeoFont.applyActivity(ctx);
    }
}
