package via.android.protection.ui;

import java.util.ArrayList;
import java.util.List;

/** Buffer thread-safe des lignes de log du build. */
public final class BuildLog {

    private static final ArrayList<String> LINES = new ArrayList<String>();
    private static final Object LOCK = new Object();
    private static int version = 0;

    private BuildLog() {
    }

    public static void clear() {
        synchronized (LOCK) {
            LINES.clear();
            version++;
        }
    }

    public static void log(String line) {
        if (line == null) {
            return;
        }
        synchronized (LOCK) {
            LINES.add(line);
            version++;
        }
    }

    public static int version() {
        synchronized (LOCK) {
            return version;
        }
    }

    public static List<String> snapshot() {
        synchronized (LOCK) {
            return new ArrayList<String>(LINES);
        }
    }
}
