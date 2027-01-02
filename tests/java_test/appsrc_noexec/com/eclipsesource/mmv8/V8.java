package com.eclipsesource.mmv8;

import java.util.List;

/** JVM test double: correct r hook but no matching 7-argument ExecuteDetails t overload. */
public class V8 {
    public static int injectCalls = 0;

    @Override
    public int hashCode() {
        throw new AssertionError("hashCode must not be called on V8 instances");
    }

    @Override
    public boolean equals(Object other) {
        throw new AssertionError("equals must not be called on V8 instances");
    }

    public void r(List<?> scripts, int a, int b) {}

    public Object t(String js) {
        injectCalls++;
        return "wrong_overload";
    }

    public Object t(String js, Object a, int flag1, String name, Object b, int flag2, Object notExecuteDetails) {
        injectCalls++;
        return "wrong_overload_7arg";
    }
}
