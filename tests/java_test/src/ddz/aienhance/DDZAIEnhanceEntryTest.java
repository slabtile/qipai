package ddz.aienhance;

import android.app.Activity;
import android.app.Instrumentation;

import de.robv.android.xposed.XposedBridge;
import de.robv.android.xposed.callbacks.XC_LoadPackage;

import java.io.File;
import java.lang.reflect.Field;
import java.lang.reflect.Method;
import java.net.URL;
import java.net.URLClassLoader;
import java.util.ArrayList;
import java.util.List;
import java.util.Map;
import java.util.Set;
import java.util.concurrent.atomic.AtomicInteger;

/**
 * JVM tests for the v2 Java entry, driven through functional Xposed stubs.
 * These are static/host-side tests with fake V8 classes; they are not device tests.
 */
public final class DDZAIEnhanceEntryTest {
    private static int passed = 0;

    public static final class WxaFd {
        public String wxaPkgPath;
        public String wxaFileName;
    }

    public static final class ScriptInfo {
        public String scriptName;
        public String cacheKey;
        public String scriptType;
        public String scriptText;
        public WxaFd scriptWxaFd;
    }

    public static final class TestActivity extends Activity {
        @Override protected void onCreate(Object savedInstanceState) {}
    }

    private static final class App {
        final URLClassLoader cl;
        final Class<?> v8Class;

        App(String dir) throws Exception {
            cl = new URLClassLoader(new URL[]{ new File(dir).toURI().toURL() }, DDZAIEnhanceEntryTest.class.getClassLoader());
            v8Class = Class.forName("com.eclipsesource.mmv8.V8", true, cl);
        }

        Object newV8() throws Exception { return v8Class.getDeclaredConstructor().newInstance(); }

        Method batchMethod() {
            Method[] methods = v8Class.getDeclaredMethods();
            for (int i = 0; i < methods.length; i++) {
                if ("r".equals(methods[i].getName()) && methods[i].getParameterTypes().length == 3) return methods[i];
            }
            return null;
        }

        @SuppressWarnings("unchecked")
        List<String> injected() throws Exception {
            return (List<String>) v8Class.getField("INJECTED").get(null);
        }

        int injectCalls() throws Exception { return v8Class.getField("injectCalls").getInt(null); }

        void setInjectFailures(int n) throws Exception { v8Class.getField("injectFailuresRemaining").setInt(null, n); }
    }

    public static void main(String[] args) throws Throwable {
        String fullDir = args[0];
        String badsigDir = args[1];
        String noexecDir = args[2];

        // S0: non-target package is ignored without logging.
        resetStatics();
        new DDZAIEnhanceEntry().handleLoadPackage(param("com.example.app", "com.example.app", null));
        check(XposedBridge.drainLogs().isEmpty(), "non-target package must not log");

        // S1: V8 class missing in every reachable loader.
        resetStatics();
        ClassLoader emptyCl = emptyLoader();
        new DDZAIEnhanceEntry().handleLoadPackage(param("com.tencent.mm", "com.tencent.mm:appbrand0", emptyCl));
        List<String> logs = XposedBridge.drainLogs();
        check(hasLog(logs, "[DDZAI][BOOT] module_loaded v2"), "boot log expected");
        check(hasLog(logs, "v8_class_not_found"), "v8_class_not_found expected");
        check(hasLog(logs, "loader_fallback_installed"), "loader fallback expected");
        check(!hasLog(logs, "prelude_injected"), "no injection without V8");

        // S2: r signature mismatch -> zero hooks, candidates listed.
        resetStatics();
        App bad = new App(badsigDir);
        new DDZAIEnhanceEntry().handleLoadPackage(param("com.tencent.mm", "com.tencent.mm:appbrand0", bad.cl));
        logs = XposedBridge.drainLogs();
        check(countLog(logs, "candidate_r ") >= 2, "r candidates must be listed");
        check(hasLog(logs, "v8_r_hooks=0"), "v8_r_hooks=0 expected");
        check(!hasLog(logs, "hook_r_ok"), "no hook_r_ok for mismatched signature");

        // S3: hook success, batch miss, batch hit, single injection per V8, separate V8s.
        resetStatics();
        App app = new App(fullDir);
        new DDZAIEnhanceEntry().handleLoadPackage(param("com.tencent.mm", "com.tencent.mm:appbrand0", app.cl));
        logs = XposedBridge.drainLogs();
        check(hasLog(logs, "v8_class_found"), "v8_class_found expected");
        check(hasLog(logs, "hook_r_ok"), "hook_r_ok expected");
        check(hasLog(logs, "v8_r_hooks=1"), "v8_r_hooks=1 expected");
        Method r = app.batchMethod();
        check(r != null, "fake r(List,int,int) must exist");

        Object v8 = app.newV8();
        ScriptInfo otherScript = script("https://usr/app-service.js", "11", "module.exports=1");
        XposedBridge.invokeHooked(v8, r, batch(otherScript), Integer.valueOf(0), Integer.valueOf(0));
        check(app.injectCalls() == 1, "first batch must trigger one injection");
        check(app.injected().size() == 1, "one JS prelude injected");
        check(AIEnhancePrelude.JS.equals(app.injected().get(0)), "injected JS must equal AIEnhancePrelude.JS");
        logs = XposedBridge.drainLogs();
        check(hasLog(logs, "[DDZAI][INJECT] prelude_injected"), "prelude_injected expected");
        check(hasLog(logs, "trigger=first_batch"), "first_batch trigger expected");
        check(hasLog(logs, "[DDZAI][BATCH]"), "batch probe must be logged");
        check(hasLog(logs, "target=none"), "miss must be marked");

        ScriptInfo target = script("https://usr/src/Unity/ModuleInGameBase/game.js", "cache-1",
                "define('src/Unity/ModuleInGameBase/game.js',function(){})");
        XposedBridge.invokeHooked(v8, r, batch(otherScript, target), Integer.valueOf(0), Integer.valueOf(0));
        check(app.injectCalls() == 1, "same V8 must not be injected twice");
        logs = XposedBridge.drainLogs();
        check(hasLog(logs, "TARGET index=1 field=scriptName"), "target index/field expected even without injection");

        XposedBridge.invokeHooked(v8, r, batch(target), Integer.valueOf(0), Integer.valueOf(0));
        check(app.injectCalls() == 1, "same V8 must not be injected twice");

        Object v8b = app.newV8();
        XposedBridge.invokeHooked(v8b, r, batch(target), Integer.valueOf(0), Integer.valueOf(0));
        check(app.injectCalls() == 2, "different V8 instances must be injected separately");

        // S4: scriptText marker match.
        resetStatics();
        App appText = new App(fullDir);
        new DDZAIEnhanceEntry().handleLoadPackage(param("com.tencent.mm", "com.tencent.mm:appbrand0", appText.cl));
        XposedBridge.drainLogs();
        Object v8t = appText.newV8();
        Method rt = appText.batchMethod();
        ScriptInfo textOnly = script("bundle.js", "c2", "var marker='src/Unity/ModuleInGameBase/game.js';");
        XposedBridge.invokeHooked(v8t, rt, batch(textOnly), Integer.valueOf(0), Integer.valueOf(0));
        check(appText.injectCalls() == 1, "scriptText marker must trigger injection");
        logs = XposedBridge.drainLogs();
        check(hasLog(logs, "field=scriptText"), "scriptText hit field expected");

        // S5: nested scriptWxaFd match.
        resetStatics();
        App appFd = new App(fullDir);
        new DDZAIEnhanceEntry().handleLoadPackage(param("com.tencent.mm", "com.tencent.mm:appbrand0", appFd.cl));
        XposedBridge.drainLogs();
        Object v8f = appFd.newV8();
        Method rf = appFd.batchMethod();
        ScriptInfo fdItem = script("noname", "c3", "x");
        fdItem.scriptWxaFd = new WxaFd();
        fdItem.scriptWxaFd.wxaFileName = "game.js";
        fdItem.scriptWxaFd.wxaPkgPath = "/wxapkg/-1565087784/ModuleInGameBase/game.js";
        XposedBridge.invokeHooked(v8f, rf, batch(fdItem), Integer.valueOf(0), Integer.valueOf(0));
        check(appFd.injectCalls() == 1, "nested scriptWxaFd marker must trigger injection");
        logs = XposedBridge.drainLogs();
        check(hasLog(logs, "field=scriptWxaFd.wxaPkgPath"), "nested field hit expected");

        // S6: execute method missing -> failure logged with t candidates, retry-safe.
        resetStatics();
        App noex = new App(noexecDir);
        new DDZAIEnhanceEntry().handleLoadPackage(param("com.tencent.mm", "com.tencent.mm:appbrand0", noex.cl));
        XposedBridge.drainLogs();
        Object v8n = noex.newV8();
        Method rn = noex.batchMethod();
        XposedBridge.invokeHooked(v8n, rn, batch(target), Integer.valueOf(0), Integer.valueOf(0));
        logs = XposedBridge.drainLogs();
        check(hasLog(logs, "prelude_inject_failed reason=execute_method_missing"), "missing execute must be reported");
        check(hasLog(logs, "t_candidates=["), "t candidates must be listed");
        check(hasLog(logs, "t(java.lang.String)"), "short t overload listed");
        check(hasLog(logs, "java.lang.Object"), "7-arg non-ExecuteDetails overload listed");
        check(noex.injectCalls() == 0, "no execute call expected");
        XposedBridge.invokeHooked(v8n, rn, batch(target), Integer.valueOf(0), Integer.valueOf(0));
        check(noex.injectCalls() == 0, "still no execute call on retry");

        // S7: execute throws once -> retry on next batch succeeds.
        resetStatics();
        App appRetry = new App(fullDir);
        new DDZAIEnhanceEntry().handleLoadPackage(param("com.tencent.mm", "com.tencent.mm:appbrand0", appRetry.cl));
        XposedBridge.drainLogs();
        Object v8r = appRetry.newV8();
        Method rr = appRetry.batchMethod();
        appRetry.setInjectFailures(1);
        XposedBridge.invokeHooked(v8r, rr, batch(target), Integer.valueOf(0), Integer.valueOf(0));
        logs = XposedBridge.drainLogs();
        check(hasLog(logs, "prelude_inject_failed attempt=1"), "first inject failure expected");
        check(hasLog(logs, "fake_inject_failure"), "failure cause expected");
        check(appRetry.injectCalls() == 1, "one execute attempt expected");
        check(appRetry.injected().isEmpty(), "nothing injected after failure");
        XposedBridge.invokeHooked(v8r, rr, batch(target), Integer.valueOf(0), Integer.valueOf(0));
        logs = XposedBridge.drainLogs();
        check(hasLog(logs, "prelude_injected attempt=2"), "retry must succeed");
        check(appRetry.injectCalls() == 2, "two execute attempts expected");
        check(appRetry.injected().size() == 1, "prelude injected after retry");
        XposedBridge.invokeHooked(v8r, rr, batch(target), Integer.valueOf(0), Integer.valueOf(0));
        check(appRetry.injectCalls() == 2, "no further attempts after success");

        // S8: loader fallback discovers V8 through Activity class loader.
        resetStatics();
        ClassLoader emptyCl2 = emptyLoader();
        new DDZAIEnhanceEntry().handleLoadPackage(param("com.tencent.mm", "com.tencent.mm:appbrand1", emptyCl2));
        XposedBridge.drainLogs();
        App appFallback = new App(fullDir);
        Object v8fb = appFallback.newV8();
        TestActivity activity = new TestActivity();
        Method onCreate = Activity.class.getDeclaredMethod("onCreate", Object.class);
        XposedBridge.invokeHooked(activity, onCreate, v8fb);
        logs = XposedBridge.drainLogs();
        check(hasLog(logs, "v8_class_found"), "fallback must find v8 via activity loader");
        Method rfb = appFallback.batchMethod();
        check(XposedBridge.hookCount(rfb) >= 1, "r must be hooked via fallback");
        XposedBridge.invokeHooked(v8fb, rfb, batch(target), Integer.valueOf(0), Integer.valueOf(0));
        check(appFallback.injectCalls() == 1, "prelude injected after fallback hook");

        // Instrumentation stub is present so the fallback path is compiled/linked in tests.
        check(new Instrumentation() != null, "instrumentation stub");

        System.out.println("DDZ AI Java entry tests passed (" + passed + " checks)");
    }

    private static XC_LoadPackage.LoadPackageParam param(String pkg, String proc, ClassLoader cl) {
        XC_LoadPackage.LoadPackageParam p = new XC_LoadPackage.LoadPackageParam();
        p.packageName = pkg;
        p.processName = proc;
        p.classLoader = cl;
        return p;
    }

    private static ClassLoader emptyLoader() throws Exception {
        File dir = new File(System.getProperty("java.io.tmpdir"), "ddzai-empty-" + System.nanoTime());
        dir.mkdirs();
        return new URLClassLoader(new URL[]{ dir.toURI().toURL() }, DDZAIEnhanceEntryTest.class.getClassLoader());
    }

    private static ScriptInfo script(String name, String cacheKey, String text) {
        ScriptInfo s = new ScriptInfo();
        s.scriptName = name;
        s.cacheKey = cacheKey;
        s.scriptType = "1";
        s.scriptText = text;
        return s;
    }

    private static List<Object> batch(Object... items) {
        List<Object> list = new ArrayList<Object>();
        for (int i = 0; i < items.length; i++) list.add(items[i]);
        return list;
    }

    private static void check(boolean cond, String message) {
        if (!cond) throw new AssertionError("FAILED: " + message);
        passed++;
    }

    private static boolean hasLog(List<String> logs, String needle) {
        return countLog(logs, needle) > 0;
    }

    private static int countLog(List<String> logs, String needle) {
        int n = 0;
        for (int i = 0; i < logs.size(); i++) {
            if (logs.get(i) != null && logs.get(i).contains(needle)) n++;
        }
        return n;
    }

    private static void resetStatics() throws Exception {
        Class<?> c = DDZAIEnhanceEntry.class;
        resetAtomic(c, "LOG_COUNT");
        resetAtomic(c, "BATCH_COUNT");
        resetAtomic(c, "BATCH_PLAIN_LOGGED");
        resetAtomic(c, "BATCH_HIT_LOGGED");
        resetAtomic(c, "FALLBACK_LOGGED");
        clearCollection(c, "INJECTED");
        clearCollection(c, "HOOKED_V8_CLASSES");
        clearCollection(c, "INJECT_ATTEMPTS");
        XposedBridge.drainLogs();
        android.util.Log.LINES.clear();
    }

    private static void resetAtomic(Class<?> c, String name) throws Exception {
        Field f = c.getDeclaredField(name);
        f.setAccessible(true);
        ((AtomicInteger) f.get(null)).set(0);
    }

    private static void clearCollection(Class<?> c, String name) throws Exception {
        Field f = c.getDeclaredField(name);
        f.setAccessible(true);
        Object v = f.get(null);
        if (v instanceof Set) ((Set<?>) v).clear();
        else if (v instanceof Map) ((Map<?, ?>) v).clear();
        else if (v instanceof List) ((List<?>) v).clear();
    }
}
