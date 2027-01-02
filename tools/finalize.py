#!/usr/bin/env python3
from pathlib import Path
import csv
import hashlib
import json
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "analysis/ai_enhance_4p"
OUT.mkdir(parents=True, exist_ok=True)

calibration = subprocess.check_output(
    [sys.executable, str(ROOT / "tools/calibrate_bid_thresholds.py"), "--samples", "300000", "--seed", "2401"],
    text=True,
)
calibration_obj = json.loads(calibration)
(OUT / "AI_Bid_Heuristic_Calibration.json").write_text(
    json.dumps(calibration_obj, ensure_ascii=False, indent=2) + "\n",
    encoding="utf-8",
)

paths = [
    "docs/ORIGINAL_AI_ANALYSIS.md",
    "docs/INSTALLATION.md",
    "docs/DEVICE_DIAGNOSTICS.md",
    "docs/AI_PLAY_STRATEGY_STAGE3_8.md",
    "src/bid_evaluator.js",
    "src/play_evaluator.js",
    "src/runtime_state.js",
    "src/pattern_generator.js",
    "src/play_search.js",
    "src/runtime_hook.js",
    "src/ai_prelude.js",
    "tools/build_module.py",
    "tools/calibrate_bid_thresholds.py",
    "tools/finalize.py",
    "android/AndroidManifest.xml",
    "android/assets/xposed_init",
    "android/build.sh",
    "android/src/ddz/aienhance/DDZAIEnhanceEntry.java",
    "android/src/ddz/aienhance/AIEnhancePrelude.java",
    "tests/test_bid_evaluator.js",
    "tests/test_play_evaluator.js",
    "tests/test_runtime_state.js",
    "tests/test_pattern_generator.js",
    "tests/test_play_search.js",
    "tests/test_play_hook.js",
    "tests/test_play_stress.js",
    "tests/test_runtime_hook.js",
    "tests/run_java_tests.sh",
    "tests/java_stubs/de/robv/android/xposed/IXposedHookLoadPackage.java",
    "tests/java_stubs/de/robv/android/xposed/XC_MethodHook.java",
    "tests/java_stubs/de/robv/android/xposed/XposedBridge.java",
    "tests/java_stubs/de/robv/android/xposed/callbacks/XC_LoadPackage.java",
    "tests/java_stubs/android/util/Log.java",
    "tests/java_stubs/android/app/Activity.java",
    "tests/java_stubs/android/app/Instrumentation.java",
    "tests/java_test/src/ddz/aienhance/DDZAIEnhanceEntryTest.java",
    "tests/java_test/appsrc_full/com/eclipsesource/mmv8/V8.java",
    "tests/java_test/appsrc_badsig/com/eclipsesource/mmv8/V8.java",
    "tests/java_test/appsrc_noexec/com/eclipsesource/mmv8/V8.java",
    ".github/workflows/ai-enhance-4p.yml",
    "analysis/ai_enhance_4p/AI_Enhance_Progress_Report.md",
    "analysis/ai_enhance_4p/Stage10_11_Repair_Report.md",
    "DDZ_AI_Enhance_v2_描述.md",
    "analysis/ai_enhance_4p/AI_Bid_Heuristic_Calibration.json",
    "analysis/ai_enhance_4p/AI_Original_Source_Evidence.csv",
    "analysis/ai_enhance_4p/DEVICE_VALIDATION_REPORT.md",
    "analysis/ai_enhance_4p/AI_Play_Strategy_Config.json",
    "analysis/ai_enhance_4p/device_logs/2027-01-02_stage3_8_session/README.md",
    "analysis/ai_enhance_4p/device_logs/2027-01-02_stage3_8_session/DDZ_AI_Enhance_Status.json",
    "analysis/ai_enhance_4p/device_logs/2027-01-02_stage3_8_session/DDZ_AI_Enhance_Log.json",
    "analysis/ai_enhance_4p/device_logs/2027-01-02_stage3_8_session/DDZ_AI_Enhance_Config.json",
    "analysis/ai_enhance_4p/device_logs/2027-01-02_stage3_8_session/ddzai_logcat_excerpt.txt",
    "analysis/ai_enhance_4p/device_logs/2027-01-02_ai_play_sessions/README.md",
    "analysis/ai_enhance_4p/device_logs/2027-01-02_ai_play_sessions/s5_first_ai_play_Status.json",
    "analysis/ai_enhance_4p/device_logs/2027-01-02_ai_play_sessions/s5_first_ai_play_Log.json",
    "analysis/ai_enhance_4p/device_logs/2027-01-02_ai_play_sessions/s6_landlord_unknown_Status.json",
    "analysis/ai_enhance_4p/device_logs/2027-01-02_ai_play_sessions/s6_landlord_unknown_Log.json",
    "analysis/ai_enhance_4p/device_logs/2027-01-02_ai_play_sessions/s7_landlord_fix_Status.json",
    "analysis/ai_enhance_4p/device_logs/2027-01-02_ai_play_sessions/s7_landlord_fix_Log.json",
    "analysis/ai_enhance_4p/device_logs/2027-01-02_ai_play_sessions/s8_highcard_Status.json",
    "analysis/ai_enhance_4p/device_logs/2027-01-02_ai_play_sessions/s8_highcard_Log.json",
    "analysis/ai_enhance_4p/device_logs/2027-01-02_ai_play_sessions/s9_pool_Status.json",
    "analysis/ai_enhance_4p/device_logs/2027-01-02_ai_play_sessions/s9_pool_Log.json",
    "analysis/ai_enhance_4p/Stage15_Repair_Report.md",
    "analysis/ai_enhance_4p/LOCAL_AGENT_BUILD_STAGE15.md",
    "analysis/ai_enhance_4p/device_logs/2027-01-02_stage14_session/README.md",
    "analysis/ai_enhance_4p/device_logs/2027-01-02_stage14_session/DDZ_AI_Enhance_Config.json",
    "analysis/ai_enhance_4p/device_logs/2027-01-02_stage14_session/DDZ_AI_Enhance_Log.json",
    "analysis/ai_enhance_4p/device_logs/2027-01-02_stage14_session/DDZ_AI_Enhance_Status.json",
    "analysis/ai_enhance_4p/device_logs/2027-01-02_stage14_session/logcat.txt",
    "analysis/ai_enhance_4p/Stage16_Repair_Report.md",
    "analysis/ai_enhance_4p/LOCAL_AGENT_BUILD_STAGE16.md",
    "analysis/ai_enhance_4p/Stage17_Repair_Report.md",
    "analysis/ai_enhance_4p/LOCAL_AGENT_BUILD_STAGE17.md",
    "analysis/ai_enhance_4p/device_logs/2027-01-02_stage15_session/README.md",
    "analysis/ai_enhance_4p/device_logs/2027-01-02_stage15_session/DDZ_AI_Enhance_Config.json",
    "analysis/ai_enhance_4p/device_logs/2027-01-02_stage15_session/DDZ_AI_Enhance_Log.json",
    "analysis/ai_enhance_4p/device_logs/2027-01-02_stage15_session/DDZ_AI_Enhance_Status.json",
    "analysis/ai_enhance_4p/device_logs/2027-01-02_stage16_session/README.md",
    "analysis/ai_enhance_4p/device_logs/2027-01-02_stage16_session/DDZ_AI_Enhance_Config.json",
    "analysis/ai_enhance_4p/device_logs/2027-01-02_stage16_session/DDZ_AI_Enhance_Log.json",
    "analysis/ai_enhance_4p/device_logs/2027-01-02_stage16_session/DDZ_AI_Enhance_Status.json",
]
rows = []
for relative in paths:
    target = ROOT / relative
    if not target.exists() or not target.is_file():
        continue
    data = target.read_bytes()
    rows.append({
        "path": relative,
        "bytes": len(data),
        "sha256": hashlib.sha256(data).hexdigest(),
    })

with (OUT / "AI_Enhance_Source_Index.csv").open("w", encoding="utf-8-sig", newline="") as stream:
    writer = csv.DictWriter(stream, fieldnames=["path", "bytes", "sha256"])
    writer.writeheader()
    writer.writerows(rows)

bomb_rate = calibration_obj.get("bomb_rule_trigger_rate")
report = f"""# 四人斗地主托管 AI 增强 v3 进度报告

## v2 基础能力

- 微信 8.0.81 / wxapkg 485 的 V8 注入链路、Cocos 运行时发现和叫分 hook 已有真机验证记录。
- 保留既定叫分策略：托管最高叫 1 分；5 个炸弹，或 4 个炸弹且至少一个 5–8 张长炸时才考虑叫 1 分；四王炸计一个炸弹；已有玩家叫 1 分或更高则放弃。
- 当前随机发牌模型中的叫分门槛触发频率为 {bomb_rate}。该数字是样本触发频率，不是胜率。

## Stage 3–8 出牌策略基础

- Stage 3：优先识别合法的一手走完候选，避免队友保护分支错过立即获胜。
- Stage 4：识别地主/农民阵营；跟队友牌时默认不抢出牌权。紧急拦截需依赖经守恒校验的剩余牌数。
- Stage 5：增加整手牌结构评分，估计炸弹、长炸、对子、三张、单张和连续结构的拆牌成本。
- Stage 6：按双副牌张数从当前手牌和出牌历史扣减未知牌池，以固定种子进行有限采样；牌池不可信时关闭风险评分。
- Stage 7：增加 beam-style 同手牌分解搜索。默认深度 2、宽度 8、节点预算 120、最多搜索 10 个首选候选。
- Stage 8：新增固定牌局、策略单测、Cocos hook 集成测试和 500 手牌确定性压力测试。

## Stage 9 原生候选与状态校验

- 新增 `src/pattern_generator.js`，复用 wxapkg 485 原版 `Otc.mIc` 使用的 `new g.JG().Nuh(target, hand, out)`，并合并 `MH/Ltc` 与原版输出；保留来源、去重、截断、生成耗时和异常指标。
- 新增 `src/runtime_state.js`，严格验证双副牌剩余牌池和座位余牌总量；座位余牌 + 已出牌历史必须守恒为 108。多座位未知或状态矛盾时，禁止用推测值触发 urgent/pressure/队友保护。
- 手牌大小上限由 25 调整为 33；默认原生候选上限 512。所有进入评分的候选仍通过原生 `g.sA/g.Jtc`，提交前再次复核。
- 新增 `tests/test_runtime_state.js` 与 `tests/test_pattern_generator.js`，并将其加入 CI。
- **边界：** mock 单测只能确认接口编排和守护逻辑；原生 Nuh 在真实 wxapkg/V8 下的候选覆盖率、耗时和真机胜率仍待设备验证。

## Stage 10 四人规则强约束\n\n- 四人 eRule4P 白名单为 CardType 1,2,3,4,5,6,8,10,15,26,28；候选、搜索 catalog、output 写回均过滤。\n- 禁止三带单、双王炸、三王炸和炸弹带牌；保留三带对子、飞机带对子及注册的四王炸。无合法跟牌时清除非法原始输出。\n\n## Stage 11 未知庄家保护\n\n- 庄家座位未知时 enemyRemaining=-1，关闭 urgent/pressure 和敌方威胁采样，不再把队友误判为敌方。\n\n## 安全边界\n
- 只在 PlayingMethod=7、四人局、本地 ClientTrust（trustType 1/9）的自动 w_() 托管调用中修正出牌。
- 原版 Otc.mIc 先执行；新层在其输出上进行比较和必要修正；后续继续走原版 fJ 及其网络发送流程。
- 候选由原版 g.MH / g.Ltc 产生，并通过 g.sA / g.Jtc 验证；选中后再次校验。
- 手牌或上下文不可用、候选生成失败、选择异常或二次校验失败时，保留原版 mIc 输出。
- 手动出牌、服务端托管、非四人玩法和旧 Unity ModuleInGameBase 路径不改动。

## 真机测试（2027-01-02，session 1–9；Stage 9 之后的重新验证待完成）

- 真机：Redmi 23049RAD8C / Android 13 / LSPosed v2.2.1 / 微信 8.0.81 / wxapkg 485；日志见 `analysis/ai_enhance_4p/device_logs/2027-01-02_stage3_8_session/`。
- 注入与 Cocos 挂接正常（`prelude_injected`、`cocos_order_wrapped`、`cocos_play_hooked`、`mIcWrapped=true`、`wWrapped=true`、`playHooked=true`）；叫分改写正常（`score=28.4 → order=4`）。
- **Stage 3–8 出牌决策 `playDecisions=0`**：`diag` 实测 `wkc=1`、`pd=13`、`dD∈{1,9}`、`wCalls=0`、`mIcCalls=0`、`hkjCalls=null`。
  485 `T2c.yn` 在 `dD∈{1,9}` 时判断 `Wkc || lG() || v_c()`，`Wkc=1` → `q.stop()` 且不调用 `w_()`；
  `lG()` 对 `pd=13`（四人斗地主）为 false。客户端未发出任何出牌请求 → **本版托管出牌由服务端托管 AI 执行**。
- 结论：v3 策略层（挂在 `w_()`/`mIc()`）真机未获得决策机会；"托管不如原版"实为服务端原版托管；
  "显示托管不出牌、重开恢复"与 `q.stop()` 停表 + `w_()` 不执行一致（原版 485 状态机行为）。
- **Stage 3–8 真机验收（session 1–4）：未通过（阻塞于挂接点）；该阻塞已由 `forceClientTrustGive`（Wkc 覆盖）解除，见下节。

## AI 出牌增强真机生效（2027-01-02，session 5–9）

- `forceClientTrustGive`：四人斗地主（`pd` 13/105）下 `g.S.Gaa.Wkc` 读为 0 → `T2c` 重新调用 `w_()`。实测 `wkcForceHits≈500`、`wCalls = mIcCalls = hkjCalls = playDecisions`（5–18 次/局）。
- 日志：`analysis/ai_enhance_4p/device_logs/2027-01-02_ai_play_sessions/`（s5–s9 的 Status/Log JSON + README）。
- 真机暴露并已修复：炸弹乱用（资源分 9.5/12/16 + 非 urgent/pressure 过滤 + 只剩炸弹则 `bomb_saved` 过牌）；`landlordSeat=-1`（改读 `g.S.Xb.Dw`，未知地主不再当队友）；大牌/王成本（K0.32/A0.45/2 0.85/小王1.7/大王2.2）；`pressure` 区停用自动保护队友（队友剩 ≤2 张仍保护）；余牌读取兜底（`xg/GB`+108 校验+`zw` 按座位）。
- Stage 9 已将原生 `JG.Nuh` 纳入候选来源，预期改善提示候选偏窄；是否真实扩容、是否降低 `no_native_candidates`，必须以新构建的真机日志确认。
- 隐藏牌行为模型和四人对抗搜索仍属于后续阶段；当前搜索仍是同手牌拆解有限搜索。
- 评分/风险阈值仍为启发式，缺原版 vs 增强 AI 同等发牌对照统计。

## Stage 16：对子跟牌恢复与炸弹结构保护

- 第一局地主出对子 8，旧版选对子 J 拆四张 J，用户指出的对子 10 未进入旧候选日志；第三局地主出对子 9，旧候选只有炸弹，AI 以 bomb_saved 过牌，虽然起手快照有对子 J。
- 根因一：原生 wxapkg 485 Otc.ldb 的 MH 参数 bxa 应为目标牌，旧版跟牌枚举却传入本机整手牌，导致同牌型对子响应遗漏。Stage 16 改为传 lastGive，来源 native_MH_follow_target。
- 根因二：旧版拆四张炸弹代价不足。Stage 16 按完整四张炸弹数量损失计分，并在普通非紧急跟牌时硬保护：有安全合法候选就不拆弹；只有拆弹候选时保留炸弹。urgent/pressure、目标本身是炸弹及一手走完继续按原规则处理。
- 新增 nativeRejectedReasons / nativeRejectedSamples（最多 16 条）和 bombSplitFilteredCandidates，用于区分牌型未注册、候选不在手牌、原生比较器拒绝及炸弹保护。
- 回归覆盖四张 J 与对子 10 对抗对子 8、两张 J 对抗对子 9、MH 使用目标牌作为 bxa、urgent override。
- CI Run 53295557988：源码生成、JS 语法/策略/Hook/500 手牌压力测试、Java 测试和 Java 编译全部成功。Stage 16 真机验证仍 pending。

**工程范围加权进度：97%。** 此数值不代表实战胜率、运行时等价率或真机交付完成率。

## 自动化验证

本报告由 GitHub Actions 的最终生成步骤产出；只有此前的 Node 语法/单测、Cocos hook 集成、500 手牌压力测试和 Java 假 V8 编译/回归步骤全部成功，工作流才会执行到这里：
- tests/test_bid_evaluator.js
- tests/test_play_evaluator.js
- tests/test_runtime_state.js
- tests/test_pattern_generator.js
- tests/test_play_search.js
- tests/test_play_hook.js
- tests/test_play_stress.js
- tests/test_runtime_hook.js
- tests/run_java_tests.sh

自动化测试不等于真机验证，也不证明胜率提升。

## 专项进度估算

**工程范围加权进度：97%。** 这是代码实现和自动化验证范围的估算，不代表运行时等价率、实战胜率或真机成功率。Stage 17 已修复拆弹候选回填、炸弹回应过量、队友防守与复杂牌型威胁估计，并通过 CI；剩余重点是新 APK 真机验收、候选覆盖率校准和原版同发牌对照统计。

## 待完成验收

1. 在 Redmi / Android 13 / 微信 8.0.81 / LSPosed 环境安装 CI 通过后的 APK。
2. 覆盖地主/农民、队友领出、对手剩余 1–2 张、首出/跟牌、残局和连续多局。
3. 对照原版 AI 与增强 AI 的相同发牌样本，统计队友误压率、无机会漏出率、拆炸弹率、平均剩余手牌和胜负结果。
4. 检查 logcat、状态文件、CPU 时间及异常回退记录；未完成前不宣称实战强度或胜率提升。
"""
report = report.replace("工程范围加权进度：97%", "工程范围加权进度：98%")
report += """

## Stage 17：炸弹选择一致性与复杂牌型威胁估计

- 修复 Stage16 炸弹过滤后又从原始候选回填，导致部分炸弹被拆开。
- 对队友领出、地主紧接且采样威胁达到阈值的场景，优先安全普通牌；否则只允许完整炸弹防守。
- 对炸弹应答优先选择最小充分炸弹，避免以长炸或更高强度炸弹覆盖较小炸弹。
- 风险采样加入顺子、连对、三带二、飞机带对等已注册类型；分解搜索对拆完整炸弹增加代价。
- Stage17 CI Run 53301961141 已通过并生成注入代码；文档更新 Run 53302182803 也成功；新 APK 真机验收 pending。
- **工程范围加权进度：98%。** 不代表实战胜率或真机完成率。
"""
(OUT / "AI_Enhance_Progress_Report.md").write_text(report, encoding="utf-8")

print(json.dumps({
    "indexed_files": len(rows),
    "bomb_rule_trigger_rate": bomb_rate,
    "progress": "98%",
    "device_validation": "stage17_ci_passed_device_pending",
}, ensure_ascii=False, indent=2))
