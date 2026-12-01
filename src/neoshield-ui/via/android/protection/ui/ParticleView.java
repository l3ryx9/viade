package via.android.protection.ui;

import android.content.Context;
import android.graphics.Canvas;
import android.graphics.Color;
import android.graphics.Paint;
import android.os.SystemClock;
import android.util.AttributeSet;
import android.view.View;

import java.util.Random;

/** Fond noir anime de particules bleues. */
public class ParticleView extends View {

    private static final int COUNT = 70;

    private final Paint paint = new Paint(Paint.ANTI_ALIAS_FLAG);
    private final float[] px;
    private final float[] py;
    private final float[] radius;
    private final float[] vx;
    private final float[] vy;
    private final float[] phase;
    private final int[] colors;
    private boolean running = false;
    private long lastT = 0;

    public ParticleView(Context c) {
        this(c, null);
    }

    public ParticleView(Context c, AttributeSet a) {
        this(c, a, 0);
    }

    public ParticleView(Context c, AttributeSet a, int d) {
        super(c, a, d);
        setBackgroundColor(Color.BLACK);
        Random rnd = new Random(20261130);
        px = new float[COUNT];
        py = new float[COUNT];
        radius = new float[COUNT];
        vx = new float[COUNT];
        vy = new float[COUNT];
        phase = new float[COUNT];
        colors = new int[COUNT];
        for (int i = 0; i < COUNT; i++) {
            px[i] = rnd.nextFloat();
            py[i] = rnd.nextFloat();
            radius[i] = 1.2f + rnd.nextFloat() * 3.2f;
            vx[i] = (rnd.nextFloat() - 0.5f) * 0.035f;
            vy[i] = -(0.012f + rnd.nextFloat() * 0.05f);
            phase[i] = rnd.nextFloat() * 6.283f;
            int g = rnd.nextInt(3);
            colors[i] = g == 0 ? 0xFF4DA3FF : (g == 1 ? 0xFF1E90FF : 0xFF00E5FF);
        }
        paint.setStyle(Paint.Style.FILL);
    }

    @Override
    protected void onAttachedToWindow() {
        super.onAttachedToWindow();
        running = true;
        lastT = 0;
        postInvalidateOnAnimation();
    }

    @Override
    protected void onDetachedFromWindow() {
        running = false;
        super.onDetachedFromWindow();
    }

    @Override
    protected void onDraw(Canvas canvas) {
        int w = getWidth();
        int h = getHeight();
        if (w <= 0 || h <= 0) {
            return;
        }
        long now = SystemClock.uptimeMillis();
        float dt = lastT == 0 ? 0.016f : Math.min(0.05f, (now - lastT) / 1000f);
        lastT = now;

        for (int i = 0; i < COUNT; i++) {
            px[i] += vx[i] * dt;
            py[i] += vy[i] * dt;
            if (px[i] < -0.05f) {
                px[i] = 1.05f;
            } else if (px[i] > 1.05f) {
                px[i] = -0.05f;
            }
            if (py[i] < -0.05f) {
                py[i] = 1.05f;
            } else if (py[i] > 1.05f) {
                py[i] = -0.05f;
            }
            phase[i] += dt * (0.5f + (i % 6) * 0.13f);
            float a = 0.22f + 0.55f * (0.5f + 0.5f * (float) Math.sin(phase[i]));
            float x = px[i] * w;
            float y = py[i] * h;

            paint.setColor(colors[i]);
            paint.setAlpha((int) (a * 55));
            canvas.drawCircle(x, y, radius[i] * 3.2f, paint);

            paint.setAlpha((int) (a * 255));
            canvas.drawCircle(x, y, radius[i], paint);
        }
        if (running) {
            postInvalidateOnAnimation();
        }
    }
}
