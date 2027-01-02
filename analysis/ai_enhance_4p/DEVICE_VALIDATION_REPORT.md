# DDZ AI Enhance v2 真机诊断与验证报告

- 日期：2027-01-01 ~ 2027-01-02（UTC+8）
- 分支：`ai-enhance-4p-stage1`（本地构建副本，基线 `52d39dc`）
- 设备：Redmi 23049RAD8C，Android 13 / API 33，Magisk，LSPosed v2.2.1 (7912)，微信 8.0.81 (3240)
- 小游戏包：wxapkg 485（`_468376753_485` 主包 + 41 个分包；旧 483 `_-1565087784_483` 仍在设备）

## 1. 上一版（v1, 52d39dc）为什么完全没生效

| 层 | 结论 | 证据 |
|---|---|---|
| B V8 Hook | v1 只钩了 `lpparam.classLoader`（PathClassLoader）里的 V8；小游戏 JS 实际跑在 appbrand1 Activity 的 `DelegateLastClassLoader@3650b5d` 加载的第二份 V8 上，`r` 从未被调用 | 探针轮 `v8_class_found source=activity_self ... DelegateLastClassLoader` 后才出现 `V8.r` 批次 |
| C 脚本批次 | v1 等 `ModuleInGameBase` 批次才注入；wxapkg 485 不再投递 `src/Unity/Module*` 批次（Unity 子包未加载） | session4/6 全部 65/66 个 `V8.r` 批次无 `src/Unity/Module*` |
| 自身 bug | `WeakHashMap` 集合对 V8 实例哈希 → `V8.hashCode()` 走原生 `_identityHash` → `JSRuntimeLooper` SIGSEGV（一轮小程序进不去的根因） | tombstone `Java_com_eclipsesource_mmv8_V8__1identityHash`，改为 `WeakReference` 身份列表后消失 |

## 2. 修复（v2）

- Java `DDZAIEnhanceEntry`：在所有微信类加载器（lpparam / context / Activity / Instrumentation 发现）中定位 V8 并 Hook `V8.r(List,String,ExecuteDetails)`；每个 V8 实例在**首个脚本批次**用 `V8.t(String,...,ExecuteDetails)` 注入 JS prelude 一次（失败可重试）；全程 `[DDZAI][BOOT|V8|BATCH|INJECT]` 分级日志；V8 实例身份跟踪不用 `hashCode`（`WeakReference` 列表）。
- JS `runtime_hook.js`：v2 阶段状态机 + 状态文件 `DDZ_AI_Enhance_Status.json`（阶段历史、Cocos 快照）；存储就绪重试；`GameGlobal.txHappy`（485 Cocos）挂接：
  - 记录 `g.S.Fh.WPh`（叫分发送）、`g.S.Fh.Ihg`（托管请求）、`g.S.Jb.CT`（托管状态）；
  - 包装 `g.S.qa.Ja().order`（含 `qa.Ja` 包装以便每局新逻辑对象自动挂接）：当参数为 `false`/`0`、`trustType ∈ {1,9}`、`g.pG().Jh === 7`、4 人时，读取 `g.OH.instance.xg(0)` 手牌（回退 `g.S.Xb.xg(0)`），调用评分器并决定是否改为 4（叫 1 分）。
- 旧 Unity runtime(module 58597 ReqOrder) 路径保留（同样走新评分规则）。
- 测试：`tests/test_runtime_hook.js`（31 组，含 Cocos 路径）、`tests/test_bid_evaluator.js`（炸弹门槛）、`tests/run_java_tests.sh`（45 项 Java 假 V8 功能测试，含“V8 不得 hashCode”回归防线）。

## 3. 真机证据摘要（去标识化）

- session6（2027-01-01 22:37）：`[DDZAI][INJECT] prelude_injected attempt=1 process=com.tencent.mm:appbrand1 trigger=first_batch ... V8.t(...) result=undefined`；沙盒出现 `DDZ_AI_Enhance_Status.json`：`preludeStarted=true, storageReady=true, runtimeFound=true`，但 `rtModuleCount=0`（485 无 Unity runtime 模块）。
- session8（2027-01-02 09:30~09:36）：Cocos 探针首轮。3 次 `WPh` 调用：手动 `number:4`（trust 0）；托管 `bool:false`（trust 9 / 1，maxOrder 0 / 4）；`Ihg(true)` → `CT(0,9)` → `WPh(false)` → `CT(0,1)` 顺序吻合 `T2c` 托管路径。
- session9（09:58）：`order` 包装生效，3 次 `order(false)` 决策均为 `reason=hand_unavailable`（`g.S.Xb.xg(0)` 不存在，手牌在 `g.OH.instance`）。
- session10（10:05）：修复手牌回退后首次成功改写：手牌 `大王+小王×2+2222+AAAA+JJJJ+...`，`score=27.75, bombCount=3, desiredOrder=6, originalArg=false → finalOrder=6, changed=true`；随后用户要求改为最高 1 分。

## 4. 策略调整（用户 2027-01-02 口径）

1. 最高只叫 1 分（`maxBidOrder=4`），不再出现 2/3 分。
2. 门槛改为炸弹牌力：**5 个炸弹**，或 **4 个炸弹且至少 1 个多张炸（5/6/7/8 张）**；四王炸计 1 个炸弹。
3. 若他人已叫 1 分或更高 → 放弃（`desired=4` 不大于 `currentMaxOrder` → 保持 `false`/3）。
4. 出牌阶段仍是原版托管 AI（未增强）。

## 5. 尚未完成

- 炸弹门槛与「只叫 1 分」策略的最终真机牌局复核（需新构建安装后实际牌局样本）。
- 出牌阶段托管 AI 增强（原版 trustGive 出牌策略未改）。
- 手动叫牌 / 非目标玩法对照的正式样本。
