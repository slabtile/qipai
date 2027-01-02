# DDZ AI Enhance v5 — Stage 17 本地 Agent 编译说明

## 目标版本

- 仓库：`slabtile/qipai`
- 分支：`ai-enhance-4p-stage2`，同步并编译远端最新 HEAD。本次 Stage17 源码提交 `30b62f4084367a4678d7ea33c98160dceb99a277`；CI 生成提交 `6e2a6b09a839909bb950e178fd0e302c9494d9ca`。
- 玩法：四人斗地主 `PlayingMethod=7`；微信 8.0.81 / wxapkg 485。
- 设备：Redmi 23049RAD8C / Android 13 / MIUI14 / LSPosed 2.2.1。
- 本阶段修复出牌策略，不改变手动出牌、服务端托管、其他玩法及原生规则比较链路。

## Stage 17 修复内容

1. **拆炸弹回归修复**：Stage16 的完整炸弹保护过滤后，后续代码错误地从原始候选列表重建可选集合，导致拆弹对子重新进入评分。Stage17 采用过滤交集，不允许后续分支回填已剔除候选。
2. **队友领出防守**：队友领牌、地主紧接且采样威胁不低于 0.5 时，先使用不拆炸弹的普通响应；若没有，才允许以最弱的完整炸弹拦截。仍不允许拆出部分炸弹。
3. **最小充分炸弹**：跟炸弹时，优先最小张数；同张数优先最低强度。避免四张炸弹可以解决却消耗六张长炸，或用四张 2 覆盖较小的四张炸弹。
4. **复杂牌型威胁估计**：风险采样加入顺子、连对、三带二、飞机带对；不再将这些已注册类型默认视为零威胁。
5. **拆弹感知搜索**：后续手牌分解搜索对损失完整四张炸弹增加代价；有限搜索权重调整为 0.44，仍受当前节点/宽度/深度上限约束。
6. **诊断字段**：`bombResponseMode`、`defensiveBombOverride`、`searchWeight` 与炸弹过滤数会进入 Log/Status 摘要，便于复核新局表现。

### 对本次两局日志的定向回归

- 第一局 turnSeq 58：不得将四张同点拆成对子；有安全普通牌时使用安全牌，无安全普通牌且地主下一手威胁高时用最弱完整炸弹。
- 第一局 turnSeq 66：地主出四张炸弹时，若四张普通炸弹足够，不得打六张长炸。
- 第一局 turnSeq 83：队友领对子、地主紧接且采样威胁高时，不得因为“保炸”而无条件过牌；应使用完整最弱炸弹（没有合法完整炸弹时仍保留原生安全行为）。
- 第二局 turnSeq 166：四张普通炸弹足够压制时，不得消耗四张 2。
- 第二局 turnSeq 182：顺子、三带二、飞机带对等隐藏牌型需纳入风险抽样。

## 同步与保护本地工程

先检查本地未提交改动。不要执行 `git reset --hard`、`git clean -xfd`，不要删除或重建签名密钥。

```powershell
git status --short
git fetch origin --prune
git switch ai-enhance-4p-stage2
git pull --ff-only origin ai-enhance-4p-stage2
git rev-parse HEAD
```

## 编译环境

- JDK 17、Node.js 20、Python 3、Git Bash。
- Android SDK Platform 35、Build Tools 36.0.0。
- `XPOSED_API_JAR` 指向可用 LSPosed/Xposed API JAR。

```powershell
$env:ANDROID_SDK_ROOT = 'D:\Android\Sdk'
$env:ANDROID_HOME = $env:ANDROID_SDK_ROOT
$env:XPOSED_API_JAR = 'D:\Android\libs\api-93.jar'
java -version
node --version
python --version
```

## 生成源码与完整回归

`src/ai_prelude.js` 和 `android/src/ddz/aienhance/AIEnhancePrelude.java` 是生成文件，不要手工修改。

```powershell
python tools/build_module.py
node --check src/play_evaluator.js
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

所有步骤必须通过，特别确认：
- 普通对子可以压时，绝不拆四张炸弹。
- 队友领牌、地主下一家且威胁采样高时，只能优先安全普通牌或完整的最小炸弹，不得拆炸弹。
- 炸弹回应使用最小张数、最低足够强度；不可无故使用更大的长炸或高强度炸弹。
- 已注册顺子、连对、三带二、飞机带对的威胁检测用固定隐藏牌样本得到正确结果。
- 四人玩法白名单、native legality、当前回合门禁及 Stage14–16 回归不能跳过。

## 构建和安装

```bash
bash android/build.sh
```

APK：`build/DDZ_AI_Enhance.apk`。Agent 应报告实际 HEAD、APK 绝对路径、文件大小、SHA-256、全部测试结果和构建日志。

```powershell
adb devices -l
adb install -r .\build\DDZ_AI_Enhance.apk
```

必须继续沿用当前 `build/ddz-ai.keystore`。LSPosed 只勾选微信 `com.tencent.mm` 作用域，然后重启微信；不要清除小游戏缓存或卸载微信。

## 真机验收要求

至少测试 5–10 局，覆盖以下场景并回传新的 Status/Log JSON 与 logcat：

1. 普通跟牌：有安全对子时不得拆四张同点炸弹。
2. 队友领牌、地主紧接：先用安全普通响应；没有时才使用完整最小炸弹。
3. 对方出四张炸弹：优先较小/较弱的足够炸弹，不用六张长炸或更高强度炸弹。
4. 首出顺子、连对、三带二、飞机带对：核对 threat sampling 和 search 记录。
5. 急迫残局与队友只剩 1–2 张：核对保护队友、压制地主与炸弹资源权衡。

本阶段 GitHub Actions Run `53301961141` 已通过，CI 自动生成的注入源码已归档。CI 通过只证明源码回归及自动化验证通过；不代表 APK 已在真机运行，也不代表胜率已经由统计样本证实。请保留新旧构建日志以便比较拆弹次数、炸弹消耗、队友误压、无机会漏出和实际胜负。
