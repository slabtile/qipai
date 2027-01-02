# DDZ AI Enhance v4 — Stage 12/13 本地 Agent 构建说明

## 版本基线
- 仓库 slabtile/qipai，分支 ai-enhance-4p-stage2。
- 当前源码基线 e60a6cf3c55a9e6ba83c6e512fb0d924efdd8147。
- 目标：微信 8.0.81、wxapkg 485、四人斗地主 PlayingMethod=7、Android 13 / MIUI 14 / LSPosed 2.2.1。
- CI 成功：Run 53280783980（进度/报告生成）；源码完整验证 Run 53280630653。
- 本次只修改四人斗地主受信任托管出牌链，不扩大到三人玩法、手动出牌或服务端托管。

## Stage 12 — 首出性能优化
1. 首出时复用本轮 JG.Nuh/MH 原生候选，不再为搜索再次调用完整原生候选枚举。
2. PatternGenerator 返回的独立牌集副本不再重复 new Wo 克隆；原始可变输出缓冲继续独立复制。
3. Monte-Carlo 不再对全部候选逐个模拟；默认仅对快速评分前 16 个候选执行最多 12 次模拟，其余使用轻量风险先验。原生合法性、四人白名单和最终输出校验保持不变。
4. 新增 catalogReusedPlayCandidates、riskCandidatesEvaluated、riskCandidateLimit、riskSampleCount、riskSamplingMs、searchDurationMs、hookDurationMs、nativeMIcMs 等耗时/工作量字段。

## Stage 13 — 地主与运行态状态恢复
1. 地主只读 g.S.Xb.Dw 或 g.S.Xb.ghd()。kxa/YQh 是叫分分值，不再作为回退。权威值无效时 landlordSeat=-1，关闭 enemy pressure、urgent 和敌方风险采样。
2. Cocos 根对象发现覆盖 GameGlobal、注入根 G、global、window 及嵌套 GameGlobal，兼容 worker/子 V8。
3. wx/FS 不可用时改为长周期低频重试；初次 Cocos 探测 50ms，未发现时 100ms 轮询，发现后 500ms。
4. mIc Hook 增加代理实例/原型匹配容错、native error/no-context/mismatch 诊断；w_ 返回时刷新状态。
5. cocos.playDecisions 保存最近 40 条，超出时滚动淘汰旧项。

## 同步（PowerShell）
先检查工作区，保护本地修改；禁止 git reset --hard、git clean -xfd 或删除用户 keystore。
```powershell
git status --short
git fetch origin --prune
git switch ai-enhance-4p-stage2
git pull --ff-only origin ai-enhance-4p-stage2
git rev-parse HEAD
```
以远端当前最新 HEAD 为准。CI 会自动生成 AIEnhancePrelude.java、索引和报告，不要 checkout 成 detached HEAD 或覆盖本地未提交文件。

## 环境要求
- Windows 10/11、Git Bash、JDK 17、Node.js 20、Python 3。
- Android SDK Platform 35，Build Tools 36.0.0（aapt2、d8、zipalign、apksigner）。
- LSPosed/Xposed API JAR；通过 XPOSED_API_JAR 指向本机 API JAR。
```powershell
$env:ANDROID_SDK_ROOT = 'D:\Android\Sdk'
$env:ANDROID_HOME = $env:ANDROID_SDK_ROOT
$env:XPOSED_API_JAR = 'D:\Android\libs\api-93.jar'
java -version
node --version
python --version
```

## 生成与测试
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
任何测试失败都必须修复真实原因并完整重跑，不得跳过测试或降低牌型限制。检查生成的 android/src/ddz/aienhance/AIEnhancePrelude.java 与源码一致。

## 构建与安装
```bash
bash android/build.sh
```
APK 输出：build/DDZ_AI_Enhance.apk。Agent 必须回报 APK 绝对路径、大小、SHA-256、实际 HEAD、构建日志和测试结果。
签名注意：首次构建可能生成 build/ddz-ai.keystore。后续覆盖安装必须保持同一 keystore；删除或重建会导致 adb install -r 可能签名不一致。不得上传 keystore。
```powershell
adb devices -l
adb install -r .\build\DDZ_AI_Enhance.apk
```
在 LSPosed 启用 DDZ AI Enhance，作用域只勾选微信 com.tencent.mm，重启微信。不要卸载微信或清除斗地主缓存包。

## 真机验收清单
至少实测 3–5 局，并记录叫分结束到首张牌实际发出的时间；覆盖正常叫分地主、全员不叫自动地主、自己地主首出、农民首出、跟牌、队友领出、敌方剩 1–2 张、残局及无合法跟牌过牌。
必须确认：
- DDZ_AI_Enhance_Status.json 和 DDZ_AI_Enhance_Log.json 修改时间随新对局更新，而不是旧文件。
- cocos.gFound=true、cocos.playHooked=true、cocos.mIcWrapped=true。
- cocos.diag.mIcCalls 与 mIcCtx 随托管增长；若 mIcNoCtx 或 mIcMismatch 增长，查看 lastMIcContext。
- cocos.playDecisions 有本轮实际决策记录；Java prelude_injected 不能代替 JS 决策生效证据。
- 首出 catalogReusedPlayCandidates=true；riskCandidatesEvaluated 不超过 riskCandidateLimit（默认16），同时记录 riskSamplingMs、searchDurationMs、hookDurationMs。
- 地主来源匹配 Dw/ghd()；Dw=-1 且 getter 无效时，即使叫分数据有残留，也必须保持 landlordSeat=-1、urgent=false、pressure=false、riskSamplingUsed=false。
- 统计叫分结束→首张出牌实测时间，与旧版本同类牌局对照；不得仅凭源码声称达到某个毫秒数。

## 上传回归数据
上传新 Status、Log、Config JSON、微信游戏进程的 adb logcat -v threadtime，以及每局叫分结束/首张出牌时间。上传前遮盖 LAN IP、账号等个人标识。

## 验证边界
本轮源码已消除首出重复候选枚举、收敛采样工作量，并补上运行态发现/地主/Hook 诊断。CI 源码测试、策略压力测试、Java 测试与 Java 编译成功；这不等于新 APK 已在目标手机通过实战。三局旧日志没有有效 cocos.playDecisions，因此胜率和真机延迟改善幅度仍待新构建实测。
工程范围加权进度估算为 94%；这是代码实现与自动化验证范围估计，不代表实战胜率、运行时等价率或真机交付完成率。