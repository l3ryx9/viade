package via.android.protection.ui;

import android.content.Context;
import android.os.Environment;
import android.util.Log;

import com.android.apksig.ApkSigner;
import com.android.apksig.ApkVerifier;

import java.io.File;
import java.io.FileInputStream;
import java.io.FileOutputStream;
import java.io.InputStream;
import java.security.KeyStore;
import java.security.PrivateKey;
import java.security.cert.Certificate;
import java.util.Arrays;
import java.util.Collections;
import java.util.HashMap;
import java.util.HashSet;
import java.util.Map;
import java.util.Set;

/**
 * Signe les APK produits dans le repertoire de build (v1 + v2 + v3).
 * Demarre au lancement d'un build, tourne en tache de fond.
 */
public final class OutputSigner {

    private static final String TAG = "NEOSHIELD";
    private static final String KEYSTORE = "neoshield-sign.p12";
    private static final String ALIAS = "neoshield";
    private static final char[] PASS = "neoshield".toCharArray();

    private static volatile boolean started = false;
    private static final Map<String, Long> seen = new HashMap<String, Long>();
    private static final Set<String> done = new HashSet<String>();

    private OutputSigner() {
    }

    public static synchronized void start(final Context app) {
        if (started || app == null) {
            return;
        }
        started = true;
        Thread t = new Thread(new Runnable() {
            @Override
            public void run() {
                File root = new File(Environment.getExternalStorageDirectory(), "Download/NEOSHIELD");
                while (true) {
                    try {
                        Thread.sleep(2000);
                    } catch (InterruptedException e) {
                        return;
                    }
                    try {
                        scan(app, root);
                    } catch (Throwable ex) {
                        Log.e(TAG, "signer scan", ex);
                    }
                }
            }
        }, "neoshield-signer");
        t.setDaemon(true);
        t.start();
        BuildLog.log("signeur actif : v1 + v2 + v3");
    }

    private static void scan(Context app, File dir) {
        File[] fs = dir.listFiles();
        if (fs == null) {
            return;
        }
        for (int i = 0; i < fs.length; i++) {
            File f = fs[i];
            if (f.isDirectory()) {
                scan(app, f);
                continue;
            }
            String name = f.getName();
            if (!name.toLowerCase().endsWith(".apk")) {
                continue;
            }
            String path = f.getAbsolutePath();
            if (done.contains(path)) {
                continue;
            }
            long len = f.length();
            Long prev = seen.get(path);
            if (prev == null || prev.longValue() != len) {
                seen.put(path, Long.valueOf(len));
                continue;
            }
            if (len == 0) {
                continue;
            }
            // taille stable depuis 2 tours : on peut agir
            seen.remove(path);
            try {
                if (isSigned(f)) {
                    done.add(path);
                    BuildLog.log("[signe] deja signe : " + name);
                    continue;
                }
                BuildLog.log("signature v1+v2+v3 : " + name + " ...");
                File out = sign(app, f);
                done.add(out.getAbsolutePath());
                done.add(path);
                BuildLog.log("[ok] signe v1+v2+v3 : " + out.getName());
            } catch (Throwable t) {
                BuildLog.log("[echec] signature " + name + " : " + t);
                Log.e(TAG, "sign " + path, t);
            }
        }
    }

    private static boolean isSigned(File f) {
        try {
            ApkVerifier.Result r = new ApkVerifier.Builder(f).build().verify();
            return r.isVerified();
        } catch (Throwable t) {
            return false;
        }
    }

    /** Signe sur place ; renomme *_unsigned.apk en *.apk. */
    private static File sign(Context app, File f) throws Exception {
        KeyStore ks = KeyStore.getInstance("PKCS12");
        InputStream in = app.getAssets().open(KEYSTORE);
        try {
            ks.load(in, PASS);
        } finally {
            in.close();
        }
        PrivateKey key = (PrivateKey) ks.getKey(ALIAS, PASS);
        Certificate[] chain = ks.getCertificateChain(ALIAS);
        if (key == null || chain == null) {
            throw new IllegalStateException("cle introuvable dans " + KEYSTORE);
        }
        java.util.List<java.security.cert.X509Certificate> certs =
                new java.util.ArrayList<java.security.cert.X509Certificate>();
        for (int i = 0; i < chain.length; i++) {
            certs.add((java.security.cert.X509Certificate) chain[i]);
        }

        File tmp = new File(f.getAbsolutePath() + ".signing");
        ApkSigner signer = new ApkSigner.Builder(Collections.singletonList(
                new ApkSigner.SignerConfig.Builder(ALIAS, key, certs).build()))
                .setInputApk(f)
                .setOutputApk(tmp)
                .setV1SigningEnabled(true)
                .setV2SigningEnabled(true)
                .setV3SigningEnabled(true)
                .build();
        signer.sign();

        String n = f.getName();
        File target = f;
        if (n.contains("_unsigned")) {
            target = new File(f.getParentFile(), n.replace("_unsigned", ""));
            if (target.exists()) {
                target = new File(f.getParentFile(),
                        n.replace("_unsigned", "") + "." + System.currentTimeMillis());
            }
        }
        if (target.exists() && !target.equals(f)) {
            target.delete();
        }
        if (!tmp.renameTo(target)) {
            copy(tmp, target);
            tmp.delete();
        }
        if (!target.equals(f)) {
            f.delete();
        }
        return target;
    }

    private static void copy(File src, File dst) throws Exception {
        FileInputStream in = new FileInputStream(src);
        FileOutputStream out = new FileOutputStream(dst);
        try {
            byte[] buf = new byte[65536];
            int n;
            while ((n = in.read(buf)) > 0) {
                out.write(buf, 0, n);
            }
        } finally {
            in.close();
            out.close();
        }
    }
}
