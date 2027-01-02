# DDZ AI Enhance v5 — Stage 16 本地 Agent 编译说明

## 目标与分支

- 仓库：`slabtile/qipai`
- 分支：`ai-enhance-4p-stage2`；始终编译远端最新 HEAD。
- 游戏：微信 8.0.81 / wxapkg 485 / 四人斗地主 PlayingMethod=7。
- 设备：Redmi 23049RAD8C / Android 13 / MIUI14 / LSPosed 2.2.1。
- 只修改四人斗地主本地受信任托管策略；手动出牌、其他玩法、服务端托管及原生规则校验保持不变。

## Stage 16 修复内容

### 第一局：对子 8 时打对子 10，不拆 J 炸弹

旧日志 `2027-01-02T11:44:25.318Z` 记录 AI 拆四张 J 打对子 J；候选日志没有用户指出的对子 10。新版修正：
- 跟牌枚举时，原生 `g.MH` 的 `bxa` 传入上家目标牌 `lastGive`，`wG` 传入本机手牌。
- 计算完整四张同点炸弹损失；普通非紧急跟牌时，只要有不拆弹的合法候选，就禁止拆弹对子/单张。因此对子 10 可用时应使用对子 10，保留 J 炸弹。

### 第三局：对子 9 时正常使用对子 J

旧日志 `2027-01-02T11:50:29.565Z` 只把两个炸弹候选送入评分，然后以 `bomb_saved` 过牌；起手快照有两张 J，之前未见打出。旧版 MH 把整手牌误传为 `bxa`，遗漏对子 J。

新版修正后，两张 J（不属于四张同点炸弹）应作为合法对子候选进入原生校验，并压过对子 9。

### 炸弹保护例外

一手走完仍最高优先级；对方出炸弹或进入 urgent/pressure 时，按原有规则允许动用炸弹；如果普通跟牌只有拆弹候选则保留炸弹。不会放宽 eRule4P CardType 白名单，也不会绕过 `g.sA/g.Jtc`。

新增字段：`native_MH_follow_target`、`bombSplitFilteredCandidates`、`nativeRejectedReasons`、`nativeRejectedSamples`。

## 同步源码（PowerShell）

保护本地未提交修改。禁止 `git reset --hard`、`git clean -xfd`；不要删除或重建签名密钥。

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
- `XPOSED_API_JAR` 指向 LSPosed/Xposed API JAR。

```powershell
$env:ANDROID_SDK_ROOT = 'D:\Android\Sdk'
$env:ANDROID_HOME = $env:ANDROID_SDK_ROOT
$env:XPOSED_API_JAR = 'D:\Android\libs\api-93.jar'
java -version
node --version
python --version
```

## 生成和完整回归

`src/ai_prelude.js` 和 `android/src/ddz/aienhance/AIEnhancePrelude.java` 是生成文件，不要手工修改。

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

必须全部通过，尤其确认：
1. 四张 J + 一对 10，面对对子 8 必须选择对子 10。
2. 两张 J（非炸弹）面对对子 9，必须生成并选择对子 J。
3. 只有拆炸弹的普通跟牌时保留炸弹；urgent/pressure 或对方出炸弹时仍能拦截。
4. MH 跟牌参数 bxa 是目标牌，不是本机整手牌。
5. Stage14/15 轮次门禁、四人白名单、余牌一致性及 Status 快照测试不能跳过。

## 构建和安装

```bash
bash android/build.sh
```

APK：`build/DDZ_AI_Enhance.apk`。Agent 应回报实际 Git HEAD、APK 绝对路径、大小、SHA-256、所有测试结果和构建日志。

```powershell
adb devices -l
adb install -r .\build\DDZ_AI_Enhance.apk
```

必须沿用同一个 `build/ddz-ai.keystore`。LSPosed 只勾选微信 `com.tencent.mm` 作用域，然后重启微信；不要清理小游戏缓存或卸载微信。

## 真机回归（至少 3–5 局）

1. 地主出对子 8，本机有对子 10 和四张 J：观察是否打对子 10 并保留 J 炸弹。
2. 地主出对子 9，本机只有对子 J：观察是否生成 `native_MH_follow_target` 并打出对子 J。
3. 本机对子 J 属于四张同点炸弹且没有其他安全对子：普通回合应保留炸弹。
4. urgent/pressure 或对方出炸弹时，确认仍能按策略拦截。
5. 出现过牌时检查 `nativeRejectedReasons`，区分牌型未注册、候选不在手牌、原生比较器拒绝和候选生成遗漏。

回传新 APK 的 Status/Log/Config JSON 和微信进程 `adb logcat -v threadtime`。保留原始文件并遮盖账号/网络标识。

GitHub Actions Run `53295557988` 已通过 Stage 16 源码自动化测试和 Java 编译；新 APK 仍需手机实战验证。工程范围加权进度估算为 97%，不代表实战胜率或真机交付完成率。
