package com.eclipsesource.mmv8;

import java.util.List;

/** JVM test double: no r(List, int, int) overload, so the entry must report 0 hooks. */
public class V8 {
    public static int injectCalls = 0;

    public static class FakeExecuteDetails {}

    public void r(String wrongOverload) {}

    public void r(List<?> scripts) {}

    public Object t(String js, Object a, int flag1, String name, Object b, int flag2, FakeExecuteDetails details) {
        injectCalls++;
        return "unexpected";
    }
}
