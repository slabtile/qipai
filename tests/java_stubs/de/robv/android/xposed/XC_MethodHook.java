package de.robv.android.xposed;

public abstract class XC_MethodHook {
    public static class MethodHookParam {
        public Object thisObject;
        public Object[] args;
    }

    protected void beforeHookedMethod(MethodHookParam param) throws Throwable {}

    public final void callBefore(MethodHookParam param) throws Throwable {
        beforeHookedMethod(param);
    }
}
