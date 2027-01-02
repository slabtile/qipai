# DDZ AI Enhance v3 — Stage 10/11 本地 Agent 编译说明

> 用途：将本文件交给本地 Agent，按指定 GitHub 分支同步源码、运行测试、生成 Android Xposed/LSPosed 模块 APK，并安装到目标手机。  
> 本说明对应 Stage 10（四人斗地主牌型规则过滤）+ Stage 11（庄家未知时关闭敌方推断）的版本，不代表 Stage 12 或后续版本。

## 1. 版本基线

| 项目 | 值 |
|---|---|
| GitHub 仓库 | `https://github.com/slabtile/qipai` |
| 分支 | `ai-enhance-4p-stage2` |
| 本说明生成时最新提交 | `c7f998d1096cb2e0f00f48437b9deefc2cf9e13b` |
| 最新验证工作流 | [GitHub Actions #61](https://github.com/slabtile/qipai/actions/runs/53273757589) |
| 工作流状态 | success |
| 策略配置 Schema | `ddz.ai_play_strategy.stage3_11.v1` |
| 目标微信版本 | 8.0.81 |
| 目标小游戏包 | wxapkg 485 |
| 目标玩法 | 四人斗地主，PlayingMethod=7 |
| 生效范围 | 本地 ClientTrust，trustType=1/9；四人自动托管出牌 |
| Android 包名 | `ddz.aienhance` |
| APK 输出 | `build/DDZ_AI_Enhance.apk` |

**必须编译此分支最新 HEAD。** 本说明中的提交 SHA 是基线核对值；如果用户已经推送了后续提交，Agent 应先确认当前分支 HEAD，再按用户要求决定是否采用更新版本。不要切回 Stage 9 或更早提交。

## 2. 本次代码修复

### Stage 10：按四人原生牌型注册表过滤

原生 wxapkg 485 的 eRule4P 注册算法值为：

`1;4;6;8;9;10;12;15;21;27;32`

映射到当前运行时 CardType 白名单：

`1,2,3,4,5,6,8,10,15,26,28`

| CardType | 说明 | 本版本处理 |
|---:|---|---|
| 1 | 单张 | 允许 |
| 2 | 顺子 | 允许 |
| 3 | 对子（含原生该算法支持的对子） | 允许 |
| 4 | 连对 | 允许 |
| 5 | 三张 | 允许 |
| 6 | 连续三张主体/飞机主体，不带翅膀 | 允许 |
| 8 | 三带对子 | 允许 |
| 10 | 飞机带对子 | 允许 |
| 15 | 四张硬炸弹 | 允许 |
| 26 | 长炸 | 允许 |
| 28 | 四王特殊炸弹 | 允许 |

未注册或不符合结构的牌型不得进入 AI 决策：
- CardType 7：三带单张/连续三张带单张类。
- CardType 9：飞机带单张类。
- CardType 11：三带两单。
- CardType 12、13、14 等四张主体带牌。
- CardType 25：双王炸。
- CardType 27：三王炸。
- CardType 26 若候选实际混入其他点数，结构校验也必须拒绝。

注意：本模式允许三带对子、飞机带对子和四王炸；不要把它们误删。不能把三人斗地主规则套到 PlayingMethod=7。

代码防线：
1. 原生候选进入策略评分前检查牌型。
2. 搜索用的独立 catalog 同样过滤。
3. 最终写回原生 output 缓冲区前重新校验。
4. 跟牌没有合法候选时，清除非法原始 output 并按过牌路径返回，防止 UI 对不合法候选先播放选牌动画后再被原生规则拒绝。
5. 每个被选候选必须记录 `selectedRuleAllowed=true`。

### Stage 11：地主未知时关闭敌方威胁推断

- 只有余牌状态有效且地主座位有效（0–3）才允许建立 `landlordRoleKnown=true`。
- 地主未知时 `enemyRemaining=-1`，`urgent=false`、`pressure=false`。
- 不再把其他三个座位中最少余牌数直接当作敌方余牌数。
- 地主未知时不构造敌方座位采样数组，不运行依赖敌方座位的威胁风险采样。
- 继续保持未知地主时不执行队友保护误判的既有防护。

运行日志新增/使用的检查字段：
- `ruleRejectedCandidates`
- `ruleRejectedTypes`
- `catalogRuleRejectedCount`
- `originalRuleAllowed`
- `selectedRuleAllowed`
- `landlordRoleKnown`
- `opponentSeatCount`
- `riskSamplingUsed`

## 3. Windows 本地同步

在仓库目录中打开 PowerShell。先检查本地改动，不能用 reset/clean 命令覆盖 Agent 或用户自己的工作：

```powershell
git status --short
git fetch origin --prune
git switch ai-enhance-4p-stage2
git pull --ff-only origin ai-enhance-4p-stage2
git rev-parse HEAD
```

确认当前 HEAD 至少包含本说明的 Stage 10/11 修复。若 `git status --short` 显示用户未提交改动，先保留并确认这些改动，再继续；禁止为了同步而直接丢弃文件。

## 4. 编译环境

推荐：
- Windows 10/11。
- JDK 17（Java 源码目标为 Java 8）。
- Python 3。
- Node.js 20。
- Git for Windows / Git Bash。
- Android SDK Platform 35。
- Android SDK Build Tools 36.0.0，需包含 `aapt2`、`d8`、`zipalign`、`apksigner`。
- LSPosed/Xposed API 编译 JAR；或仓库本地 `build/api_classes` 已准备好。

构建脚本检查：
- `ANDROID_SDK_ROOT` 或 `ANDROID_HOME` 必须指向 Android SDK。
- `XPOSED_API_JAR` 必须指向可用于编译的 LSPosed/Xposed API JAR；若未设置，则必须存在 `build/api_classes`。
- 缺少 Android 35、Build Tools 36.0.0 或 API 编译包时，先配置环境，不要改源码绕过检查。

PowerShell 环境变量示例（路径请按实际 SDK 和 API JAR 位置替换）：

```powershell
$env:ANDROID_SDK_ROOT = "D:\Android\Sdk"
$env:XPOSED_API_JAR = "D:\Android\libs\api-93.jar"
java -version
python --version
node --version
adb version
```

将这些环境变量设置在启动 Git Bash/本地 Agent 的同一终端会话中，确保 Bash 子进程继承到它们。

## 5. 生成注入源码与运行自动化测试

在仓库根目录执行：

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

要求所有测试均通过。重点检查：
- 四人规则白名单允许/禁止用例。
- 非法原始候选被清理，不会作为最终输出。
- 只剩非法跟牌候选时正确按过牌处理。
- 三带对子、飞机带对子、四王炸仍可识别为允许牌型。
- 未知地主时不触发 urgent/pressure 和敌方风险采样。
- 旧叫分测试、原生候选生成测试、运行时 Hook 测试及 500 手牌压力测试不回归。

`tools/build_module.py` 会从源文件重新生成：
- `src/ai_prelude.js`
- `android/src/ddz/aienhance/AIEnhancePrelude.java`

这两个文件是生成文件，不要直接手工编辑；逻辑修改应落在其对应的 `src/*.js` 源文件。

## 6. 生成 APK

在仓库根目录的 Git Bash 中执行：

```bash
bash android/build.sh
```

脚本会再次运行 `tools/build_module.py`，然后编译 Java、运行 D8、打包、zipalign、签名并校验 APK。

成功产物：
`build/DDZ_AI_Enhance.apk`

如果脚本报告缺少：
- Android Platform 35：在 SDK Manager 安装 Android 15 / API 35。
- Build Tools 36.0.0：在 SDK Manager 安装对应版本。
- `XPOSED_API_JAR`：设置真实 LSPosed/Xposed API 编译 JAR 路径，不能用普通 Android SDK 替代。
- `aapt2/d8/zipalign/apksigner`：检查 Build Tools 36.0.0 的安装是否完整。

签名注意：
- 脚本第一次运行会在 `build/ddz-ai.keystore` 生成本地签名密钥。
- 之后更新安装同一模块时应保留该 keystore，否则新 APK 签名可能与手机已安装版本不一致，导致 `adb install -r` 更新失败。
- 这是本地构建签名，不是发布级密钥；不要公开上传 keystore 或密码。

## 7. 安装到手机

先连接目标 Redmi 手机并确认 ADB：

```powershell
adb devices -l
adb install -r build/DDZ_AI_Enhance.apk
```

如果安装报告签名不一致：
1. 先确认本地 `build/ddz-ai.keystore` 是否被误删/重建。
2. 优先找回之前构建使用的 keystore。
3. 只有确认无法恢复且用户接受移除旧模块时，才考虑卸载旧模块后重新安装；不要卸载微信。

安装后：
- 在 LSPosed 中启用 `DDZ AI Enhance` 模块。
- 作用域只勾选微信。
- 重启微信进程，再进入四人斗地主。
- 不要把模块作用域扩展到其他应用或其他游戏玩法。

## 8. 真机验收清单

至少运行 3–5 场四人斗地主，覆盖首出、跟牌、庄家/农民双方视角、队友领出、地主剩 1–2 张、炸弹对炸弹、残局与连续多局。

必须检查：

| 场景 | 验收要求 |
|---|---|
| 三带一 | 不进入最终 output，不触发无效牌动画 |
| 双王炸、三王炸 | 不被增强器选择 |
| 四张炸弹带牌 | 不被增强器选择 |
| 三带对子 | 按原生规则保留 |
| 飞机带对子 | 按原生规则保留 |
| 四王炸 | 按原生规则保留 |
| 庄家未知 | 不触发 urgent/pressure，不做敌方座位风险采样 |
| 无合法跟牌 | 正常过牌；不能先动画选非法牌再被拒绝 |
| 合法跟牌 | 正常提交，不因白名单误判而不出 |

日志验收：
- `selectedRuleAllowed` 对增强器最终选出的非空牌型应为 true。
- 不应再出现 CardType 7、9、11、12、13、14、25、27 被增强器选为最终输出。
- 未知地主时应为 `landlordRoleKnown=false`、`enemyRemaining=-1`、`urgent=false`、`pressure=false`、`riskSamplingUsed=false`。
- `no_legal_4p_response_pass` 需要结合原生候选来源和实际手牌确认，确保确实没有合法跟牌，不是候选生成器漏枚举。
- 记录候选生成耗时、候选数量、`ruleRejectedTypes` 和是否发生截断；检查有没有卡顿。

完成后将以下文件/信息上传到仓库或交回：
- `DDZ_AI_Enhance_Status.json`
- `DDZ_AI_Enhance_Log.json`
- 对应 `DDZ_AI_Enhance_Config.json`
- 相关 logcat（尽量保留游戏进程和 `DDZAI` 相关日志）
- 测试场景简述：首出/跟牌、地主/农民、出现的具体违规动画和时间点。

## 9. 当前验证边界

- Stage 10/11 GitHub Actions #59、#60、#61 均成功；#61 完成了生成注入源码、全部 CI 测试、Java 编译及报告/索引生成。
- 自动化通过不等于微信真实 V8 / wxapkg 运行时已验收。
- Stage 10/11 新版尚需在目标手机重新安装并进行真实牌局确认；在收到新日志前，不宣称动画问题已完全消除或胜率已有提升。
- 当前工程范围加权进度估算为 93%；该数字不是实战胜率、运行时等价率或交付完成率。

## 10. Agent 执行原则

1. 直接按本说明完成同步、测试、构建和安装；不要只返回计划。
2. 不改动三人斗地主及其他玩法逻辑；目标只限 PlayingMethod=7。
3. 不修改原有叫分策略和已通过的 V8/LSPosed 注入链。
4. 不删除用户的 keystore、日志、配置、原始 wxapkg 资料或未提交改动。
5. 若测试失败，定位失败用例并修复真正的根因，然后重跑完整测试；不得跳过失败用例、注释断言或降低规则要求以求 CI 变绿。
6. 如果 APK 生成成功，报告 APK 精确路径、文件大小、SHA-256、版本基线和测试结果。
7. 真机问题必须结合最新 Log/Status/logcat 定位，不得仅凭模拟测试推断修复成功。
