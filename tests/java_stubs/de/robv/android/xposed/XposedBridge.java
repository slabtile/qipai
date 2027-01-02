package de.robv.android.xposed;

import java.lang.reflect.InvocationTargetException;
import java.lang.reflect.Member;
import java.lang.reflect.Method;
import java.util.ArrayList;
import java.util.Collections;
import java.util.HashMap;
import java.util.List;
import java.util.Map;

/** JVM test double for the Xposed bridge: records hooks, logs and dispatches before-hooks. */
public final class XposedBridge {
    public static final List<String> LOGS = Collections.synchronizedList(new ArrayList<String>());
    private static final Map<Method, List<XC_MethodHook>> HOOKS = new HashMap<Method, List<XC_MethodHook>>();

    public static Object hookMethod(Member m, XC_MethodHook h) {
        if (!(m instanceof Method)) throw new IllegalArgumentException("only methods can be hooked in tests");
        Method method = (Method) m;
        List<XC_MethodHook> list = HOOKS.get(method);
        if (list == null) {
            list = new ArrayList<XC_MethodHook>();
            HOOKS.put(method, list);
        }
        list.add(h);
        return null;
    }

    public static void log(String s) {
        LOGS.add(String.valueOf(s));
    }

    public static int hookCount(Method m) {
        List<XC_MethodHook> list = HOOKS.get(m);
        return list == null ? 0 : list.size();
    }

    public static List<String> drainLogs() {
        synchronized (LOGS) {
            List<String> copy = new ArrayList<String>(LOGS);
            LOGS.clear();
            return copy;
        }
    }

    /** Simulates calling a hooked method: runs every before-hook, then the original body. */
    public static Object invokeHooked(Object thisObject, Method m, Object... args) throws Throwable {
        XC_MethodHook.MethodHookParam param = new XC_MethodHook.MethodHookParam();
        param.thisObject = thisObject;
        param.args = args;
        List<XC_MethodHook> list = HOOKS.get(m);
        if (list != null) {
            for (int i = 0; i < list.size(); i++) {
                list.get(i).callBefore(param);
            }
        }
        try {
            m.setAccessible(true);
            return m.invoke(thisObject, param.args);
        } catch (InvocationTargetException e) {
            throw e.getCause();
        }
    }
}
