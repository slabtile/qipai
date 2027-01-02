# DDZ AI Enhance v5 — Stage 14 本地 Agent 构建说明

## 版本基线

- 仓库：`slabtile/qipai`
- 分支：`ai-enhance-4p-stage2`
- Stage 14 源码生成基线：`781c1c47101f6f65ba161b36bd82802c3408362d`
- 目标环境：微信 8.0.81 / wxapkg 485 / 四人斗地主 PlayingMethod=7 / Android 13 / MIUI 14 / LSPosed 2.2.1
- GitHub Actions：Run `53286648995`，结论 `success`。完整 JS 测试、500 手牌压力测试、运行时测试、Java 测试及 Java 编译通过。
- 本版只修改四人斗地主客户端受信任托管逻辑；三人模式、手动出牌和服务端托管不得改变。

## 一、Stage 14 本轮修复内容

### 1. 防止非本机轮次出牌

从 wxapkg 485 原始代码确认：T2c 在事件 `2633` 收到当前视角座位后，会通过约 100ms 的延迟回调触发 `w_()`，旧版延迟回调不再复核座位。旧版 Hook 只判断受信任托管/玩法/人数，没有检查当前轮次，因此存在回调跨轮次后仍进入出牌提交链的竞态。

新版增加两道门禁：
- 监听 `g.M` 的 `2633` 轮次事件，记录 `currentTurnChair`、`currentTurnSeq`、`currentTurnAt`。
- 只有当前视角座位为本机 `0`、事件新鲜（默认不超过 1500ms）、且该轮次序号未提交过，才允许调用原生 `w_()`。
- 门禁拒绝时直接不调用原生 `w_()`；不能只跳过 AI 评分，因为原生 `w_()` 后面会继续执行 `mIc → fJ → HKj`。
- `mIc` 决策前重新核验轮次；`fJ()` 发包前再检查一次轮次序号。如果准备牌集期间轮次变化，阻止最终原生提交。
- 同一轮次序号只能提交一次，避免延迟/重复回调导致重复出牌。

默认参数：
- `turnEventId = 2633`
- `maxTurnEventAgeMs = 1500`

关键状态字段：`turnEvents`、`currentTurnChair`、`currentTurnSeq`、`currentTurnAt`、`turnGuardAccepted`、`turnGuardRejected`、`turnGuardNonLocal`、`turnGuardUnknown`、`turnGuardStale`、`turnGuardDuplicate`、`turnGuardLateSubmitSuppressed`、`lastTurnGuard`。

### 2. 修复第三局后半段余牌状态失效

三局日志中第三局后半段出现 `remaining_exceeds_deck_total`。四个原生 `xg()` 手牌数量仍然有效，但历史出牌累计与实时手牌快照不一致，旧版把可信的座位剩余数量也全部判为无效，造成地主角色可读、但 `landlordRoleKnown=false`，从而关闭 urgent/pressure。

新版规则：
- 四个座位的 `xg()` 都返回有效数量时，以它们作为实时剩牌的权威值，即使历史计数不一致也保留 `remainingValid=true`。
- 历史不一致仍会令 `unseenValid=false`，关闭隐藏牌/Monte-Carlo 风险采样；绝不拿错误历史推断对手手牌。
- `xg()` 明确返回 0 代表该座位已空手，不再用滞后的 `GB()` 正数覆盖。
- 若 `xg()` 有缺失或无效，才按旧有受限回退与 108 张守恒规则处理，不使用固定 25 张猜测。

### 3. 减少决策热路径的文件 I/O

- Log JSON 在初始化时加载一次，内存保留最近 200 条；追加决策不再每手都重读、解析和完整重写旧 JSON。
- Log 写入默认合并延迟 120ms。
- Status 写入默认合并延迟 80ms，只输出最近 12 条精简决策快照；完整决策信息仍保存在 Log JSON。
- 默认风险采样统一为最多 16 个优先候选、每个最多 12 次模拟。

这减少同步序列化和文件操作对托管时延的影响，但首出时延的真实变化必须在目标手机上重测，不能仅从源码推算。

## 二、同步最新源码（PowerShell）

先检查本地工作区，保护本地未提交文件；禁止执行 `git reset --hard`、`git clean -xfd`，不要覆盖用户本地修改。

```powershell
git status --short
git fetch origin --prune
git switch ai-enhance-4p-stage2
git pull --ff-only origin ai-enhance-4p-stage2
git rev-parse HEAD
```

以远端分支实际 HEAD 为准。描述文件新增后仓库可能再次生成索引/报告提交，因此不要固定 checkout 到旧 SHA。不要删除 `build/ddz-ai.keystore`、日志、配置或本地原始资料。

## 三、编译环境

- Windows 10/11
- JDK 17
- Node.js 20
- Python 3
- Git Bash
- Android SDK Platform 35
- Android Build Tools 36.0.0，包含 `aapt2`、`d8`、`zipalign`、`apksigner`
- LSPosed/Xposed API JAR，通过 `XPOSED_API_JAR` 提供

```powershell
$env:ANDROID_SDK_ROOT = 'D:\Android\Sdk'
$env:ANDROID_HOME = $env:ANDROID_SDK_ROOT
$env:XPOSED_API_JAR = 'D:\Android\libs\api-93.jar'
java -version
node --version
python --version
```

## 四、生成注入源码与本地测试

注意：`src/ai_prelude.js` 和 `android/src/ddz/aienhance/AIEnhancePrelude.java` 是生成文件。必须先运行 `python tools/build_module.py`，不要手动编辑生成文件。

```powershell
python tools/build_module.py
node --check src/bid_evaluator.js
node --check src/play_evaluator.js
node --check src/runtime_state.js
node --check src/pattern_generator.js
node --check src/play_search.js
node --check src/runtime_hook.js
node --check src/ai_prelude.js
node tests/test_bid_evaluator.js
node tests/test_play_evaluator.js
node tests/test_runtime_state.js
node tests/test_pattern_generator.js
node tests/test_play_search.js
node tests/test_play_hook.js
node tests/test_play_stress.js
node tests/test_runtime_hook.js
bash tests/run_java_tests.sh
bash -n android/build.sh
```

Stage14 回归必须完整通过，尤其是 `tests/test_play_hook.js`：非本机轮次、未知轮次、过期轮次、重复回调、`mIc` 期间轮次变化后阻止 `fJ()`、历史牌数漂移时使用原生 `xg()`，以及 `xg()=0` 不被旧 `GB()` 覆盖。不得跳过、删除或放宽这些断言。

## 五、构建 APK

```bash
bash android/build.sh
```

APK 输出：`build/DDZ_AI_Enhance.apk`。Agent 必须回报 APK 绝对路径、大小、SHA-256、实际 Git HEAD、完整测试结果和构建日志。

签名注意：首次构建可能生成 `build/ddz-ai.keystore`。后续 `adb install -r` 必须保持同一 keystore；删除或重建可能导致签名不一致。不得把 keystore 上传到 GitHub。

## 六、安装与启用

```powershell
adb devices -l
adb install -r .\build\DDZ_AI_Enhance.apk
```

在 LSPosed 启用 `DDZ AI Enhance`，作用域只勾选微信 `com.tencent.mm`，重启微信。不要卸载微信、清理斗地主缓存包或重置用户游戏数据。

## 七、真机验收：必须覆盖的场景

至少进行 3–5 局四人斗地主，分别覆盖：

1. 本机座位 0 轮到出牌，正常托管出牌。
2. 轮到其他座位 1/2/3，本机不应发起托管提交。
3. 快速连续轮次切换，模拟 100ms 延迟回调跨轮次。
4. 同一轮次重复回调，只允许一次提交。
5. 在 `mIc` 生成牌集期间发生轮次切换，`fJ()` 必须拦截提交。
6. 第三局后半段余牌数与历史累计不一致时，检查 `xg()` 权威数和隐藏牌采样关闭行为。
7. 空手牌座位 `xg()=0`，确认不会被旧 `GB()` 正数恢复。
8. 正常地主/农民、队友领出、地主剩 1–2 张、残局、炸弹及无合法跟牌。

### 轮次安全验收

- 正常托管决策应有 `turnChair=0`、`turnGuardAccepted=true`，且 `turnSeq` 与最新的本机轮次事件一致。
- 发生非本机轮次拒绝时，`turnGuardNonLocal` 增加；该拒绝记录必须有 `originalTrustGiveCalled=false`、`nativeMIcCalled=false`、`nativeFJCalled=false`。
- 未知/过期/重复轮次分别观察 `turnGuardUnknown`、`turnGuardStale`、`turnGuardDuplicate`。
- 若轮次在牌集准备中途切换，`turnGuardLateSubmitSuppressed` 增加；该次 `fJ()` 不得调用原生提交。
- 如果整局没有触发拒绝计数，不代表修复失效；只有实际发生非本机/过期/重复回调时才应计数。

### 余牌与 AI 策略验收

- 四座位 `xg()` 全有效、历史总数矛盾时，应看到 `remainingValid=true`、`remainingReason=native_xg_counts_authoritative_history_mismatch`、可信 `remainingBySeat`。
- 同一记录应看到 `unseenValid=false`、`riskSamplingUsed=false`，防止历史异常继续进入隐藏牌采样。
- `xg()=0` 必须保留 0，不被 `GB()` 正数覆盖。
- 最终增强器选牌的 `selectedRuleAllowed` 必须为 true；如果触发 `no_legal_4p_response_pass`，结合手牌/上家牌/候选来源核查，不能为了减少过牌而发送不合法牌。
- 记录叫分结束至首张出牌的实际时间，并对比 Stage12/13 同类局；报告 `hookDurationMs`、`riskSamplingMs`、`searchDurationMs`。不得声称没有实测的毫秒级改善。

## 八、回传数据

上传新版本的：
- `DDZ_AI_Enhance_Status.json`
- `DDZ_AI_Enhance_Log.json`
- `DDZ_AI_Enhance_Config.json`
- 微信游戏进程 `adb logcat -v threadtime`
- 每局开始、叫分结束、首张出牌时间及异常回合的说明

上传前遮盖 LAN IP、账号等个人信息。保留原始文件，不要只上传截图或过滤后的片段。

## 九、验证边界

本次 GitHub Actions Run `53286648995` 已通过源码语法/策略测试、Stage14 轮次和余牌回归、500 手牌压力测试、Java 测试及 Java 编译。CI 成功不等于新 APK 已在目标手机通过实战。三局旧日志没有当前轮次座位记录，不能反向断言第三局的某一手已经证实越权；本轮修复的是从 wxapkg485 源码确认的延迟回调竞态，并用新轮次日志验证是否真正封堵。

工程范围加权进度估算为 95%。这是代码实现与自动化验证范围的估计，不代表实战胜率、运行时等价率或真机交付完成率。