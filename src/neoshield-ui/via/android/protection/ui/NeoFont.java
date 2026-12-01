package via.android.protection.ui;

import android.app.Activity;
import android.content.Context;
import android.graphics.Typeface;
import android.view.View;
import android.view.ViewGroup;
import android.widget.TextView;

/** Police Orbitron (assets/fonts/Orbitron.ttf) appliquee a toute l'ecriture. */
public final class NeoFont {

    private static Typeface tf;
    private static boolean tried;

    private NeoFont() {
    }

    public static synchronized Typeface get(Context c) {
        if (!tried) {
            tried = true;
            try {
                tf = Typeface.createFromAsset(c.getAssets(), "fonts/Orbitron.ttf");
            } catch (Throwable t) {
                tf = null;
            }
        }
        return tf;
    }

    /** Applique Orbitron a toute l'arborescence de vues. */
    public static void applyTo(View v) {
        if (v == null) {
            return;
        }
        Typeface t = get(v.getContext());
        if (t == null) {
            return;
        }
        if (v instanceof TextView) {
            TextView tv = (TextView) v;
            int style = 0;
            try {
                Typeface cur = tv.getTypeface();
                if (cur != null) {
                    style = cur.getStyle();
                }
            } catch (Throwable ignored) {
            }
            tv.setTypeface(t, style);
        }
        if (v instanceof ViewGroup) {
            ViewGroup g = (ViewGroup) v;
            for (int i = 0; i < g.getChildCount(); i++) {
                applyTo(g.getChildAt(i));
            }
        }
    }

    /** Applique la police a une fenetre de dialog (apres show()). */
    public static void applyDialog(Object dialog) {
        try {
            if (dialog instanceof android.app.Dialog) {
                android.view.Window w = ((android.app.Dialog) dialog).getWindow();
                if (w != null) {
                    applyTo(w.getDecorView());
                }
            }
        } catch (Throwable ignored) {
        }
    }

    /** A appeler juste apres setContentView() d'une activite. */
    public static void applyActivity(Context ctx) {
        if (!(ctx instanceof Activity)) {
            return;
        }
        try {
            View content = ((Activity) ctx).findViewById(android.R.id.content);
            applyTo(content);
        } catch (Throwable ignored) {
        }
    }
}
