# DDZ AI Enhance v5 — Stage 15 本地 Agent 构建说明

## 目标与分支

- 仓库：`slabtile/qipai`
- 分支：`ai-enhance-4p-stage2`；编译以远端分支最新 HEAD 为准。
- 目标：微信 8.0.81 / wxapkg 485 / 四人斗地主 PlayingMethod=7 / Android 13 / MIUI14 / LSPosed 2.2.1。
- 本阶段只修改四人斗地主本地受信任自动托管策略及 Status 诊断；手动出牌和其他玩法不变。

## Stage 15 修复内容

第 2 局 `2027-01-02T11:01:16.922Z`：队友 chair 2 打四张炸弹，地主 chair 1 紧接本机 chair 0 行动，地主还有 20 张。本机有 2 个合法候选，旧版仍无条件按 `protect_teammate` 过牌。

新版仅在上家为队友、地主 seat=1、地主剩余数量有效、未见牌池有效、牌型被采样器支持时，对地主做 64 次确定性抽样。若采样风险大于 0，取消本次队友保护提前过牌，进入候选评分和原生合法性复核；若风险为 0、历史不可信、地主不在下一位、牌型不支持或估算异常，则继续保护队友。不会绕过四人 CardType 白名单或 `g.sA/g.Jtc` 原生校验。

新增字段：`landlordNextAfterSelf`、`teammateLeadThreatRisk`、`teammateLeadThreatSamples`、`teammateLeadThreatSampled`、`teammateLeadThreatReason`、`teammateProtectionBypassed`。

Stage 14 Status 停更原因为 Cocos 事件总线及监听器上下文形成循环引用，导致 JSON stringify 失败并被空 catch 吞掉。本版排除 `turnListenerBus` / `turnListener`，仅记录 `turnListenerBusAttached`，并记录 `statusWriteFailures` / `lastStatusWriteError`。

## 同步源码（PowerShell）

先检查工作区，保护本地未提交修改。禁止 `git reset --hard` 或 `git clean -xfd`，不要删除 keystore。

```powershell
git status --short
git fetch origin --prune
git switch ai-enhance-4p-stage2
git pull --ff-only origin ai-enhance-4p-stage2
git rev-parse HEAD
```

## 编译环境

- JDK 17、Node 20、Python 3、Git Bash。
- Android SDK Platform 35、Build Tools 36.0.0。
- `XPOSED_API_JAR` 指向 LSPosed/Xposed API JAR。

```powershell
$env:ANDROID_SDK_ROOT = 'D:\Android\Sdk'
$env:ANDROID_HOME = $env:ANDROID_SDK_ROOT
$env:XPOSED_API_JAR = 'D:\Android\libs\api-93.jar'
java -version
node --version
python --version
```

## 生成和回归

`src/ai_prelude.js` 与 `android/src/ddz/aienhance/AIEnhancePrelude.java` 是生成文件，先运行 `tools/build_module.py`，不要手改生成文件。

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

必须通过 Stage 14 旧测试及 Stage 15 新增测试：地主下一位且可能压过队友牌时允许防守拦截；风险为 0 或地主不在下一位时仍保护；更高炸弹风险可识别；状态事件总线循环引用不再中断 Status 写入。不能跳过或放宽断言。

## 构建和安装

```bash
bash android/build.sh
```

APK 输出 `build/DDZ_AI_Enhance.apk`。Agent 应回报 APK 绝对路径、大小、SHA-256、实际 Git HEAD、全部测试结果和构建日志。

```powershell
adb devices -l
adb install -r .\build\DDZ_AI_Enhance.apk
```

后续更新必须沿用 `build/ddz-ai.keystore`；不可删除、重建或上传它。LSPosed 只勾选微信 `com.tencent.mm` 作用域，然后重启微信；不要清理小游戏缓存。

## 真机验收（至少 3–5 局）

1. 队友出单张/对子/三张，地主 seat=1，检查地主可压时是否防守拦截。
2. 队友出四张炸弹/六张长炸，地主 seat=1，检查 `teammateProtectionBypassed` 与实际出牌。
3. 地主不为 seat=1 时，不应仅因地主之后会行动就提前抢队友牌。
4. 地主 seat=1 但采样风险为 0 时，仍应保护队友。
5. 历史牌池无效或牌型不支持时，不得凭未知牌信息压队友。
6. 检查没有非本机轮次出牌、重复出牌或延迟跨轮提交。
7. 检查 Status 时间戳持续变化、`turnListenerBusAttached=true`、`statusWriteFailures=0`，Log 和 Status 都持续更新。

重点关注：`landlordNextAfterSelf`、`teammateLeadThreatRisk`、`teammateLeadThreatSamples`、`teammateLeadThreatSampled`、`teammateLeadThreatReason`、`teammateProtectionBypassed`、`turnGuardAccepted/Rejected`、`turnListenerBusAttached`、`statusWriteFailures/lastStatusWriteError`。

遇到 `no_legal_4p_response_pass` 时同时核对手牌、上家牌、候选来源和被拒绝类型；不得绕过白名单或原生合法性校验。

## 回传资料

上传新 APK 的 Status/Log/Config JSON 和微信游戏进程 `adb logcat -v threadtime`，注明异常回合。上传前遮盖账号与网络标识并保留原始文件。

GitHub Actions Run `53290953012` 已通过源码自动化验证；新 APK 仍需手机实战回归。工程范围加权进度估算为 96%，不代表胜率、运行时等价率或真机交付完成率。
