# DDZ AI Enhance 真机诊断手册（v2）

面向微信 8.0.81（versionCode 3240）/ wxapkg 485 / Android 13 / LSPosed v2.2.1 的诊断说明。

## 1. 诊断分阶段（A–J）

| 阶段 | 证据（logcat / 状态文件） | 失败方向 |
|---|---|---|
| A Java入口 | `[DDZAI][BOOT] module_loaded v2 process=com.tencent.mm:appbrand1` | LSPosed 作用域 / 入口加载 |
| B V8 Hook | `[DDZAI][V8] v8_class_found` / `candidate_r ...` / `hook_r_ok` / `v8_r_hooks=1` | 类加载器 / 方法筛选 |
| C 脚本批次 | `[DDZAI][BATCH] call#N ... name=... target=...` | `r` 参数 / 批次结构 / 识别规则 |
| D JS注入 | `[DDZAI][INJECT] prelude_injected ... trigger=first_batch` | V8.t overload / 参数 |
| E runtime | `Status.json`：`runtimeFound=true` | require / runtime 定位 |
| F 模块工厂 | `Status.json`：`factoryWrapped` / `reqOrderModuleId` | module id / 导出结构（485 已不适用） |
| G 服务类 | `Status.json`：`cocos.orderWrapped=true`（485 路径） | Cocos 挂接点变化 |
| H 业务调用 | `cocos.wphCalls[]` / `cocos.orderDecisions[]` | 叫分入口 / 托管过滤 |
| I 决策 | `orderDecisions[].reason/score/bombCount/longBombCount` | 门槛 / 手牌读取 |
| J 最终参数 | `orderDecisions[].changed`、`finalOrder=4` 或保持 3/false | 参数改写 |

## 2. 日志前缀（logcat）

Java 侧以 `DDZAI` 为 tag 输出，同时镜像到 LSPosed 模块日志：

- `[DDZAI][BOOT]`：包名/进程、ClassLoader 描述；
- `[DDZAI][V8]`：V8 类定位结果、`candidate_r` 候选签名、`hook_r_ok`/`hook_r_failed`、
  `v8_scan_summary`、`loader_fallback_installed`；
- `[DDZAI][BATCH]`：List 长度、元素类与字段名、前若干项 `name/cacheKey/type/pkg/file/text head`、`target=...`；
- `[DDZAI][INJECT]`：`prelude_injected attempt=N trigger=first_batch|target_batch execute=... result=...` 或
  `prelude_inject_failed reason=execute_method_missing ... t_candidates=[...]`。

JS 侧的阶段输出走 `console.log("[DDZAI][JS] ...")`（能否进 logcat 取决于微信 V8 的 console 实现），
更可靠的是状态文件 `DDZ_AI_Enhance_Status.json`。

## 3. 关键真机事实（2027-01-01/02）

- 微信 appbrand 进程里有**两份 V8 类**：`lpparam.classLoader`（`PathClassLoader`）与 Activity 使用的
  `DelegateLastClassLoader`。小游戏 JS 实际运行在后者加载的 V8 上；只 Hook 前者不会收到任何 `V8.r` 回调。
- `V8.r` 的签名：`public java.lang.Object com.eclipsesource.mmv8.V8.r(java.util.ArrayList, java.lang.String, com.eclipsesource.mmv8.ExecuteDetails)`；
  `V8.t` 的 7 参签名：`public java.lang.Object com.eclipsesource.mmv8.V8.t(java.lang.String, java.lang.String, int, java.lang.String, java.lang.String, int, com.eclipsesource.mmv8.ExecuteDetails)`。
- **禁止对 V8 实例做哈希**：`V8.hashCode()` 会调原生 `_identityHash`，在 `JSRuntimeLooper` 线程上会 SIGSEGV
  （2027-01-01 真机 tombstone：`Java_com_eclipsesource_mmv8_V8__1identityHash`）。已注入/重试计数用
  `WeakReference` 身份列表实现（`DDZAIEnhanceEntry.java`）。
- wxapkg 485：`V8.r` 批次不含 `src/Unity/Module*`（Unity 子包在 485 未加载，`src/Unity/runtime.js` 定义在主包但 `rt.m` 为空）。
  四人斗地主与托管已迁到 Cocos：`GameGlobal.txHappy`。
- 485 Cocos 叫分链路：`g.S.qa.Ja().order(a)` → `g.S.Fh.WPh(a)` → `g.S.Jb.Uh().dD`（trustType，1/9 为本地托管）/
  `g.S.Jb.YQh()`（当前最高叫分，3=未叫，4/5/6=1/2/3 分）/ `g.pG().Jh`（PlayingMethod，7=四人斗地主）。
  托管自动“不叫”走 `T2c` 定时/托管分支 → `order(false)` → `WPh(false)`（CGa=0）；手动叫分按钮为 `order(3..6)`。
- 手牌：`g.OH.instance.xg(0)` 返回 `g.Wo` 牌集（`Size()`、`la(i)`）；牌 `Number()` 映射
  `1=A, 2=2, 3..13=3..K, 14=小王, 15=大王`（`NumberToLevel` 1..13、14/15）。

## 4. 状态文件（DDZ_AI_Enhance_Status.json）

`ddz.ai_enhance_status.v2` 字段：`preludeStarted/storageReady/runtimeFound/factoryWrapped/hooked/lastStage/stageHistory`；
`cocos`：`gFound/wphWrapped/ihgWrapped/ctWrapped/jaWrapped/orderWrapped/orderWrapCount/wphCalls[]/ihgCalls[]/ctCalls[]/orderDecisions[]`。
`orderDecisions[]` 每条：`phase='cocos_order'`、`trust`、`playingMethod`、`players`、`handSize`、`currentMaxOrder`、
`score`、`bombCount`、`longBombCount`、`fourJokerBomb`、`totalBombCount`、`desiredOrder`、`originalArg`、`finalOrder`、`changed`、`reason`。

## 5. 采集方式

```bash
adb logcat -c
adb logcat -v threadtime > session.logcat.txt   # 操作期间持续采集
# 操作：微信 → 欢乐斗地主 → 四人斗地主 → 开局/托管叫分
adb shell su -c 'cat /data/media/0/Android/data/com.tencent.mm/MicroMsg/wxanewfiles/<hash>/DDZ_AI_Enhance_Status.json'
adb shell su -c 'cat /data/media/0/Android/data/com.tencent.mm/MicroMsg/wxanewfiles/<hash>/DDZ_AI_Enhance_Log.json'
```

注意：完整 logcat / 状态文件只留本机；不要上传含账号、设备序列号、聊天内容的原始日志。
