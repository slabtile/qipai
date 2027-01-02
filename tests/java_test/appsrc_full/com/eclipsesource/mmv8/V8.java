package com.eclipsesource.mmv8;

import java.util.ArrayList;
import java.util.List;

/** JVM test double for the WeChat V8 batch evaluator; structure follows device logs. */
public class V8 {
    public static final List<String> INJECTED = new ArrayList<String>();
    public static int injectCalls = 0;
    public static int injectFailuresRemaining = 0;

    public static class FakeExecuteDetails {}

    @Override
    public int hashCode() {
        throw new AssertionError("hashCode must not be called on V8 instances");
    }

    @Override
    public boolean equals(Object other) {
        throw new AssertionError("equals must not be called on V8 instances");
    }

    public void r(List<?> scripts, int a, int b) {}

    public void r(String wrongOverload) {}

    public Object t(String js, Object a, int flag1, String name, Object b, int flag2, FakeExecuteDetails details) {
        injectCalls++;
        if (injectFailuresRemaining > 0) {
            injectFailuresRemaining--;
            throw new IllegalStateException("fake_inject_failure");
        }
        INJECTED.add(js);
        return "inject_ok:" + name + ":" + js.length();
    }
}
