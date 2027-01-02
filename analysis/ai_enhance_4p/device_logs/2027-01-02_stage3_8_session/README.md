# 真机测试日志 — 2027-01-02 Stage 3–8 诊断轮（session 4，"这一局"）

来源：Redmi 23049RAD8C（Android 13 / API 33），微信 8.0.81 (3240)，LSPosed v2.2.1 (7912)，wxapkg 485，
模块构建 `ai-enhance-4p-stage2` 诊断版（APK sha256 前缀 `639fc8e1`，2027-01-02 13:14:43 安装）。

## 文件

| 文件 | 说明 |
|---|---|
| `DDZ_AI_Enhance_Status.json` | 模块状态文件（本轮最后一次写入，含 `cocos.diag` 计数与环境采样） |
| `DDZ_AI_Enhance_Log.json` | 决策日志（累计滚动，最后 16 条为 `cocos_order`，本轮 13:16 有一条 `score=28.4 → order=4` 的叫分改写） |
| `DDZ_AI_Enhance_Config.json` | 模块配置（原有用户配置，未改动） |
| `ddzai_logcat_excerpt.txt` | 本轮 logcat 中仅含 `DDZAI` 的行（380 行，含 LSPosed 镜像） |

## 关键读数（`cocos.diag`）

```
wCalls: 0          # 托管出牌入口 w_() 一次都没被调用
mIcCalls: 0        # 原版选牌 mIc 一次都没被调用
playDecisions: 0   # v3 出牌策略层零决策
rSaCalls: 38       # rSa(自动出一手) 被调用，但调用栈来自 UI 查询（见下）
brCalls: 0 / hBrCalls: (未调用) / fJCalls / hfJCalls: (未调用)
hkjCalls: (未调用) # 4p 出牌请求发送器 g.S.Fh.HKj 从未被调 —— 客户端没有发出任何出牌请求
env: { dD: 0, ui: 1, wkc: 1, pd: 13, gi: -1, jk: "undef" }   # 结束时采样；wkc=1 全程
```

`rSaStack`（rSa 调用来源）：

```
at g.n3c.wrapped [as rSa]
at g.xL.pO   (https://usr/src/Common/game.js:4777)   # UI onGiveOp 查询
at g.xL.yn   (https://usr/src/Common/game.js:4774)
at g.hna → Object.emit → g.ov.emit → g.ov.MM → g.ov.Xz → m3c.byb
```

## 结论

1. 485 四人斗地主（`pd=13`）中，服务器下发 `a.gS → setEnableClientTrustAI` → `g.S.Gaa.Wkc=1`。
2. `T2c.yn` 本地托管分支：`dD∈{1,9}` 时 100ms 后判断 `Wkc || lG() || v_c()` —— **`Wkc=1` → `q.stop()`（停止倒计时），不调用 `g.S.qa.Ja().w_()`**；
   `lG()` 在四人斗地主为 false（`lG()` 是 pd∈{7,200}，即跑得快等；pd=13/105 才是四人斗地主）。
3. 因此 485 四人斗地主在 `Wkc=1` 下的托管出牌**不走客户端 `w_()`/`mIc()`**；客户端也没有发出 `HKj` 出牌请求（`hkjCalls` 未调用）——**出牌由服务端托管执行**。
4. v3 Stage 3–8 的策略层包在 `w_()`/`mIc()` 上，因此真机上**没有获得任何决策机会**（`playDecisions=0`）。
   用户体感"托管不如原版"实际是在对比**服务端原版托管 AI**，不是 v3 策略的输出。
5. 上一轮"显示托管却不出牌"与本轮 `wCalls=0` 一致：`q.stop()` 停表且 `w_()` 不执行，重开托管重新走 `Ihg(true)→CT(9)→CT(1)` 流程后恢复（原版状态机行为）。
6. 叫分链路正常：本轮 13:16:53 `cocos_order` 记录 `score=28.4, reason=strong_hand, order=4`（炸弹门槛满足，叫 1 分）。
