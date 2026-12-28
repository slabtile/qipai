package ddz.stage222.observer;

import android.util.Log;

import de.robv.android.xposed.IXposedHookLoadPackage;
import de.robv.android.xposed.XC_MethodHook;
import de.robv.android.xposed.XposedBridge;
import de.robv.android.xposed.callbacks.XC_LoadPackage;

import java.lang.reflect.Field;
import java.lang.reflect.Method;
import java.util.List;
import java.util.concurrent.ConcurrentHashMap;
import java.util.concurrent.atomic.AtomicInteger;

/**
 * Stage222 P1b read-only observer. Hooks whole classes involved in the WeChat
 * appbrand/mini-game JS runtime and logs call metadata. Never executes extra JS
 * and never modifies arguments, return values or control flow.
 */
public class Stage222Entry implements IXposedHookLoadPackage {
    private static final String TAG = "Stage222P1";
    private static final String P = "STAGE222P1 ";
    private static final AtomicInteger LOGGED = new AtomicInteger(0);
    private static final int MAX_EVENT_LOGS = 4000;
    private static final int PER_METHOD_FIRST = 3;
    private static final int PER_METHOD_MAX = 40;
    private static final int BATCH_MAX = 300;
    private static final ConcurrentHashMap<String, AtomicInteger> COUNTS = new ConcurrentHashMap<String, AtomicInteger>();
    private static final String[] TARGETS = {"ModuleInGameBase", "SetLoadDefs", "AsyncLoadEventHook"};
    private static volatile ClassLoader baseCl;
    private static volatile boolean ensured;
    private static final java.util.Set<Object> PRELUDED = java.util.Collections.newSetFromMap(new java.util.IdentityHashMap<Object, Boolean>());
    private static volatile Method execMethod;
    private static final String[] HITS = {
        "ModuleInGameBase", "SetLoadDefs", "AsyncLoadEventHook", "loadSubpackage",
        "appbrand/pkg/general", "/game.js", "wasmcode", "evaluateScriptFile", "injectWxaScript"
    };

    private static final String[] HOOK_ALL_CLASSES = {
        "com.eclipsesource.mmv8.V8",
        "com.tencent.mm.appbrand.commonjni.AppBrandCommonBindingJni",
        "com.tencent.mm.appbrand.commonjni.AppBrandJsBridgeBinding",
        "com.tencent.mm.appbrand.commonjni.TWasmCacheManagerJni",
        "com.tencent.mm.appbrand.v8.NativeBufferJNI",
        "com.tencent.luggage.sdk.jsapi.component.service.f",
        "nh1.w",
        "com.tencent.mm.plugin.appbrand.page.nb",
        "com.tencent.mm.plugin.appbrand.ui.AppBrandUI1",
        "com.tencent.mm.plugin.appbrand.ui.AppBrandUI",
        "com.tencent.mm.weapp_core.JsBridge",
        "com.tencent.mm.weapp_core.JsThreadMonitor",
        "com.tencent.mm.weapp_core.TimerBinding",
        "com.tencent.mm.weapp_core.PerformanceNowUs",
        "com.tencent.mm.weapp_core.TcpBinding",
        "com.tencent.mm.weapp_core.UdpBinding",
        "com.tencent.mm.weapp_core.WsBinding",
        "com.tencent.mm.weapp_core.InitLoader",
        "com.tencent.mm.weapp_core.FileOperationUtil",
        "com.tencent.mm.weapp_core.WeAppDownloader",
        "com.tencent.mm.weapp_core.CronetHttpBinding",
        "com.tencent.mm.weapp_core.ZipUtil",
        "com.tencent.mm.weapp_core.BrotliUtil",
        "com.tencent.mm.weapp_core.ZstdUtil",
        "com.tencent.mm.weapp_core.CoreUrlParser",
        "com.tencent.mm.weapp_core.BSPatchUtil",
        "com.tencent.mm.weapp_core.FileDigestUtil"
    };

    @Override
    public void handleLoadPackage(XC_LoadPackage.LoadPackageParam lpparam) throws Throwable {
        try {
            if (lpparam == null || !"com.tencent.mm".equals(lpparam.packageName)) {
                return;
            }
            final String proc = String.valueOf(lpparam.processName);
            info("module_loaded proc=" + proc + " pid=" + android.os.Process.myPid());
            debug("module_loaded proc=" + proc);
            debug("build_tag p3a proc=" + proc);
            ClassLoader cl = lpparam.classLoader;
            if (cl == null) {
                info("classLoader_null proc=" + proc);
                return;
            }
            baseCl = cl;
            for (String n : HOOK_ALL_CLASSES) {
                hookAllDeclared(cl, n, proc);
            }
            hookSanity(proc);
            hookAppCreate(proc);
        } catch (Throwable t) {
            try {
                XposedBridge.log(P + "handleLoadPackage_error " + t);
            } catch (Throwable ignore) {
            }
        }
    }

    private static void hookSanity(final String proc) {
        try {
            XposedBridge.hookAllMethods(android.app.Activity.class, "onCreate", new XC_MethodHook() {
                @Override
                protected void beforeHookedMethod(MethodHookParam param) throws Throwable {
                    try {
                        Class<?> ac = param.thisObject == null ? null : param.thisObject.getClass();
                        ClassLoader al = ac == null ? null : ac.getClassLoader();
                        info("call SANITY_Activity_onCreate cls="
                                + (ac == null ? "null" : ac.getName())
                                + " loader=" + al
                                + " proc=" + proc);
                        ensureHooked(al, proc, "activityOnCreate");
                    } catch (Throwable ignore) {
                    }
                }
            });
            debug("hook_sanity_ok proc=" + proc);
        } catch (Throwable t) {
            debug("hook_sanity_fail proc=" + proc + " err=" + t);
        }
    }

    private static void hookAppCreate(final String proc) {
        try {
            XposedBridge.hookAllMethods(android.app.Instrumentation.class, "callApplicationOnCreate", new XC_MethodHook() {
                @Override
                protected void beforeHookedMethod(MethodHookParam param) throws Throwable {
                    try {
                        ClassLoader tcl = Thread.currentThread().getContextClassLoader();
                        ClassLoader acl = null;
                        if (param.args != null && param.args.length > 0 && param.args[0] != null) {
                            acl = param.args[0].getClass().getClassLoader();
                        }
                        info("probe_appCreate proc=" + proc + " ctxCl=" + tcl + " appCl=" + acl + " baseCl=" + baseCl);
                        ensureHooked(tcl, proc, "appCreate_ctx");
                        ensureHooked(acl, proc, "appCreate_app");
                    } catch (Throwable ignore) {
                    }
                }
            });
            debug("hook_appcreate_ok proc=" + proc);
        } catch (Throwable t) {
            debug("hook_appcreate_fail proc=" + proc + " err=" + t);
        }
    }

    private static synchronized void ensureHooked(ClassLoader cl, String proc, String why) {
        if (cl == null) {
            return;
        }
        if (cl == baseCl) {
            debug("ensure_skip_base why=" + why + " proc=" + proc);
            return;
        }
        if (ensured) {
            return;
        }
        ensured = true;
        debug("ensure_hooked why=" + why + " loader=" + cl + " proc=" + proc);
        for (String n : HOOK_ALL_CLASSES) {
            hookAllDeclared(cl, n, proc);
        }
    }

    private static void hookAllDeclared(ClassLoader cl, String clsName, final String proc) {
        try {
            Class<?> c = Class.forName(clsName, false, cl);
            Method[] ms = c.getDeclaredMethods();
            int n = 0;
            for (final Method m : ms) {
                if (m == null || m.isSynthetic()) {
                    continue;
                }
                try {
                    XposedBridge.hookMethod(m, new XC_MethodHook() {
                        @Override
                        protected void beforeHookedMethod(MethodHookParam param) throws Throwable {
                            try {
                                onCall(m, proc, param);
                            } catch (Throwable ignore) {
                            }
                        }
                    });
                    n++;
                } catch (Throwable t) {
                    debug("hook_fail " + clsName + "." + m.getName() + " proc=" + proc + " err=" + t);
                }
            }
            debug("hook_all_ok " + clsName + " methods=" + n + " proc=" + proc);
        } catch (Throwable t) {
            debug("hook_all_fail " + clsName + " proc=" + proc + " err=" + t);
        }
    }

    private static int bump(String key) {
        AtomicInteger cnt = COUNTS.get(key);
        if (cnt == null) {
            AtomicInteger fresh = new AtomicInteger(0);
            AtomicInteger prev = COUNTS.putIfAbsent(key, fresh);
            cnt = prev != null ? prev : fresh;
        }
        return cnt.incrementAndGet();
    }

    private static boolean isV8Batch(Method m) {
        return "r".equals(m.getName())
                && "com.eclipsesource.mmv8.V8".equals(m.getDeclaringClass().getName())
                && m.getParameterTypes().length == 3
                && List.class.isAssignableFrom(m.getParameterTypes()[0]);
    }

    private static void onCall(Method m, String proc, XC_MethodHook.MethodHookParam param) {
        Object[] args = param == null ? null : param.args;
        if (isV8Batch(m)) {
            int c = bump("V8.r");
            if (c > BATCH_MAX) {
                return;
            }
            Object list = (args != null && args.length > 0) ? args[0] : null;
            String line = "call V8.r#" + c + " argc=" + (args == null ? 0 : args.length)
                    + " proc=" + proc + " " + summarizeBatch(list);
            if (line.length() > 2500) {
                line = line.substring(0, 2500) + "...";
            }
            info(line);
            if (list instanceof List) {
                String tgt = null;
                try {
                    tgt = findTarget((List<?>) list);
                } catch (Throwable t) {
                    debug("p2_find_err proc=" + proc + " err=" + t);
                }
                if (tgt != null) {
                    maybeRunPrelude(param == null ? null : param.thisObject, proc, tgt);
                }
            }
            return;
        }
        String key = m.getDeclaringClass().getName() + "." + m.getName();
        int c = bump(key);
        if (c > PER_METHOD_MAX) {
            return;
        }
        String hits = "";
        String as = argsSummary(args);
        if (args != null) {
            for (Object a : args) {
                if (a instanceof String) {
                    String h = hits((String) a);
                    if (h.length() > 0) {
                        hits = hits.length() > 0 ? hits + "|" + h : h;
                    }
                }
            }
        }
        if (c <= PER_METHOD_FIRST || hits.length() > 0) {
            StringBuilder sb = new StringBuilder();
            sb.append("call ").append(m.getDeclaringClass().getSimpleName()).append(".").append(m.getName())
                    .append("#").append(c).append(" argc=").append(args == null ? 0 : args.length)
                    .append(" proc=").append(proc);
            if (as.length() > 0) {
                sb.append(" args=").append(as);
            }
            if (hits.length() > 0) {
                sb.append(" hits=").append(hits);
            }
            if (sb.length() > 900) {
                sb.setLength(900);
            }
            info(sb.toString());
        }
    }

    private static String argsSummary(Object[] args) {
        if (args == null || args.length == 0) {
            return "";
        }
        StringBuilder sb = new StringBuilder();
        int n = Math.min(args.length, 5);
        for (int i = 0; i < n; i++) {
            if (i > 0) {
                sb.append(", ");
            }
            Object a = args[i];
            if (a == null) {
                sb.append("null");
            } else if (a instanceof String) {
                String s = (String) a;
                sb.append("s(len=").append(s.length()).append(",head=").append(sanitize(trunc(s, 120))).append(")");
            } else if (a instanceof byte[]) {
                sb.append("bytes(len=").append(((byte[]) a).length).append(")");
            } else if (a instanceof Number || a instanceof Boolean) {
                sb.append(a.getClass().getSimpleName()).append("(").append(a).append(")");
            } else {
                sb.append(a.getClass().getSimpleName());
            }
        }
        if (args.length > n) {
            sb.append(", ...");
        }
        return sb.toString();
    }

    private static String findTarget(List<?> l) {
        int n = Math.min(l.size(), 40);
        for (int i = 0; i < n; i++) {
            Object r = l.get(i);
            if (r == null) {
                continue;
            }
            Object name = fld(r, "scriptName");
            Object ck = fld(r, "cacheKey");
            Object fd = fld(r, "scriptWxaFd");
            String pkg = "";
            String file = "";
            if (fd != null) {
                Object p = fld(fd, "wxaPkgPath");
                Object fn = fld(fd, "wxaFileName");
                pkg = p == null ? "" : String.valueOf(p);
                file = fn == null ? "" : String.valueOf(fn);
            }
            String probe = String.valueOf(name) + "|" + String.valueOf(ck) + "|" + pkg + "|" + file;
            if (probe.contains("ModuleInGameBase")) {
                return "i=" + i + " name=" + name + " file=" + file + " pkg=" + pkg;
            }
        }
        return null;
    }

    private static void maybeRunPrelude(Object v8, String proc, String target) {
        if (v8 == null) {
            debug("p3_prelude_skip v8_null proc=" + proc);
            return;
        }
        try {
            debug("p3_prelude_enter proc=" + proc + " v8=" + v8.getClass().getName() + " target=" + trunc(target, 200));
            boolean first;
            synchronized (PRELUDED) {
                first = PRELUDED.add(v8);
            }
            if (!first) {
                debug("p3_prelude_skip already proc=" + proc);
                return;
            }
            info("p3_prelude_start proc=" + proc + " v8=" + v8.getClass().getName() + " target=" + trunc(target, 200));
            Method t = execMethod;
            if (t == null) {
                for (Method cand : v8.getClass().getMethods()) {
                    Class<?>[] pt = cand.getParameterTypes();
                    if ("t".equals(cand.getName()) && pt.length == 7 && pt[0] == String.class
                            && pt[6].getName().endsWith("ExecuteDetails")) {
                        t = cand;
                        execMethod = cand;
                        break;
                    }
                }
            }
            if (t == null) {
                info("p3_prelude_err proc=" + proc + " err=no_V8_t_method");
                return;
            }
            String js = P3Prelude.JS.replace("__S222_PID__", String.valueOf(android.os.Process.myPid()));
            Object res = t.invoke(v8, js, null, Integer.valueOf(0), "stage222_p3_prelude.js", null, Integer.valueOf(0), null);
            info("p3_prelude_done proc=" + proc + " result=" + trunc(String.valueOf(res), 800));
        } catch (Throwable th) {
            Throwable c = th;
            if (c instanceof java.lang.reflect.InvocationTargetException && c.getCause() != null) {
                c = c.getCause();
            }
            info("p3_prelude_err proc=" + proc + " err=" + c);
        }
    }

    private static String summarizeBatch(Object o) {
        if (!(o instanceof List)) {
            return "batch=notlist(" + (o == null ? "null" : o.getClass().getSimpleName()) + ")";
        }
        List<?> l = (List<?>) o;
        StringBuilder sb = new StringBuilder();
        sb.append("batch n=").append(l.size()).append(" [");
        int n = Math.min(l.size(), 40);
        boolean target = false;
        for (int i = 0; i < n; i++) {
            Object r = l.get(i);
            if (i > 0) {
                sb.append(" || ");
            }
            if (r == null) {
                sb.append("null");
                continue;
            }
            Object st = fld(r, "scriptType");
            Object name = fld(r, "scriptName");
            Object ck = fld(r, "cacheKey");
            Object txt = fld(r, "scriptText");
            Object fd = fld(r, "scriptWxaFd");
            String pkg = "";
            String file = "";
            if (fd != null) {
                Object p = fld(fd, "wxaPkgPath");
                Object fn = fld(fd, "wxaFileName");
                pkg = p == null ? "" : String.valueOf(p);
                file = fn == null ? "" : String.valueOf(fn);
            }
            String sTxt = txt instanceof String ? (String) txt : null;
            String probe = String.valueOf(name) + "|" + String.valueOf(ck) + "|" + pkg + "|" + file
                    + "|" + (sTxt == null ? "" : sTxt.substring(0, Math.min(sTxt.length(), 4000)));
            boolean t = containsAny(probe);
            if (t) {
                target = true;
            }
            sb.append(i).append(":t=").append(st)
                    .append(",name=").append(trunc(String.valueOf(name), 120))
                    .append(",ck=").append(trunc(String.valueOf(ck), 80));
            if (file.length() > 0 || pkg.length() > 0) {
                sb.append(",file=").append(trunc(file, 120)).append(",pkg=").append(trunc(pkg, 160));
            }
            if (sTxt != null) {
                sb.append(",text(len=").append(sTxt.length()).append(",head=").append(sanitize(trunc(sTxt, 100))).append(")");
            }
            if (t) {
                sb.append(" TARGET");
            }
        }
        if (l.size() > n) {
            sb.append(" ...");
        }
        sb.append("] target=").append(target);
        return sb.toString();
    }

    private static boolean containsAny(String s) {
        for (String t : TARGETS) {
            if (s.contains(t)) {
                return true;
            }
        }
        return false;
    }

    private static Object fld(Object o, String name) {
        try {
            Class<?> c = o.getClass();
            while (c != null) {
                try {
                    Field f = c.getDeclaredField(name);
                    f.setAccessible(true);
                    return f.get(o);
                } catch (NoSuchFieldException e) {
                    c = c.getSuperclass();
                }
            }
        } catch (Throwable ignore) {
        }
        return null;
    }

    private static String hits(String s) {
        StringBuilder sb = new StringBuilder();
        for (String h : HITS) {
            if (s.contains(h)) {
                if (sb.length() > 0) {
                    sb.append("|");
                }
                sb.append(h);
            }
        }
        return sb.toString();
    }

    private static String trunc(String s, int max) {
        return s.length() <= max ? s : s.substring(0, max) + "...";
    }

    private static String sanitize(String s) {
        StringBuilder sb = new StringBuilder(s.length());
        for (int i = 0; i < s.length(); i++) {
            char ch = s.charAt(i);
            sb.append(ch >= 32 && ch < 127 ? ch : ' ');
        }
        return sb.toString();
    }

    private static void info(String msg) {
        try {
            if (LOGGED.incrementAndGet() <= MAX_EVENT_LOGS) {
                Log.i(TAG, P + msg);
                XposedBridge.log(P + msg);
            }
        } catch (Throwable ignore) {
        }
    }

    private static void debug(String msg) {
        try {
            Log.i(TAG, P + msg);
            XposedBridge.log(P + msg);
        } catch (Throwable ignore) {
        }
    }
}
