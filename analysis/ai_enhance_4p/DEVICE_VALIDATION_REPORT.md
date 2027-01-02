# DDZ AI Enhance v2 真机诊断与 Stage 3–8 出牌增强验证边界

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
4. 本报告中的真机样本发生在 Stage 3–8 出牌增强开发之前；不能作为新增策略的真机验证。

## 5. 尚未完成

- 炸弹门槛与「只叫 1 分」策略的最终真机牌局复核（需新构建安装后实际牌局样本）。
- Stage 3–8 源码已在 ai-enhance-4p-stage2 实现，但尚未在目标 Redmi 真机安装验证。
- 手动叫牌 / 非目标玩法对照的正式样本。


## 6. Stage 3–8 出牌增强：代码路径与真机验收状态（2027-01-02）

### 已完成的代码改造

- 新增 src/play_evaluator.js：手牌结构评分、拆牌成本、立即走完优先、队友保护及简单候选风险评分。
- 新增 src/play_search.js：对原生候选牌型进行有深度/宽度/节点上限的同手牌分解搜索。
- 更新 src/runtime_hook.js：仅在四人局、本地 ClientTrust（1/9）进入 Cocos w_() 托管时，包装原生 Otc.mIc；原版 mIc 先生成基线，新层修正输出，之后仍由原版 fJ 发送。
- 原生候选来自 g.MH / g.Ltc，合法性使用 g.sA / g.Jtc 检查，并在提交前再次检查。
- 新增 tests/test_play_evaluator.js、tests/test_play_search.js、tests/test_play_hook.js 和 tests/test_play_stress.js；stage2 CI 增加这些测试及 Java 假 V8 测试。

### 仍需真机确认

1. Otc.mIc 包装是否在 wxapkg 485 当前游戏会话中成功安装；状态对象应出现 cocos.mIcWrapped=true、cocos.wWrapped=true、cocos.playHooked=true。
2. 日志是否出现 phase=cocos_play，并分别覆盖首出、跟牌、队友出牌、地主即将走完、地主身份托管和农民身份托管。
3. 原版候选对象是否都能通过二次 g.sA / g.Jtc 校验；出现 hand_decode_mismatch、no_native_candidates 或 selected_candidate_revalidation_failed 时应保留原版输出。
4. 观察 CPU/卡顿和连续多局 hook 重挂情况。采样默认每个候选 24 次、最大 64 次；搜索默认 120 节点，均可配置关闭。
5. 用相同发牌样本与原版 AI 对照统计误压队友、错过一手走完、炸弹拆分、平均出牌次数和胜负结果。

**状态：源码已提交；GitHub Actions 和真实设备验收结果需分别确认。本报告不声称 Stage 3–8 已完成真机验证或胜率提升。**

## 7. Stage 3–8 真机测试结果（2027-01-02，session 1–4）

真机：Redmi 23049RAD8C / Android 13 / LSPosed v2.2.1 / 微信 8.0.81 / wxapkg 485。
按 v3 任务完成：拉取 `ai-enhance-4p-stage2` @ `cbcdef8` → 生成（10 段字符串常量）→ 自动化测试全过 → 构建 `build/DDZ_AI_Enhance.apk` → 安装 → 4 轮 logcat/状态采集（含 4 次重装诊断版）。
本轮日志已上传：`analysis/ai_enhance_4p/device_logs/2027-01-02_stage3_8_session/`。

### 7.1 结果

| 项 | 结果 |
|---|---|
| Java 注入（`prelude_injected`）、`cocos_g_found`、`cocos_order_wrapped`、`cocos_play_hooked` | ✅ 正常（`mIcWrapped=true, wWrapped=true, playHooked=true`） |
| 叫分改写 | ✅ 正常（13:16:53 `score=28.4 → order=4`，炸弹门槛满足叫 1 分） |
| Stage 3–8 出牌决策（`playDecisions`） | ❌ **0 条**——策略层从未被调用 |
| 客户端出牌请求（`g.S.Fh.HKj`） | ❌ 从未调用（`hkjCalls` 空） |

### 7.2 根因（diag 实测）

- `env`: `wkc=1`（服务器 `setEnableClientTrustAI`），`pd=13`（四人斗地主），`dD∈{1,9}`。
- 485 `T2c.yn`：`dD∈{1,9}` → 100ms 后 `Wkc || lG() || v_c()`；`Wkc=1` 时执行 `q.stop()`（停倒计时）且**不调用 `w_()`**。
  （`lG()` 是 pd∈{7,200}，跑得快一类；pd=13/105 才是四人斗地主，故 `lG()` 为 false。）
- `wCalls=0`、`mIcCalls=0`、`playDecisions=0`；`rSaCalls=38` 的调用栈为 UI `g.xL.pO → g.xL.yn → g.ov.MM → m3c.byb`（onGiveOp 查询），不是 T2c 托管分支。
- 客户端未发任何出牌请求（HKj 未调）→ **本版托管的出牌由服务端托管执行**。
- 由此：
  1. v3 策略层（包在 `w_()`/`mIc()` 上）在 485 真机没有机会生效；用户看到的"托管 AI"仍是服务端原版托管。
  2. "显示托管却不出牌，重开托管恢复" 与 `q.stop()` 停表 + `w_()` 不执行一致（原版 485 状态机行为，非 v3 策略错误）。

### 7.3 结论与待办

- **Stage 3–8 真机验收：未通过（阻塞于挂接点，非策略代码错误）**。需要通过 `Wkc=1` 路径重新定位客户端是否有其它本地托管出牌入口；若本版托管完全由服务端执行，则客户端 hook 无法影响出牌。
- 需要补：手动出牌 / 非目标玩法 / 服务端托管 对照样本，以及原版 vs 增强的牌局对照统计（当前尚无可比样本）。

## 8. AI 出牌增强真机生效（2027-01-02，session 5–9）

日志存档：`analysis/ai_enhance_4p/device_logs/2027-01-02_ai_play_sessions/`（s5–s9 的 Status/Log JSON + README）。

### 8.1 Wkc 覆盖 — 客户端托管链路重新生效

- 发现（session 1–4）：服务器下发 `setEnableClientTrustAI` → `g.S.Gaa.Wkc=1`；`T2c.yn` 在 `dD∈{1,9}` 时 100ms 后判断 `Wkc||lG()||v_c()`，`Wkc=1` → `q.stop()` 且不调 `w_()`；客户端零出牌请求（`hkjCalls` 无），出牌实际由服务端托管执行。
- 修复：`forceClientTrustGive=true` 时给 `g.S.Gaa.Wkc` 定义访问器 —— 四人斗地主（`pd=13/105`）读为 0，其它模式保持真值；`T2c` 因而重新调用 `w_()`。
- 实测（session 5）：`wkcForceHits=500`、`wCalls=18`、`mIcCalls=18`、`hkjCalls=18`、`playDecisions=18` —— 客户端托管出牌链路完整跑通。

### 8.2 真机暴露并已修复的策略问题

| 轮次 | 现象（日志证据） | 修复 |
|---|---|---|
| s5 | d0 用 4×6 炸弹压地主首出；d3 用 6×10 长炸 | 炸弹资源分 2.1/3.2/4.4 → 9.5/12/16；`choosePlay` 硬约束：非 urgent/pressure 且目标非炸弹 → 过滤炸弹，只剩炸弹则过牌（`bomb_saved`）；`pressure`(敌≤5) 时权重降档 |
| s5 | `landlordRemaining` 多为 -1，`urgent` 不触发 | `cocosReadRemainingBySeat` 逐座位容错 + `GB()` 回退 + 108 张一致性校验 + `proxy.zw` 按座位累计（25−已出）兜底 |
| s5/s6 | s6 整局 13 次 `protect_teammate` 全过 | 根因 `landlordSeat=-1`（系统自动分配地主时 `kxa=0`）→ `sameSide` 把所有人当队友；修复：`cocosReadLandlordSeat` 优先读 `g.S.Xb.Dw`，`sameSide` 未知地主返回 null |
| s7 | d13 用大王压单张（原版会用 2） | 大牌/王资源分：K0.32/A0.45/2 0.85/小王1.7/大王2.2，pressure risk 权重 1.7→1.4（复现场景下 2 胜出） |
| s8 | d7 `pressure=true`（地主仅 4 张）仍 `protect_teammate` 过牌 | pressure 区停用自动保护队友（改由评分选最便宜压制）；s9 追加：若队友剩余 ≤2 张（即将走完）仍保护 |
| s8 | 候选池普遍 1–2 个（原生提示列表） | 调用 `g.MH({bxa,wG,nYb:true})` 尝试全量枚举（跟牌再用 `g.Jtc` 过滤）；候选去重、上限 80→160、记录 `rawCandidateCount` |

### 8.3 真机生效后的剩余问题（见描述文件第 11 节）

- `nYb=true` 未见扩容（s9：`rawCandidateCount == candidateCount`，2/1/7/3/2/3/9）→ 候选仍以原生提示为主。
- `no_native_candidates` 回退原版（s9 d2/d7：要不起 long bomb 等）；`lastGiveStrength` 已记录便于核对。
- 评分/风险阈值仍为启发式，缺大量真实样本校准；无原版 vs 增强的同等样本对照统计。


## 9. Stage 9 代码优化（2027-01-02，待自动化与真机验证）

- 新增原生模式候选采集器：复用 wxapkg 485 原版 `Otc.mIc()` 内使用的 `new g.JG().Nuh(target, hand, out)`，并合并 `MH/Ltc` 提示与原版决策。仍由 `g.sA/g.Jtc` 做原生合法性检查。
- 新增严格双副牌状态验证：未见牌池按 108 张牌数扣除；座位剩余牌数 + 已出牌数守恒；多座位未知或牌数不一致时禁用依赖该状态的风险/队友判断，而不是使用 25 张固定推断。
- 手牌解码上限扩大到 33；候选上限默认 512；新增来源统计、耗时、重复、截断、错误和候选预览日志。
- 新增 `tests/test_runtime_state.js` 与 `tests/test_pattern_generator.js`，更新 `tests/test_play_hook.js`、CI 测试入口和构建打包脚本。
- **验证状态：** 源码已提交至 `ai-enhance-4p-stage2`；本节不代表 GitHub Actions 已通过，也不代表已在目标手机构建、安装或经过实战。必须等 Actions 和新一轮真机日志后才能关闭验收。


## 9. Stage 9 三场实战日志复核与 Stage 10/11 修复（2027-01-02）

日志目录：`analysis/ai_enhance_4p/device_logs/2027-01-02_stage9_session/`。

实际日志累积统计发现 125 条 `cocos_play` 决策中有 6 条最终选择不符合四人模式注册表（5 条 CardType 7，1 条 CardType 25）；候选预览中还出现 CardType 13/14。另有 13 条地主座位未知的决策，其中 1 条错误触发 urgent/pressure。

修复已推送至 `ai-enhance-4p-stage2`：
- Stage 10：严格白名单 `1,2,3,4,5,6,8,10,15,26,28`，候选/搜索 catalog/最终 output 三处校验；无合法跟牌时清理非法输出。
- Stage 11：庄家身份未知时关闭敌方余牌推断、urgent/pressure 和敌方风险采样。

GitHub Actions #59 和 #60 均通过，包括完整 JS 测试、500 手牌压力测试、Java 测试及编译。**新 Stage 10/11 APK 尚未重新安装到目标手机，真机验收仍为 pending。**


## 10. Stage 12/13：三局新日志与修复范围（2027-01-02）

三局日志确认 Java V8 hook/注入发生，但无 [DDZAI][JS] 决策输出且状态 JSON 未更新；逆向证据确认 Dw/ghd() 是可信地主字段、kxa/YQh() 不能回退。

Stage 12/13 实现多全局根发现、wx/FS 长重试、50ms 首探测和 100ms 等待态轮询、首出 catalog 复用、候选副本 clone 减少、Monte-Carlo shortlist 限额、地主源修正和 Hook 匹配/耗时诊断。设备验收仍 pending，必须由新 APK Status/Log 证明。


## 11. Stage 14：三局实战复核与修复（2027-01-02）

### 可由旧日志确认

- 174 条 play 决策、49 次受信任 `w_()`/native `mIc()`；Status/Log 已更新。三局最终增强器选择未发现白名单违规。
- 第三局后半段 `remaining_exceeds_deck_total` 连续出现，导致地主角色仍有值但角色状态被判无效，urgent/pressure 被关闭。
- 旧日志没有逐手的当前轮次座位/轮次序号，不能用它直接断言某条已提交的牌确实发生在非本机回合。

### 代码改动

- 依据原版 T2c 的事件 2633 和 100ms 延迟 `w_()` 路径，增加本机座位 0 的轮次门禁、事件新鲜度 1500ms、同轮防重复，以及 `fJ()` 提交前二次核验。
- 四个 `xg()` 有效时以原生实时手牌数维持 seat remaining；历史计数偏差只禁用 unseen 推断；空 `xg()` 不再被过期 GB 值覆盖。
- Log 采用 200 条缓存 + 120ms 合并写，Status 采用 80ms 合并写和 12 条轻量决策摘要。

真机仍 pending：只有新的 turn guard/status/log 记录和实测轮次行为可以确认装机效果；CI 不代替真机验收。
## 12. Stage 14 三局日志与 Stage 15 修复依据（2027-01-02）

- 三局共 30 条 play 决策、6 条 order 决策；30/30 本机回合门禁成功，地主角色可识别；最终增强器出牌均满足四人白名单。
- 第 2 局 2027-01-02T11:01:16.922Z：本机 seat 0，上家队友 seat 2 出四张炸弹，地主 seat 1（本机过牌后的下一位）仍有 20 张；AI 有 2 个合法候选，却以 protect_teammate 无条件过牌，随后由地主接手。
- 三条 no_legal_4p_response_pass 都是应对六张长炸 CardType 26，原生候选为白名单禁止的 7/13/14；暂未证实漏掉合法候选，因此安全过滤保留。
- 2 条 bomb_saved 发生在地主剩 12/10 张且候选只剩炸弹；保留炸弹资源规则。
- Status JSON 停在初始化时间而 Log 正常增长。根因为 Cocos event bus 循环引用；Stage 15 排除总线/监听器引用并增加写入失败计数和循环引用测试。
- Logcat 未见微信 fatal exception / SIGSEGV；其他系统及第三方应用异常不属于本模块证据。

Stage 15 仅在地主 seat 1、队友领先、历史牌池可信、牌型支持采样时，对地主做 64 次确定性隐藏牌抽样。如果风险大于 0，队友保护分支让位于正常候选评分；否则仍保护队友。真机验收见 LOCAL_AGENT_BUILD_STAGE15.md。

## 13. Stage 15 三局对局与 Stage 16 修复依据（2027-01-02）

日志：`analysis/ai_enhance_4p/device_logs/2027-01-02_stage15_session/`。
- 三局共 40 条 `cocos_play`、7 条 `cocos_order`；40/40 本机轮次门禁接受，`wCalls/mIcCalls/HKj` 均有 40 次记录，Status 持续更新。
- 第一局 `2027-01-02T11:44:25.318Z`：地主出对子 8；候选日志有对子 9 和对子 J，但没有用户指出的对子 10；最终选对子 J，从四张 J 中拆出两张。
- 第三局 `2027-01-02T11:50:29.565Z`：地主出对子 9，进入评分的两个候选均为炸弹，AI 因 `bomb_saved` 过牌。该局起手 WPh 快照有两张 J，之前的出牌记录没有显示这两张 J 被打出。
- wxapkg 485 原版 `Otc.ldb(a,b,e)` 明确以当前目标牌作为 `g.MH` 参数 `bxa`，本机手牌作为 `wG`；旧收集器误传整手牌。Stage 16 已修正并将该来源记录为 `native_MH_follow_target`。
- Stage 16 加入四张同点炸弹损失计数、普通跟牌硬保护及候选拒绝原因遥测。
- 15 次 no_legal 中，多条针对 5–7 张长炸，候选涉及四人模式未注册 CardType 7/13/14；不放宽白名单。
- 12 次 protect_teammate 暂无充分证据认定为错过必压牌；地主座位为 2 或 3，没有触发 Stage15 的 landlord seat 1 下一手分支。
- Status 的 `lastStage=module_poll_gave_up` 与 `playHooked=true`、`mIcWrapped=true` 并存，且有 40 次托管决策；这是通用 Runtime module poll 未找到另一入口，不代表 Cocos 斗地主 Hook 停止。

Stage 16 GitHub Actions Run `53295557988` 已成功；目标手机尚未安装 Stage 16 APK。请重点复测对子 8→对子 10（保留 J 炸弹）及对子 9→对子 J，并检查新增候选来源/拒绝原因遥测。


## Stage 17：真机 Stage16 日志复盘与 AI 决策强化（2027-01-02）

- 输入：`device_logs/2027-01-02_stage16_session/` 两局真机日志；本轮不是新 APK 真机测试。
- 第一局 turnSeq 58：队友对子领出，后续地主紧接本机且采样威胁为 1.0；AI 把四张同点牌拆成对子压队友，尽管同回合有完整炸弹响应。日志 `bombSplitFilteredCandidates=1` 证明候选曾被过滤，但输出仍选择了拆弹对子。
- 根因：Stage16 先构造保留完整炸弹的候选列表，后续禁止炸弹的逻辑却重新从原始 `valid` 列表筛候选，把被过滤的拆弹对子重新放行。Stage17 改为候选过滤交集，只允许逐层缩窄，不能从原始候选回填。
- 第一局 turnSeq 66：地主出四张炸弹，本机使用六张长炸压制；同一轮已有四张、强度足够的普通炸弹。Stage17 对炸弹回应采用“最小张数优先、同张数最低强度优先”，保留长炸和高强度炸弹。
- 第一局 turnSeq 83：队友领对子，下一手地主采样威胁约 0.906，AI 仍以 `bomb_saved` 过牌。Stage17 在“队友领出 + 地主紧接 + 采样威胁至少 0.5”时，先寻找不拆炸弹的普通响应；如果没有，才允许用最小的完整炸弹防守；不允许拆出部分炸弹。
- 第二局 turnSeq 166：地主出小炸弹，本机有四张普通炸弹和四张 2，旧评分选择了四张 2。Stage17 的最小充分炸弹过滤优先保留较小强度且同张数的合法炸弹，不能为了残余手牌分数消耗更大的炸弹。
- 第二局 turnSeq 182：首出单张与五张组合的风险排序中，旧采样器对顺子、三带二、连对、飞机带对等复杂牌型默认返回 false，产生虚假的零威胁。Stage17 增加已注册 eRule4P 类型的隐藏牌型检测；仍以随机余牌采样为基础，属于概率估计而非完美信息。
- 搜索层现在为拆完整炸弹的后续分解路径增加代价，且将有限搜索分值权重由 0.22 提升至 0.44；节点/宽度/深度预算仍受限。
- 保留原生牌型生成、`g.sA/g.Jtc` 原生校验、四人 CardType 白名单、回合门禁和输出二次校验；不对未注册类型放行。
- 新增 Stage17 单测与 Cocos Hook 集成回归；GitHub Actions Run `53301961141` 已成功生成注入代码并通过全部 JavaScript、Hook、500 手牌压力测试及 Java 编译。可交给本地 Agent 编译；新 APK 真机验收仍待完成。
- **本阶段自动化/源码完成不等于真实胜率已经提高。** 新 APK 尚未在设备实测；需后续多局记录比较拆炸弹率、炸弹回应消耗、队友误压率、有效过牌率和胜负。
