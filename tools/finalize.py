#!/usr/bin/env python3
from pathlib import Path
import csv, hashlib, json, subprocess, sys
ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'analysis/ai_enhance_4p'
OUT.mkdir(parents=True,exist_ok=True)
cal=subprocess.check_output([sys.executable,str(ROOT/'tools/calibrate_bid_thresholds.py'),'--samples','300000','--seed','2401'],text=True)
cal_obj=json.loads(cal)
(OUT/'AI_Bid_Heuristic_Calibration.json').write_text(json.dumps(cal_obj,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
paths=[
'docs/ORIGINAL_AI_ANALYSIS.md','docs/INSTALLATION.md','docs/DEVICE_DIAGNOSTICS.md',
'src/bid_evaluator.js','src/runtime_hook.js','src/ai_prelude.js',
'tools/build_module.py','tools/calibrate_bid_thresholds.py','tools/finalize.py',
'android/AndroidManifest.xml','android/assets/xposed_init','android/build.sh',
'android/src/ddz/aienhance/DDZAIEnhanceEntry.java','android/src/ddz/aienhance/AIEnhancePrelude.java',
'tests/test_bid_evaluator.js','tests/test_runtime_hook.js','tests/run_java_tests.sh',
'tests/java_stubs/de/robv/android/xposed/IXposedHookLoadPackage.java',
'tests/java_stubs/de/robv/android/xposed/XC_MethodHook.java',
'tests/java_stubs/de/robv/android/xposed/XposedBridge.java',
'tests/java_stubs/de/robv/android/xposed/callbacks/XC_LoadPackage.java',
'tests/java_stubs/android/util/Log.java',
'tests/java_stubs/android/app/Activity.java',
'tests/java_stubs/android/app/Instrumentation.java',
'tests/java_test/src/ddz/aienhance/DDZAIEnhanceEntryTest.java',
'tests/java_test/appsrc_full/com/eclipsesource/mmv8/V8.java',
'tests/java_test/appsrc_badsig/com/eclipsesource/mmv8/V8.java',
'tests/java_test/appsrc_noexec/com/eclipsesource/mmv8/V8.java',
'.github/workflows/ai-enhance-4p.yml',
'analysis/ai_enhance_4p/AI_Enhance_Progress_Report.md','analysis/ai_enhance_4p/AI_Bid_Heuristic_Calibration.json','analysis/ai_enhance_4p/AI_Original_Source_Evidence.csv','analysis/ai_enhance_4p/DEVICE_VALIDATION_REPORT.md'
]
rows=[]
for rel in paths:
 p=ROOT/rel
 if not p.exists(): continue
 data=p.read_bytes()
 rows.append({'path':rel,'bytes':len(data),'sha256':hashlib.sha256(data).hexdigest()})
with (OUT/'AI_Enhance_Source_Index.csv').open('w',encoding='utf-8-sig',newline='') as f:
 w=csv.DictWriter(f,fieldnames=['path','bytes','sha256']);w.writeheader();w.writerows(rows)
bomb_rate=cal_obj.get('bomb_rule_trigger_rate')
report='''# 四人斗地主托管 AI 增强 v2 进度报告

## 本轮完成（v2 真机诊断与修复）

- 定位 v1 在真机完全无效的三层原因：① 小游戏 JS 运行在 Activity 的 `DelegateLastClassLoader` 加载的第二份 `com.eclipsesource.mmv8.V8` 上（v1 只钩了 PathClassLoader 的那份）；② wxapkg 485 不再通过 `V8.r` 批次加载 `src/Unity/ModuleInGameBase`（Unity 子包未加载），旧 module 58597 不存在；③ `WeakHashMap` 对 V8 实例做哈希触发原生 `_identityHash` SIGSEGV（`JSRuntimeLooper`），已改为 `WeakReference` 身份列表。
- Java 入口重写：全微信类加载器发现 V8（含 Activity/Instrumentation 回退）；`V8.r(List,String,ExecuteDetails)` 逐签名列出并 Hook；每个 V8 实例在首个脚本批次用 7 参 `V8.t(...)` 注入 JS prelude 一次（失败可重试）；`[DDZAI][BOOT|V8|BATCH|INJECT]` 分级日志。
- JS prelude 重写：v2 阶段状态机 + `DDZ_AI_Enhance_Status.json` 状态文件；存储就绪重试；wxapkg 485 Cocos 挂接——记录 `g.S.Fh.WPh`（叫分发送）、`g.S.Fh.Ihg`（托管请求）、`g.S.Jb.CT`（托管状态），并包装 `g.S.qa.Ja().order`（托管"不叫"为 `order(false)`），满足条件时改写为叫分。
- 真机验证：`prelude_injected` 成功；Cocos 挂接成功（`cocos_g_found` → `cocos_wph_wrapped` → `cocos_order_wrapped`）；`order(false)` 决策 3 次命中托管过滤（trust=1、PlayingMethod=7、players=4）；修复手牌来源（`g.OH.instance.xg(0)`）后首次成功改写（2027-01-02 10:05，`score=27.75 → finalOrder=6`）。
- 用户口径调整（2027-01-02）：最高只叫 1 分（`maxBidOrder=4`）；门槛改为炸弹牌力——5 个炸弹，或 4 个炸弹且至少一个多张炸（5/6/7/8 张同点）；四王炸计 1 个炸弹；他人已叫 1 分或更高时放弃。分数仍保留在决策记录中。
- 测试扩展：`tests/test_runtime_hook.js`（31 组，含 Cocos 路径/托管过滤/炸弹门槛/放弃规则）；`tests/test_bid_evaluator.js`（炸弹门槛）；`tests/run_java_tests.sh`（45 项 Java 假 V8 功能测试 + "V8 不得 hashCode"回归防线）。
- 文档：新增 `docs/DEVICE_DIAGNOSTICS.md`、`analysis/ai_enhance_4p/DEVICE_VALIDATION_REPORT.md`，更新 `docs/INSTALLATION.md`。

## 当前行为

- 仅在四人斗地主（PlayingMethod=7、4 人）、本地 ClientTrust（trustType 1/9）且托管自动"不叫"（`order(false)`/`order(0)`）时，按炸弹规则决定是否把 `false` 改为 `4`（叫 1 分）。
- 最高也叫 1 分；若他人已叫 1 分或更高，保持不叫。
- 手动叫牌（`order(3..6)`）、非四人玩法、非托管状态原样放行。
- 出牌阶段的托管（trustGive 等）仍是游戏原版 AI，未改动。

## 校准边界

原评分模型（18.5/20.8/23.2 门槛）的随机触发频率约 11.3%/4.1%/1.1%，仅作历史参考。v2 的炸弹门槛随机模型触发率见 `AI_Bid_Heuristic_Calibration.json` 的 `bomb_rule_trigger_rate`（'''
report += str(bomb_rate) + '''）。这些是发牌频率，不是胜率。

## 尚未完成

1. 炸弹门槛 + 只叫 1 分策略的最终真机牌局复核。
2. 出牌阶段托管 AI 增强（原版出牌策略强度不足，属于后续工作）。
3. 手动叫牌 / 非目标玩法对照的正式样本。

## 专项进度估算

**当前专项工程进度：80%。** 这是本次四人托管 AI 增强专项的工作范围加权估算，不代表真机运行成功率、胜率或最终交付完成率。注入链路、Cocos 叫分挂接、叫分改写与门槛策略已真机跑通；出牌策略增强仍未开始。

## 归档方式

本专项新建文件全部保存在 GitHub 分支 `ai-enhance-4p-stage1`；不生成完整源码 ZIP，不上传资料库。
'''
(OUT/'AI_Enhance_Progress_Report.md').write_text(report,encoding='utf-8')
print(json.dumps({'indexed_files':len(rows),'calibration':cal_obj.get('trigger_rates'),'bomb_rule_trigger_rate':bomb_rate,'progress':'80%'},ensure_ascii=False,indent=2))
