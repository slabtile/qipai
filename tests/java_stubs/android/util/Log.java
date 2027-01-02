package android.util;

import java.util.ArrayList;
import java.util.Collections;
import java.util.List;

/** JVM test double for android.util.Log. */
public final class Log {
    public static final List<String> LINES = Collections.synchronizedList(new ArrayList<String>());

    public static int i(String tag, String msg) {
        LINES.add(tag + ": " + msg);
        return 0;
    }

    public static int w(String tag, String msg) {
        LINES.add(tag + ": " + msg);
        return 0;
    }

    public static int e(String tag, String msg) {
        LINES.add(tag + ": " + msg);
        return 0;
    }
}
