package via.android.protection.ui;

import android.app.Activity;
import android.content.Context;
import android.graphics.Color;
import android.os.Handler;
import android.os.Looper;
import android.util.AttributeSet;
import android.view.Gravity;
import android.view.View;
import android.widget.LinearLayout;
import android.widget.ScrollView;
import android.widget.TextView;

/** Page « logs du build » ouverte au lancement du Build. */
public class BuildLogPage extends LinearLayout {

    private TextView status;
    private TextView logView;
    private ScrollView scroll;
    private final Handler handler = new Handler(Looper.getMainLooper());
    private int shownVersion = -1;

    private final Runnable tick = new Runnable() {
        @Override
        public void run() {
            try {
                refresh();
            } catch (Throwable ignored) {
            }
            handler.postDelayed(this, 300);
        }
    };

    private int dp(int v) {
        float d = getResources().getDisplayMetrics().density;
        return (int) (v * d + 0.5f);
    }

    public BuildLogPage(Context c) {
        this(c, null);
    }

    public BuildLogPage(Context c, AttributeSet a) {
        this(c, a, 0);
    }

    public BuildLogPage(Context c, AttributeSet a, int d) {
        super(c, a, d);
        setOrientation(VERTICAL);
        setBackgroundColor(0xF2000000);
        setPadding(dp(20), dp(28), dp(20), dp(18));

        TextView title = new TextView(c);
        title.setText("NEOSHIELD  ·  BUILD");
        title.setTextColor(Color.WHITE);
        title.setTextSize(21);
        title.setGravity(Gravity.CENTER);
        addView(title, new LayoutParams(LayoutParams.MATCH_PARENT, LayoutParams.WRAP_CONTENT));

        status = new TextView(c);
        status.setTextColor(0xFF4DA3FF);
        status.setTextSize(12);
        status.setGravity(Gravity.CENTER);
        LinearLayout.LayoutParams slp = new LayoutParams(LayoutParams.MATCH_PARENT, LayoutParams.WRAP_CONTENT);
        slp.topMargin = dp(8);
        slp.bottomMargin = dp(12);
        addView(status, slp);

        scroll = new ScrollView(c);
        logView = new TextView(c);
        logView.setTextColor(0xFF9BE7FF);
        logView.setTextSize(11);
        logView.setLineSpacing(dp(3), 1f);
        scroll.addView(logView, new LayoutParams(LayoutParams.MATCH_PARENT, LayoutParams.WRAP_CONTENT));
        addView(scroll, new LayoutParams(LayoutParams.MATCH_PARENT, 0, 1f));

        TextView back = new TextView(c);
        back.setText("◀   BACK");
        back.setTextColor(Color.WHITE);
        back.setTextSize(14);
        back.setGravity(Gravity.CENTER);
        back.setBackgroundColor(0xFF1565C0);
        back.setPadding(dp(14), dp(15), dp(14), dp(15));
        LinearLayout.LayoutParams blp = new LayoutParams(LayoutParams.MATCH_PARENT, LayoutParams.WRAP_CONTENT);
        blp.topMargin = dp(14);
        back.setOnClickListener(new OnClickListener() {
            @Override
            public void onClick(View v) {
                close();
            }
        });
        addView(back, blp);

        status.setText("Sortie : " + BuildUi.outDir());
        NeoFont.applyTo(this);
    }

    private void close() {
        Context c = getContext();
        if (!(c instanceof Activity)) {
            return;
        }
        Activity a = (Activity) c;
        try {
            int pg = a.getResources().getIdentifier("buildLogPage", "id", a.getPackageName());
            int mc = a.getResources().getIdentifier("mainContent", "id", a.getPackageName());
            if (pg != 0) {
                View v = a.findViewById(pg);
                if (v != null) {
                    v.setVisibility(GONE);
                }
            }
            if (mc != 0) {
                View v = a.findViewById(mc);
                if (v != null) {
                    v.setVisibility(VISIBLE);
                }
            }
        } catch (Throwable ignored) {
        }
    }

    @Override
    protected void onAttachedToWindow() {
        super.onAttachedToWindow();
        shownVersion = -1;
        handler.post(tick);
    }

    @Override
    protected void onDetachedFromWindow() {
        handler.removeCallbacks(tick);
        super.onDetachedFromWindow();
    }

    private void refresh() {
        int v = BuildLog.version();
        if (v == shownVersion) {
            return;
        }
        shownVersion = v;
        StringBuilder sb = new StringBuilder();
        for (String line : BuildLog.snapshot()) {
            sb.append(line).append('\n');
        }
        logView.setText(sb.length() == 0 ? "..." : sb.toString());
        scroll.post(new Runnable() {
            @Override
            public void run() {
                scroll.fullScroll(View.FOCUS_DOWN);
            }
        });
    }
}
