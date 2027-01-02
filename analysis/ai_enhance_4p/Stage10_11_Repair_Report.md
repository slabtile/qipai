# Stage 10–11：四人规则约束与阵营未知保护修复

日期：2027-01-02  
目标分支：`ai-enhance-4p-stage2`  
样本：`analysis/ai_enhance_4p/device_logs/2027-01-02_stage9_session/`

## 真机日志定位

在上传的 Stage 9 累积出牌记录中，按四人模式 `PlayingMethod=7` 统计到 125 条 `cocos_play` 决策：

- 6 次最终选出的牌型不在四人模式注册范围：5 次 `CardType=7`（三带单/带单连续三张类），1 次 `CardType=25`（双王组合炸弹）。
- 候选预览中还出现 `CardType=13/14`（四张主体带单张/对子），说明仅在最终提交前检查 `sA/Jtc` 仍不足以确保符合当前模式。
- 13 条决策的地主座位未知；其中有 1 条仍由其他座位最少剩余 2 张触发了 `urgent/pressure`。该座位在三人农民一方时可能是队友，不应被当成敌方。

上述统计基于日志累积文件，不将每一条决策视为互不相关的新牌局，也不作为胜率指标。

## Stage 10：严格按 eRule4P 注册表过滤

依据 Stage190/191 已还原的原生算法注册表，`playing_method=7` 的算法 ID 为：

`1;4;6;8;9;10;12;15;21;27;32`

映射后的允许 CardType 白名单：

| CardType | 牌型 |
|---:|---|
| 1 | 单张 |
| 2 | 顺子（至少 5 张） |
| 3 | 对子 |
| 4 | 连对（至少 3 对） |
| 5 | 三张 |
| 6 | 飞机主体（不带牌） |
| 8 | 三带对子 |
| 10 | 飞机带对子 |
| 15 | 四张硬炸弹 |
| 26 | 长炸（至少 5 张同点数） |
| 28 | 四王特殊炸弹 |

特别区分：四人规则允许三带对子和飞机带对子，但不允许三带单张及飞机带单张；双王炸（25）和三王炸（27）未注册。原生注册表单独注册了四王炸（28），本次保留，不把它误删。所有带牌的四张炸弹组合均不在白名单。

实现位置：
- `src/play_evaluator.js`：新增 `isFourPlayerCandidateAllowed`，校验牌型编号、张数及连续/主体结构。
- `src/runtime_hook.js`：候选进入评分前过滤；搜索 catalog 同样过滤；最终写回 output 前再次校验。
- 无合法跟牌时清空非法输出并按过牌处理，避免原生 UI 先播放无效选牌动画、随后再拒绝。
- 新增规则测试，覆盖允许/禁止牌型、双王/三王、炸弹带牌和四王特殊炸弹。

## Stage 11：庄家未知时关闭阵营推断

- 只有 `remainingValid=true` 且 `landlordSeat∈[0,3]` 时才建立 `roleKnown`。
- 未知庄家时 `enemyRemaining=-1`，`urgent=false`、`pressure=false`。
- 未知阵营时不构造对手剩余手牌数组，不运行基于敌方座位的风险采样。
- 继续保留未知庄家时“不保护队友”的既有防护；不会再因其他座位只剩 1–2 张而错误触发炸弹拦截。
- 新增 hook 回归用例：庄家未知且另一座位只剩 1 张，不能触发 urgent/pressure，也不能为了未知对手使用炸弹。

## 自动化验证

GitHub Actions：
- Run #59：Stage 10，成功。
- Run #60：Stage 11，成功。
- 包含 JavaScript 语法检查、叫分/出牌评估、状态守恒、原生候选收集、有限搜索、Cocos hook、500 手牌压力测试、运行时 hook、Java 测试及 Java 编译。

自动化通过只说明模拟与构建测试通过；不等于真实微信运行时已验证。

## 尚待真机验收

下一次在目标 Redmi / 微信 8.0.81 / wxapkg 485 安装新构建后，至少检查：
1. 是否还出现已禁止的 CardType 7、25、27、13、14 被写入选牌缓冲区。
2. 是否出现 `no_legal_4p_response_pass`，并确认只在确无合法跟牌候选时触发。
3. 记录 `ruleRejectedCandidates`、`ruleRejectedTypes`、`catalogRuleRejectedCount`、`originalRuleAllowed`、`selectedRuleAllowed`。
4. 庄家未知时应始终 `landlordRoleKnown=false`、`enemyRemaining=-1`、`urgent=false`、`pressure=false`、`riskSamplingUsed=false`。
5. 检查真实四王炸、三带对子、飞机带对子等允许牌型，防止白名单误杀。

目前没有 Stage 10/11 新版真机日志，因此不宣称动画问题已在手机上最终消除，也不宣称出牌胜率已提升。


## Stage 12/13：首轮响应延迟、状态丢失与地主判定修复（2027-01-02）

### 三局新日志核对结果

- Java 层在 appbrand V8 进程里执行了 prelude_injected；日志有 26 行注入回报（LSPosed 与 Android Log 的镜像重复），但没有任何 [DDZAI][JS] 行。
- 三局的状态/决策 JSON 修改时间仍停留在上一轮 16:25/16:26；本轮没有有效 cocos_play 决策样本，首先需要恢复 Cocos root 发现和状态落盘。
- wxapkg 485 逆向材料确认 Dw/ghd() 是地主字段；kxa/YQh() 仅代表叫分分值，旧 fallback 已移除。

### 实现

- Cocos root 增加 G/global/window/GameGlobal 多根发现；初次探测 50ms，等待游戏对象时 100ms 重试，发现后恢复 500ms。
- wx/FS 不可用时不再约 20 秒后停止；改为低频退避重试。
- 首出复用已过滤候选，不重复运行第二轮 JG.Nuh/MH；避免对 PatternGenerator 所有权副本再次 clone。
- Monte-Carlo 风险采样仅覆盖快速评分 shortlist（默认 16 个候选 × 12 次），其他候选采用廉价风险先验。
- mIc 原型实例匹配容错、native error/no-context/mismatch 诊断以及首轮候选/采样/搜索/Hook 耗时已加入。

### 真机验收待新 APK

本次变更需由本地 Agent 构建并安装后，确认 Status 更新时间、cocos.gFound、playHooked、mIcCtx/mIcNoCtx/mIcMismatch、每局 cocos.playDecisions 和 hookDurationMs。新 APK 三局日志返回前，不宣称真机延迟已彻底消除。
