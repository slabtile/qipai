# Stage222 运行时调用链图（静态证据推导 + 真机 P3 观测校正）

> 说明：本图由静态证据（wxapkg 模块源码、APK dex/ELF 符号）推导，并用 2026-12-28 真机 P1–P3 日志校正。
> 标有 **[未验证]** 的环节仍没有运行时证据，不得当作已确认行为。
>
> **真机 P3 实际注入链（已验证）**：
> `V8.r` 批次出现 `https://usr/src/Unity/ModuleInGameBase/game.js` → LSPosed 模块 `ddz.stage222.observer` 在同一 V8 实例调用 `V8.t` 执行 prelude → prelude 包装 `define` / `launcher.registerBuildinModule` / `launcher.require` / runtime `C,d` → `launcher.require("ModuleInGameBase")` 触发 buildin 回调 → 模块 144 工厂导出 getter 命中（`cls="o"`）→ 包裹 `o.prototype.SetLoadDefs`（透传）→ 进入斗仙牌房间时捕获 1 次真实调用（`async_load_mode=true`，`event_id_begin=331047`，`event_id_end=331067`，`dependent_on_events_parameter=[109076,3713]`，34 定义，2 split map）。

## 1. 宿主侧（微信小游戏运行时）

```mermaid
flowchart TD
    A["launcher / wx.loadSubpackage<br/>main _468376753_482 /game.js<br/>@258792"] --> B["框架 _-885060785_482 /framework/game.js<br/>puer / launcher"]
    B --> C["appbrand 脚本注入服务<br/>classes7.dex Lcom/tencent/luggage/sdk/jsapi/component/service/f;<br/>evaluateScriptFile / injectWxaScript / injectAppScript"]
    C --> C2["Lnh1/w;.i<br/>'hy: injectWxaScript from js context interface'"]
    C2 --> D["mmv8 V8 Java 包装<br/>classes7.dex Lcom/eclipsesource/mmv8/V8;<br/>executeScript / executeVoidScript / executeFileScript<br/>_executeScript (native)"]
    D --> E["libmmj2v8.so<br/>Java_com_eclipsesource_mmv8_V8__1executeScript<br/>Java_com_eclipsesource_mmv8_V8__1executeFileScript"]
    E --> F["libmmv8.so (Tencent V8)<br/>v8::ScriptCompiler::Compile / CompileUnboundScript<br/>v8::Script::Run / v8::Function::Call"]
    F --> G["小游戏 JS 上下文<br/>game.js 主包: puer.registerBuildinModule('csharp', CS)<br/>PuertsWebGL.Eval / requirePlugin('UnityPlugin')<br/>window.hlddz4WebGL"]
```

宿主注入相关旁证（未使用、仅记录）：`libwxa-runtime-binding.so` 导出
`AppBrandCommonBindingJni_nativeStartInspector / nativeStopInspector`，
`libjs_inspector.so` 导出 `js_inspector::DevToolsService` / `V8InspectorClient`。

## 2. 游戏 JS 侧（webpack 模块表）

```mermaid
flowchart TD
    G["game.js 主包 (define + wx.loadSubpackage)"] --> H["子包 _-1565087784_482.wxapkg<br/>/src/Unity/ModuleInGameBase/game.js<br/>webpack 数字模块表 (566 模块)"]
    H --> I["调用方 **[部分未验证]**<br/>全 47 个包中 SetLoadDefs 静态出现 1 次(仅定义)<br/>call_site_count = 0；真机 P3 观测到进入斗仙牌房间时调用 1 次，明文调用点仍未定位"]
    I --> J["module 144: InGameAsyncLoadUIManager (class o, export h)<br/>SetLoadDefs(d,c,g,S,T)<br/>JS offset 1215781, len 729<br/>sha256 bc25a0c6...207d3ed"]
    J --> K["CheckDuplicate(d)<br/>m_isAsyncLoadMode = !IsGameStage(PrevStageName)<br/>m_asyncLoadDefs = d"]
    K --> L{"m_isAsyncLoadMode ?"}
    L -->|"true (async)"| M["d.forEach(v => v.dependentOnEvents = T)"]
    L -->|"false"| N["GetPreloadTasks(d, this).forEach(v => c.push(v))"]
    M --> O["构建 m_pendingTasks<br/>view: LoadView / prefab: 空 / task: LoadTask"]
    N --> O
    O --> P["new h.m(d, g, S) = module 7639 AsyncLoadEventHook<br/>m_evtBegin=g, m_evtEnd=S, m_useEvtID=g"]
    P --> Q["m_eventHook.init() -> bindAllEvents()<br/>(基类 module 52133 class _ extends A.J)"]
    Q --> R["addSplitMsgs()<br/>对每个 def.dependentOnEvents 中的 r:<br/>m_map 无 r 时 n=++m_useEvtID<br/>n > m_evtEnd 抛错<br/>m_map.set(r, {EvtID:n, ResList:[def]})"]
    R --> S["G.c.Instance.AddSplitMsg(r, [n, r])<br/>module 67313 GameSvrMsgDispatcher"]
    Q --> T["bindDependencyEvent(entry, r)<br/>onEvent(entry.EvtID, cb)"]
    T --> U["cb: GetAsyncLoadMgr() = module 86939 class c.s_asyncLoadMgr<br/>IsResLoadFinish(def) 过滤未完成资源"]
    U --> V{"未完成资源 a 非空?"}
    V -->|"否"| W["return (不暂停)"]
    V -->|"是"| X["PauseForever(G.n.LoadGameRes)  (LoadGameRes = 144)<br/>WaitForLoadComplete(def, cb)<br/>全部完成 -> Resume(G.n.LoadGameRes)"]
```

## 3. 文字版调用链（自上而下）

```
[宿主] wx.loadSubpackage
  -> appbrand script service f.evaluateScriptFile / i (injectWxaScript)
    -> mmv8 V8.executeScript / _executeScript (JNI libmmj2v8)
      -> libmmv8 v8::ScriptCompiler::Compile -> v8::Script::Run
        -> 游戏 JS: main game.js (puer / CS / PuertsWebGL / UnityPlugin)
          -> wx.loadSubpackage -> /src/Unity/ModuleInGameBase/game.js
            -> [调用方明文未定位；P3 观测：进入斗仙牌房间时调用 1 次] t(144) 取得 InGameAsyncLoadUIManager
              -> o.SetLoadDefs(d, c, g, S, T)
                 ├─ b.V.CheckDuplicate(d)
                 ├─ m_isAsyncLoadMode = !D.V.IsGameStage(D.V.PrevStageName)
                 ├─ m_asyncLoadDefs = d
                 ├─ async:  d.forEach(v => v.dependentOnEvents = T)
                 │  sync :  GetPreloadTasks(d, this).forEach(v => c.push(v))
                 ├─ 构建 m_pendingTasks (view/prefab/task)
                 ├─ this.m_eventHook = new h.m(d, g, S)   // module 7639 class f
                 └─ this.m_eventHook.init()
                       └─ bindAllEvents()
                            ├─ addSplitMsgs()
                            │    ├─ 遍历 def.dependentOnEvents 中每个 r
                            │    ├─ m_map 命中: ResList.push(def)
                            │    └─ 未命中: n = ++m_useEvtID (<= m_evtEnd)
                            │               m_map.set(r, {EvtID: n, ResList: [def]})
                            │               G.c.Instance.AddSplitMsg(r, [n, r])
                            └─ m_map.forEach: bindDependencyEvent(entry, r)
                                 └─ onEvent(EvtID, cb)
                                      ├─ u = D._.GetAsyncLoadMgr()  // module 86939
                                      ├─ 收集 IsResLoadFinish(def) == false 的 def
                                      ├─ 非空: PauseForever(LoadGameRes=144)
                                      └─ WaitForLoadComplete(def, cb)
                                           └─ 全部完成: Resume(LoadGameRes=144)
```

## 4. Stage220 钩子插入点与 Stage222 观察目标对照

| 项 | Stage220 做法（已失败两次） | Stage222 观察目标（P3 真机已验证可用） |
|---|---|---|
| 位置 | 修改 `_-1565087784_482.wxapkg` 内 module 144，在 `this.m_eventHook.init()` 之后、`FindEntry(d){` 之前插入 JS | 不触碰任何 wxapkg；在内存中包裹 `SetLoadDefs` 原型方法 |
| 锚点 | JS offset 1216510，上下文 `tHook.init()}FindEntry(d){` | 无文件锚点；运行时 `SetLoadDefs` 调用点 |
| 读取字段 | `this.m_isAsyncLoadMode`、`this.m_asyncLoadDefs`、`T`、`this.m_eventHook.m_map`、`g`/`S` | 同左（同一实现，字段语义不变） |
| 失败原因（已有证据） | 微信启动校验并自动恢复被改 wxapkg，钩子未执行 | — |
| 当前状态 | 测试包方案失败，已放弃 | P3 真机采集成功 1 条，`observer.technique_verified=true`，validator 0 错误，Stage221 交叉命中事件 `3713`（`generated_internal_event_id=331049`） |
