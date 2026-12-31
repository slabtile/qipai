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
'docs/ORIGINAL_AI_ANALYSIS.md','docs/INSTALLATION.md',
'src/bid_evaluator.js','src/runtime_hook.js','src/ai_prelude.js',
'tools/build_module.py','tools/calibrate_bid_thresholds.py','tools/finalize.py',
'android/AndroidManifest.xml','android/assets/xposed_init','android/build.sh',
'android/src/ddz/aienhance/DDZAIEnhanceEntry.java','android/src/ddz/aienhance/AIEnhancePrelude.java',
'tests/test_bid_evaluator.js','tests/test_runtime_hook.js',
'tests/java_stubs/de/robv/android/xposed/IXposedHookLoadPackage.java',
'tests/java_stubs/de/robv/android/xposed/XC_MethodHook.java',
'tests/java_stubs/de/robv/android/xposed/XposedBridge.java',
'tests/java_stubs/de/robv/android/xposed/callbacks/XC_LoadPackage.java',
'.github/workflows/ai-enhance-4p.yml',
'analysis/ai_enhance_4p/AI_Enhance_Progress_Report.md','analysis/ai_enhance_4p/AI_Bid_Heuristic_Calibration.json','analysis/ai_enhance_4p/AI_Original_Source_Evidence.csv'
]
rows=[]
for rel in paths:
 p=ROOT/rel
 if not p.exists(): continue
 data=p.read_bytes()
 rows.append({'path':rel,'bytes':len(data),'sha256':hashlib.sha256(data).hexdigest()})
with (OUT/'AI_Enhance_Source_Index.csv').open('w',encoding='utf-8-sig',newline='') as f:
 w=csv.DictWriter(f,fieldnames=['path','bytes','sha256']);w.writeheader();w.writerows(rows)
report='''# 四人斗地主托管 AI 增强 v1 进度报告

## 本轮完成

- 静态追踪原生叫地主托管路径：`ViewCtrlOrderScore.Show()` 在 `Trust != Normal` 时直接走 `OnNoOrderClick()`，普通面板最终发送 `ReqOrder(3)`；好友房面板有同样的托管早退路径。
- 追踪 `ReqOrder()` 到 `requestOrder.Order` 和 `SendGameSOMsg(6, ...)`，确定在服务方法入口改写即可保留原协议发送流程。
- 识别本地 `ClientTrust=1`，与 `SvrTrust=16`、离线等状态分开；模块只增强本地 ClientTrust。
- 确认四人玩法 `PlayMode 53/105`，底层 `PlayingMethod=7`；恢复的牌型代码包含4张及以上同点炸弹和四王炸规则。
- 新增四人叫地主评分器、V8 runtime 模块58597 `ReqOrder` hook、LSPosed Java 入口、Windows 构建脚本、配置/日志和回滚说明。
- Node 单元测试覆盖弱牌不叫、1/2/3档叫牌、已有叫分、非托管、服务端托管和非四人玩法；Java 入口与生成的 JS 常量通过 stub API 编译。
- 300,000手随机发牌模型用于估算阈值触发频率，结果已写入校准 JSON。

## 当前行为

只在四人玩法、底层 PlayingMethod 7、本地 ClientTrust 状态下，拦截托管原本即将发送的 `ReqOrder(3)`。达到门槛时改为 `4/5/6`，否则仍发送 `3`。手动叫牌、其他玩法和服务端托管均不改变。

本版暂不改写 `CCardTrust.DoTrust()` 的出牌策略，避免在尚未有真机牌局样本时破坏原生队友协作逻辑。

## 校准边界

默认评分门槛18.5、20.8、23.2。在双副牌108张、每普通点数8张、大小王各2张、25张起手牌的随机模型下，触发比例约11.3%、4.1%、1.1%。这些是启发式触发频率，不是胜率。实际房间发牌、叫牌顺序和底牌规则仍需真机验证。

## 尚未完成

1. 在用户 MIUI14 / Android13 / LSPosed 22.1 API102 设备上构建、安装和验证 V8 hook。
2. 收集真实四人模式日志，核对 `hook_installed`、玩法识别、Trust 状态、手牌张数和实际 `Order`。
3. 通过真实对局样本调整评分阈值，避免叫牌过激或过于保守。
4. 下一轮再针对四人模式的 `CCardTrust.DoTrust()` 出牌拆牌、炸弹保留、队友配合和拦截地主进行增强。

## 专项进度估算

**当前专项工程进度：70%。** 这是本次四人托管 AI 增强专项的工作范围加权估算，不代表真机运行成功率、胜率或最终交付完成率。静态分析、v1 叫牌算法和模拟验证已完成；Android 真机验证及出牌策略增强仍未完成。

## 归档方式

本专项新建文件全部保存在 GitHub 分支 `ai-enhance-4p-stage1`；不生成完整源码 ZIP，不上传资料库。完整源码合并包等待用户明确提出时再制作。
'''
(OUT/'AI_Enhance_Progress_Report.md').write_text(report,encoding='utf-8')
print(json.dumps({'indexed_files':len(rows),'calibration':cal_obj['trigger_rates'],'progress':'70%'},ensure_ascii=False,indent=2))
