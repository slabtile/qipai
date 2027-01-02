package ddz.aienhance;

import android.util.Log;

import de.robv.android.xposed.IXposedHookLoadPackage;
import de.robv.android.xposed.XC_MethodHook;
import de.robv.android.xposed.XposedBridge;
import de.robv.android.xposed.callbacks.XC_LoadPackage;

import java.lang.ref.WeakReference;
import java.lang.reflect.Field;
import java.lang.reflect.InvocationTargetException;
import java.lang.reflect.Method;
import java.lang.reflect.Modifier;
import java.util.ArrayList;
import java.util.Collections;
import java.util.List;
import java.util.Map;
import java.util.Set;
import java.util.WeakHashMap;
import java.util.concurrent.atomic.AtomicInteger;

/**
 * LSPosed entry point v2. Hooks V8 batch evaluation and injects the JS
 * prelude right before the target ModuleInGameBase bundle is evaluated.
 * Every stage is logged with a searchable [DDZAI][BOOT|V8|BATCH|INJECT] prefix.
 */
public final class DDZAIEnhanceEntry implements IXposedHookLoadPackage {
    private static final String TARGET_PACKAGE = "com.tencent.mm";
    private static final String LOGCAT_TAG = "DDZAI";
    private static final String V8_CLASS_NAME = "com.eclipsesource.mmv8.V8";
    private static final int MAX_LOGS = 4000;
    private static final int MAX_BATCH_DETAIL_LOGS = 300;
    private static final int MAX_BATCH_HIT_LOGS = 16;
    private static final int MAX_ITEMS_IN_SUMMARY = 12;
    private static final int SCRIPT_TEXT_HEAD = 120;

    // mmv8 V8 instances must never be hashed: V8/V8Object.hashCode() calls the
    // native _identityHash, which crashes with SIGSEGV on this WeChat build when
    // invoked from a hooked batch (device tombstone 2027-01-01, JSRuntimeLooper).
    // Track V8 instances with WeakReference identity lists instead of WeakHashMap.
    private static final List<WeakReference<Object>> INJECTED = new ArrayList<WeakReference<Object>>();
    private static final List<Object[]> INJECT_ATTEMPTS = new ArrayList<Object[]>();
    private static final Set<Class<?>> HOOKED_V8_CLASSES = Collections.newSetFromMap(new WeakHashMap<Class<?>, Boolean>());
    private static final Map<Class<?>, Field[]> FIELD_CACHE = Collections.synchronizedMap(new WeakHashMap<Class<?>, Field[]>());
    private static final Map<Class<?>, String> FIELD_NAME_CACHE = Collections.synchronizedMap(new WeakHashMap<Class<?>, String>());

    private static final AtomicInteger LOG_COUNT = new AtomicInteger(0);
    private static final AtomicInteger BATCH_COUNT = new AtomicInteger(0);
    private static final AtomicInteger BATCH_PLAIN_LOGGED = new AtomicInteger(0);
    private static final AtomicInteger BATCH_HIT_LOGGED = new AtomicInteger(0);
    private static final AtomicInteger FALLBACK_LOGGED = new AtomicInteger(0);
    private static final AtomicInteger NOT_FOUND_LOGS = new AtomicInteger(0);
    private static final AtomicInteger ALREADY_LOGS = new AtomicInteger(0);

    @Override
    public void handleLoadPackage(final XC_LoadPackage.LoadPackageParam lpparam) {
        if (lpparam == null || !TARGET_PACKAGE.equals(lpparam.packageName)) return;
        final String proc = String.valueOf(lpparam.processName);
        try {
            ClassLoader cl = lpparam.classLoader;
            log("BOOT", "module_loaded v2 process=" + proc + " classLoader=" + describeLoader(cl));
            boolean v8Found = hookV8InLoader(cl, proc, "lpparam");
            if (!v8Found) {
                ClassLoader ctxCl = null;
                try { ctxCl = Thread.currentThread().getContextClassLoader(); } catch (Throwable ignored) {}
                if (ctxCl != null && ctxCl != cl) v8Found = hookV8InLoader(ctxCl, proc, "context");
            }
            // WeChat appbrand mini-game JS runs on a second V8 copy loaded by the
            // activity's DelegateLastClassLoader, so always watch app/activity loaders.
            installLoaderFallback(proc);
        } catch (Throwable t) {
            log("BOOT", "load_package_error process=" + proc + " error=" + shortError(t) + " stack=" + stackHead(t, 4));
        }
    }

    private static boolean hookV8InLoader(final ClassLoader cl, final String proc, final String source) {
        if (cl == null) {
            log("V8", "classloader_null source=" + source + " process=" + proc);
            return false;
        }
        Class<?> v8Class;
        try {
            v8Class = Class.forName(V8_CLASS_NAME, false, cl);
        } catch (Throwable t) {
            if (NOT_FOUND_LOGS.incrementAndGet() <= 3) {
                log("V8", "v8_class_not_found source=" + source + " process=" + proc
                        + " classLoader=" + describeLoader(cl) + " error=" + shortError(t));
            }
            return false;
        }
        synchronized (HOOKED_V8_CLASSES) {
            if (HOOKED_V8_CLASSES.contains(v8Class)) {
                if (ALREADY_LOGS.incrementAndGet() <= 2) {
                    log("V8", "v8_already_hooked source=" + source + " process=" + proc + " classLoader=" + describeLoader(cl));
                }
                return true;
            }
            HOOKED_V8_CLASSES.add(v8Class);
        }
        log("V8", "v8_class_found source=" + source + " process=" + proc
                + " classLoader=" + describeLoader(cl) + " v8ClassLoader=" + describeLoader(v8Class.getClassLoader()));
        try {
            Method[] methods = v8Class.getDeclaredMethods();
            int rCandidates = 0;
            for (int i = 0; i < methods.length; i++) {
                Method m = methods[i];
                if (!"r".equals(m.getName())) continue;
                rCandidates++;
                log("V8", "candidate_r " + describeMethod(m));
            }
            int hooked = 0;
            for (int i = 0; i < methods.length; i++) {
                final Method m = methods[i];
                if (!"r".equals(m.getName())) continue;
                Class<?>[] pt;
                try { pt = m.getParameterTypes(); } catch (Throwable t) { continue; }
                if (pt.length != 3 || !List.class.isAssignableFrom(pt[0])) continue;
                try {
                    XposedBridge.hookMethod(m, new XC_MethodHook() {
                        @Override
                        protected void beforeHookedMethod(MethodHookParam param) {
                            onBatch(param, proc);
                        }
                    });
                    hooked++;
                    log("V8", "hook_r_ok " + describeMethod(m));
                } catch (Throwable t) {
                    log("V8", "hook_r_failed " + describeMethod(m) + " error=" + shortError(t));
                }
            }
            log("V8", "v8_scan_summary process=" + proc + " declared=" + methods.length
                    + " r_candidates=" + rCandidates + " v8_r_hooks=" + hooked);
            return true;
        } catch (Throwable t) {
            synchronized (HOOKED_V8_CLASSES) { HOOKED_V8_CLASSES.remove(v8Class); }
            log("V8", "v8_scan_error process=" + proc + " error=" + shortError(t) + " stack=" + stackHead(t, 4));
            return false;
        }
    }

    private static void installLoaderFallback(final String proc) {
        try {
            int n = 0;
            n += hookByName(Class.forName("android.app.Instrumentation"), "callApplicationOnCreate", proc, "instrumentation");
            n += hookByName(Class.forName("android.app.Activity"), "onCreate", proc, "activity");
            log("V8", "loader_fallback_installed process=" + proc + " hooks=" + n);
        } catch (Throwable t) {
            log("V8", "loader_fallback_failed process=" + proc + " error=" + shortError(t));
        }
    }

    private static int hookByName(Class<?> cls, final String methodName, final String proc, final String tag) {
        int hooked = 0;
        try {
            Method[] methods = cls.getDeclaredMethods();
            for (int i = 0; i < methods.length; i++) {
                final Method m = methods[i];
                if (!methodName.equals(m.getName())) continue;
                try {
                    XposedBridge.hookMethod(m, new XC_MethodHook() {
                        @Override
                        protected void beforeHookedMethod(MethodHookParam param) {
                            try {
                                if (param == null) return;
                                if (param.args != null && param.args.length > 0 && param.args[0] != null) {
                                    ClassLoader argCl = param.args[0].getClass().getClassLoader();
                                    if (argCl != null) hookV8InLoader(argCl, proc, tag + "_arg");
                                }
                                if (param.thisObject != null) {
                                    ClassLoader selfCl = param.thisObject.getClass().getClassLoader();
                                    if (selfCl != null) hookV8InLoader(selfCl, proc, tag + "_self");
                                }
                            } catch (Throwable ignored) {}
                        }
                    });
                    hooked++;
                } catch (Throwable ignored) {}
            }
        } catch (Throwable ignored) {}
        return hooked;
    }

    private static final class TargetHit {
        final int index;
        final String field;
        final String value;
        TargetHit(int index, String field, String value) {
            this.index = index;
            this.field = field;
            this.value = value;
        }
    }

    private static void onBatch(XC_MethodHook.MethodHookParam param, String proc) {
        try {
            int call = BATCH_COUNT.incrementAndGet();
            Object v8 = param == null ? null : param.thisObject;
            Object[] args = param == null ? null : param.args;
            if (v8 == null || args == null || args.length == 0) {
                notePlainBatch("call#" + call + " process=" + proc + " skip=empty_param v8=" + typeName(v8)
                        + " argc=" + (args == null ? 0 : args.length));
                return;
            }
            Object batch = args[0];
            if (!(batch instanceof List)) {
                notePlainBatch("call#" + call + " process=" + proc + " argc=" + args.length
                        + " batch=not_list type=" + typeName(batch));
                return;
            }
            List<?> list = (List<?>) batch;
            TargetHit hit = null;
            try {
                hit = findTarget(list);
            } catch (Throwable t) {
                log("BATCH", "find_target_error process=" + proc + " error=" + shortError(t) + " stack=" + stackHead(t, 3));
            }
            boolean plainSlot = BATCH_PLAIN_LOGGED.get() < MAX_BATCH_DETAIL_LOGS;
            boolean hitSlot = hit != null && BATCH_HIT_LOGGED.get() < MAX_BATCH_HIT_LOGS;
            if (plainSlot || hitSlot) {
                if (plainSlot) BATCH_PLAIN_LOGGED.incrementAndGet();
                if (hitSlot) BATCH_HIT_LOGGED.incrementAndGet();
                String summary;
                try {
                    summary = summarizeBatch(list);
                } catch (Throwable t) {
                    summary = "summary_error=" + shortError(t);
                }
                String line = "call#" + call + " process=" + proc + " argc=" + args.length + " size=" + list.size()
                        + " " + summary
                        + (hit != null ? " TARGET index=" + hit.index + " field=" + hit.field + " value=" + trunc(sanitize(hit.value), 160) : " target=none");
                log("BATCH", trunc(line, 1900));
            }
            if (hit != null) {
                injectPrelude(v8, proc, hit, "target_batch");
            } else {
                // On WeChat 8.0.81 / wxapkg 485 the mini-game Unity module scripts are
                // no longer delivered through V8.r batches, so inject once per V8
                // instance at the first script batch of the game flow instead.
                injectPrelude(v8, proc, new TargetHit(-1, "first_batch", "size=" + list.size()), "first_batch");
            }
        } catch (Throwable t) {
            log("BATCH", "probe_error process=" + proc + " error=" + shortError(t) + " stack=" + stackHead(t, 4));
        }
    }

    private static void notePlainBatch(String line) {
        if (BATCH_PLAIN_LOGGED.get() >= MAX_BATCH_DETAIL_LOGS) return;
        BATCH_PLAIN_LOGGED.incrementAndGet();
        log("BATCH", trunc(line, 1200));
    }

    private static String summarizeBatch(List<?> list) {
        StringBuilder sb = new StringBuilder(512);
        int size = list.size();
        Object first = null;
        if (size > 0) {
            try { first = list.get(0); } catch (Throwable ignored) {}
        }
        if (first != null) {
            sb.append("elemClass=").append(first.getClass().getName());
            sb.append(" fields={").append(visibleFieldNames(first.getClass())).append("}");
        } else {
            sb.append("elemClass=null_or_empty");
        }
        int n = Math.min(size, MAX_ITEMS_IN_SUMMARY);
        for (int i = 0; i < n; i++) {
            Object item;
            try { item = list.get(i); } catch (Throwable t) { continue; }
            sb.append(" | #").append(i).append(' ');
            if (item == null) {
                sb.append("null");
                continue;
            }
            sb.append("name=").append(trunc(sanitize(safeString(fieldValue(item, "scriptName"))), 100));
            sb.append(",ck=").append(trunc(sanitize(safeString(fieldValue(item, "cacheKey"))), 80));
            Object type = fieldValue(item, "scriptType");
            if (type != null) sb.append(",type=").append(trunc(sanitize(safeString(type)), 24));
            Object fd = fieldValue(item, "scriptWxaFd");
            if (fd != null) {
                sb.append(",pkg=").append(trunc(sanitize(safeString(fieldValue(fd, "wxaPkgPath"))), 100));
                sb.append(",file=").append(trunc(sanitize(safeString(fieldValue(fd, "wxaFileName"))), 80));
            }
            Object txt = fieldValue(item, "scriptText");
            if (txt instanceof String) {
                String s = (String) txt;
                sb.append(",text(len=").append(s.length()).append(",head=").append(trunc(sanitize(s), SCRIPT_TEXT_HEAD)).append(")");
            }
        }
        if (size > n) sb.append(" | ...+").append(size - n);
        return sb.toString();
    }

    private static TargetHit findTarget(List<?> list) {
        int size = list.size();
        for (int i = 0; i < size; i++) {
            Object item;
            try { item = list.get(i); } catch (Throwable t) { continue; }
            if (item == null) continue;
            Field[] fields = allFields(item.getClass());
            for (int f = 0; f < fields.length; f++) {
                Field field = fields[f];
                Object value;
                try { value = field.get(item); } catch (Throwable t) { continue; }
                String name = field.getName();
                if (value instanceof String) {
                    String s = (String) value;
                    if (isStrongNameField(name) && s.contains("ModuleInGameBase")) {
                        return new TargetHit(i, name, s);
                    }
                    if ("scriptText".equals(name) && s.contains("ModuleInGameBase/game.js")) {
                        return new TargetHit(i, name, s);
                    }
                } else if (value != null && "scriptWxaFd".equals(name)) {
                    Field[] nested = allFields(value.getClass());
                    for (int g = 0; g < nested.length; g++) {
                        Field nf = nested[g];
                        String nn = nf.getName();
                        if (!isStrongNameField(nn)) continue;
                        Object nv;
                        try { nv = nf.get(value); } catch (Throwable t) { continue; }
                        if (nv instanceof String && ((String) nv).contains("ModuleInGameBase")) {
                            return new TargetHit(i, "scriptWxaFd." + nn, (String) nv);
                        }
                    }
                }
            }
        }
        return null;
    }

    private static boolean isStrongNameField(String name) {
        return "scriptName".equals(name) || "cacheKey".equals(name)
                || "wxaPkgPath".equals(name) || "wxaFileName".equals(name)
                || "scriptPath".equals(name) || "fileName".equals(name) || "pkgPath".equals(name);
    }

    private static void injectPrelude(Object v8, String proc, TargetHit hit, String trigger) {
        if (isInjected(v8)) return;
        markInjected(v8);
        int attempts = bumpInjectAttempts(v8);
        try {
            Method execute = findExecuteMethod(v8.getClass());
            if (execute == null) {
                if (shouldLogAttempt(attempts)) {
                    log("INJECT", "prelude_inject_failed reason=execute_method_missing attempt=" + attempts
                            + " process=" + proc + " trigger=" + trigger + " v8Class=" + v8.getClass().getName()
                            + " t_candidates=[" + describeCandidates(v8.getClass(), "t") + "]");
                }
                unmarkInjected(v8);
                return;
            }
            String js = AIEnhancePrelude.JS;
            // Seven-argument V8.t(String, ..., ...ExecuteDetails) shape verified on
            // WeChat 8.0.81 / Android 13 by the Stage222 P3 device capture and by
            // the v2 probe run (V8.t evaluated WXConfig bootstrap scripts).
            Object result = execute.invoke(v8, js, null, Integer.valueOf(0),
                    "ddz_ai_enhance_prelude.js", null, Integer.valueOf(0), null);
            log("INJECT", "prelude_injected attempt=" + attempts + " process=" + proc
                    + " trigger=" + trigger
                    + " targetIndex=" + hit.index + " matchedField=" + hit.field
                    + " execute=" + describeMethod(execute)
                    + " result=" + trunc(sanitize(String.valueOf(result)), 300));
        } catch (Throwable t) {
            unmarkInjected(v8);
            Throwable cause = unwrap(t);
            if (shouldLogAttempt(attempts)) {
                log("INJECT", "prelude_inject_failed attempt=" + attempts + " process=" + proc
                        + " trigger=" + trigger + " targetIndex=" + hit.index + " error=" + shortError(t)
                        + " stack=" + stackHead(cause, 5));
            }
        }
    }

    private static Method findExecuteMethod(Class<?> v8Class) {
        Method[] methods;
        try { methods = v8Class.getMethods(); } catch (Throwable t) { return null; }
        for (int i = 0; i < methods.length; i++) {
            Method m = methods[i];
            if (!"t".equals(m.getName())) continue;
            Class<?>[] pt;
            try { pt = m.getParameterTypes(); } catch (Throwable t) { continue; }
            if (pt.length == 7 && pt[0] == String.class && pt[6].getName().endsWith("ExecuteDetails")) {
                return m;
            }
        }
        return null;
    }

    private static String describeCandidates(Class<?> cls, String name) {
        StringBuilder sb = new StringBuilder();
        int count = 0;
        try {
            Method[] methods = cls.getDeclaredMethods();
            for (int i = 0; i < methods.length && count < 12; i++) {
                Method m = methods[i];
                if (!name.equals(m.getName())) continue;
                if (count > 0) sb.append(" ; ");
                sb.append(describeMethod(m));
                count++;
            }
        } catch (Throwable ignored) {}
        if (count == 0) sb.append("none");
        return sb.toString();
    }

    private static boolean shouldLogAttempt(int attempts) {
        return attempts <= 5 || attempts % 10 == 0;
    }

    private static int bumpInjectAttempts(Object v8) {
        synchronized (INJECT_ATTEMPTS) {
            for (int i = INJECT_ATTEMPTS.size() - 1; i >= 0; i--) {
                Object[] entry = INJECT_ATTEMPTS.get(i);
                Object ref = ((WeakReference<?>) entry[0]).get();
                if (ref == null) {
                    INJECT_ATTEMPTS.remove(i);
                    continue;
                }
                if (ref == v8) {
                    int next = ((Integer) entry[1]).intValue() + 1;
                    entry[1] = Integer.valueOf(next);
                    return next;
                }
            }
            INJECT_ATTEMPTS.add(new Object[]{new WeakReference<Object>(v8), Integer.valueOf(1)});
            return 1;
        }
    }

    private static boolean isInjected(Object v8) {
        synchronized (INJECTED) {
            for (int i = INJECTED.size() - 1; i >= 0; i--) {
                Object ref = INJECTED.get(i).get();
                if (ref == null) {
                    INJECTED.remove(i);
                    continue;
                }
                if (ref == v8) return true;
            }
            return false;
        }
    }

    private static void markInjected(Object v8) {
        synchronized (INJECTED) {
            for (int i = INJECTED.size() - 1; i >= 0; i--) {
                Object ref = INJECTED.get(i).get();
                if (ref == null) INJECTED.remove(i);
                else if (ref == v8) return;
            }
            INJECTED.add(new WeakReference<Object>(v8));
        }
    }

    private static void unmarkInjected(Object v8) {
        synchronized (INJECTED) {
            for (int i = INJECTED.size() - 1; i >= 0; i--) {
                Object ref = INJECTED.get(i).get();
                if (ref == null || ref == v8) INJECTED.remove(i);
            }
        }
    }

    private static Object fieldValue(Object target, String name) {
        if (target == null) return null;
        Field[] fields = allFields(target.getClass());
        for (int i = 0; i < fields.length; i++) {
            Field f = fields[i];
            if (!f.getName().equals(name)) continue;
            try { return f.get(target); } catch (Throwable t) { return null; }
        }
        return null;
    }

    private static Field[] allFields(Class<?> cls) {
        if (cls == null) return new Field[0];
        Field[] cached = FIELD_CACHE.get(cls);
        if (cached != null) return cached;
        List<Field> out = new ArrayList<Field>();
        Class<?> t = cls;
        int guard = 0;
        while (t != null && t != Object.class && guard++ < 12) {
            try {
                Field[] fs = t.getDeclaredFields();
                for (int i = 0; i < fs.length; i++) {
                    Field f = fs[i];
                    if (Modifier.isStatic(f.getModifiers())) continue;
                    try { f.setAccessible(true); } catch (Throwable ignored) {}
                    out.add(f);
                }
            } catch (Throwable ignored) {}
            t = t.getSuperclass();
        }
        Field[] arr = out.toArray(new Field[out.size()]);
        FIELD_CACHE.put(cls, arr);
        return arr;
    }

    private static String visibleFieldNames(Class<?> cls) {
        String cached = FIELD_NAME_CACHE.get(cls);
        if (cached != null) return cached;
        StringBuilder sb = new StringBuilder();
        Field[] fields = allFields(cls);
        int n = Math.min(fields.length, 48);
        for (int i = 0; i < n; i++) {
            if (i > 0) sb.append(',');
            sb.append(fields[i].getName());
        }
        if (fields.length > n) sb.append(",+").append(fields.length - n);
        String out = sb.toString();
        FIELD_NAME_CACHE.put(cls, out);
        return out;
    }

    private static String safeString(Object o) {
        if (o == null) return "null";
        try { return String.valueOf(o); } catch (Throwable t) { return "?"; }
    }

    private static String typeName(Object o) {
        return o == null ? "null" : o.getClass().getName();
    }

    private static String describeLoader(ClassLoader cl) {
        if (cl == null) return "null";
        try {
            return cl.getClass().getName() + "@" + Integer.toHexString(System.identityHashCode(cl));
        } catch (Throwable t) {
            return "?";
        }
    }

    private static String describeMethod(Method m) {
        if (m == null) return "null";
        try {
            StringBuilder sb = new StringBuilder();
            sb.append(Modifier.toString(m.getModifiers()));
            sb.append(' ').append(m.getReturnType().getName());
            sb.append(' ').append(m.getDeclaringClass().getName()).append('.').append(m.getName());
            sb.append('(');
            Class<?>[] pt = m.getParameterTypes();
            for (int i = 0; i < pt.length; i++) {
                if (i > 0) sb.append(',');
                sb.append(pt[i].getName());
            }
            sb.append(')');
            return sb.toString();
        } catch (Throwable t) {
            return "?";
        }
    }

    private static Throwable unwrap(Throwable t) {
        Throwable c = t;
        int guard = 0;
        while (c instanceof InvocationTargetException && c.getCause() != null && guard++ < 4) {
            c = c.getCause();
        }
        return c;
    }

    private static String shortError(Throwable t) {
        try {
            Throwable cause = unwrap(t);
            String msg = cause.getMessage();
            return cause.getClass().getSimpleName() + ":" + trunc(sanitize(String.valueOf(msg)), 160);
        } catch (Throwable ignored) {
            return "unknown";
        }
    }

    private static String stackHead(Throwable t, int maxFrames) {
        try {
            Throwable cause = unwrap(t);
            StringBuilder sb = new StringBuilder();
            sb.append(cause.getClass().getName());
            StackTraceElement[] st = cause.getStackTrace();
            if (st != null) {
                int n = Math.min(st.length, maxFrames);
                for (int i = 0; i < n; i++) {
                    sb.append(" <- ").append(st[i].getClassName()).append('.').append(st[i].getMethodName());
                }
            }
            return trunc(sb.toString(), 400);
        } catch (Throwable ignored) {
            return "?";
        }
    }

    private static String trunc(String s, int max) {
        if (s == null) return "null";
        return s.length() <= max ? s : s.substring(0, max) + "...";
    }

    private static String sanitize(String s) {
        if (s == null) return "null";
        StringBuilder sb = new StringBuilder(s.length());
        int n = Math.min(s.length(), 2000);
        for (int i = 0; i < n; i++) {
            char ch = s.charAt(i);
            sb.append(ch >= 32 && ch < 127 ? ch : ' ');
        }
        return sb.toString();
    }

    private static void log(String channel, String message) {
        try {
            if (LOG_COUNT.incrementAndGet() > MAX_LOGS) return;
            String line = "[DDZAI][" + channel + "] " + message;
            try { XposedBridge.log(line); } catch (Throwable ignored) {}
            try { Log.i(LOGCAT_TAG, line); } catch (Throwable ignored) {}
        } catch (Throwable ignored) {}
    }
}
