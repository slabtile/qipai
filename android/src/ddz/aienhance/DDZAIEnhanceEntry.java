package ddz.aienhance;

import de.robv.android.xposed.IXposedHookLoadPackage;
import de.robv.android.xposed.XC_MethodHook;
import de.robv.android.xposed.XposedBridge;
import de.robv.android.xposed.callbacks.XC_LoadPackage;

import java.lang.reflect.Field;
import java.lang.reflect.Method;
import java.util.Collections;
import java.util.IdentityHashMap;
import java.util.List;
import java.util.Set;

/**
 * LSPosed entry point. It injects a small, pass-through JavaScript strategy
 * hook immediately before the target ModuleInGameBase bundle is evaluated.
 */
public final class DDZAIEnhanceEntry implements IXposedHookLoadPackage {
    private static final String TAG = "DDZAIEnhance";
    private static final String TARGET_PACKAGE = "com.tencent.mm";
    private static final Set<Object> INJECTED = Collections.newSetFromMap(
            new IdentityHashMap<Object, Boolean>());

    @Override
    public void handleLoadPackage(final XC_LoadPackage.LoadPackageParam lpparam) {
        if (lpparam == null || !TARGET_PACKAGE.equals(lpparam.packageName)) return;
        try {
            final Class<?> v8Class = Class.forName("com.eclipsesource.mmv8.V8", false, lpparam.classLoader);
            int hooked = 0;
            for (final Method method : v8Class.getDeclaredMethods()) {
                if (!"r".equals(method.getName())) continue;
                Class<?>[] types = method.getParameterTypes();
                if (types.length != 3 || !List.class.isAssignableFrom(types[0])) continue;
                try {
                    XposedBridge.hookMethod(method, new XC_MethodHook() {
                        @Override
                        protected void beforeHookedMethod(MethodHookParam param) {
                            try {
                                if (param.thisObject == null || param.args == null || param.args.length == 0) return;
                                String target = findModuleInGameBase(param.args[0]);
                                if (target != null) injectPrelude(param.thisObject, target);
                            } catch (Throwable t) {
                                log("batch_probe_error " + shortError(t));
                            }
                        }
                    });
                    hooked++;
                } catch (Throwable t) {
                    log("hook_r_failed " + method + " " + shortError(t));
                }
            }
            log("module_loaded process=" + String.valueOf(lpparam.processName) + " v8_r_hooks=" + hooked);
        } catch (Throwable t) {
            log("load_package_error " + shortError(t));
        }
    }

    private static String findModuleInGameBase(Object value) {
        if (!(value instanceof List)) return null;
        List<?> list = (List<?>) value;
        int count = Math.min(list.size(), 80);
        for (int i = 0; i < count; i++) {
            Object item = list.get(i);
            if (item == null) continue;
            Object scriptName = readField(item, "scriptName");
            Object cacheKey = readField(item, "cacheKey");
            Object scriptFd = readField(item, "scriptWxaFd");
            Object pkgPath = scriptFd == null ? null : readField(scriptFd, "wxaPkgPath");
            Object fileName = scriptFd == null ? null : readField(scriptFd, "wxaFileName");
            String probe = String.valueOf(scriptName) + "|" + String.valueOf(cacheKey)
                    + "|" + String.valueOf(pkgPath) + "|" + String.valueOf(fileName);
            if (probe.contains("ModuleInGameBase")) return "index=" + i + " " + probe;
        }
        return null;
    }

    private static Object readField(Object target, String name) {
        if (target == null) return null;
        Class<?> type = target.getClass();
        while (type != null) {
            try {
                Field field = type.getDeclaredField(name);
                field.setAccessible(true);
                return field.get(target);
            } catch (Throwable ignored) {
                type = type.getSuperclass();
            }
        }
        return null;
    }

    private static void injectPrelude(final Object v8, String target) {
        synchronized (INJECTED) {
            if (INJECTED.contains(v8)) return;
            INJECTED.add(v8);
        }
        try {
            Method execute = null;
            for (Method method : v8.getClass().getMethods()) {
                Class<?>[] p = method.getParameterTypes();
                if ("t".equals(method.getName()) && p.length == 7
                        && p[0] == String.class
                        && p[6].getName().endsWith("ExecuteDetails")) {
                    execute = method;
                    break;
                }
            }
            if (execute == null) throw new NoSuchMethodException("V8.t(String,...,ExecuteDetails)");
            String js = AIEnhancePrelude.JS;
            Object result = execute.invoke(v8, js, null, Integer.valueOf(0),
                    "ddz_ai_enhance_prelude.js", null, Integer.valueOf(0), null);
            log("prelude_injected target=" + truncate(target, 180) + " result=" + truncate(String.valueOf(result), 180));
        } catch (Throwable t) {
            synchronized (INJECTED) { INJECTED.remove(v8); }
            log("prelude_inject_failed " + shortError(t));
        }
    }

    private static String shortError(Throwable t) {
        try {
            Throwable cause = t.getCause() == null ? t : t.getCause();
            String value = cause.getClass().getSimpleName() + ":" + String.valueOf(cause.getMessage());
            return truncate(value, 240);
        } catch (Throwable ignored) {
            return "unknown";
        }
    }

    private static String truncate(String value, int max) {
        if (value == null) return "";
        return value.length() <= max ? value : value.substring(0, max) + "...";
    }

    private static void log(String value) {
        try { XposedBridge.log("[DDZAI] " + value); } catch (Throwable ignored) {}
    }
}
