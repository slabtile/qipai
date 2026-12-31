# 原生斗地主托管 AI 与四人叫地主流程分析

## 1. 关键结论：托管不叫地主，是叫地主 UI 层直接选择了“不叫”

本次对照的是 Stage123_snapshot 中恢复的原始 `Unity/ModuleInGameBase/game.js` 模块。

- `module_21920` 中的普通 `ViewCtrlOrderScore.Show()` 检查本地玩家的 `Trust`。只要 `Trust != Normal`，就直接调用 `OnNoOrderClick()` 并返回，不会显示叫地主分数按钮。
- 同一个类的 `OnNoOrderClick()` 直接调用 `ReqOrder(3)`；`OnOrderClick(pe)` 则把按钮索引转换成 `pe = F + 4` 后调用 `ReqOrder(pe)`。
- 好友房 `ViewCtrlFriendOrderScore` 也有相同的托管早退分支；其“不叫”路径通常是 `ReqOrder(3)`，仅在房间规则要求必须叫时走 `ReqOrder(6)`。
- `module_58597` 的 `ReqOrder(d)` 将 `d` 写入 `requestOrder.Order`，随后通过 `SendGameSOMsg(6, request)` 发给服务端。

因此，原生托管“不叫地主”并不是 `CCardTrust.DoTrust()` 算出来的结果，而是叫地主面板在托管状态下直接选了 `Order=3`。本模块应拦截这一处统一的 `ReqOrder(3)` 决策入口，而不是重写整套叫牌 UI。

## 2. 原生托管出牌链

- `ModuleInGameBase` 的 `GetTrustGiveCardSet` 根据玩法/房间选择新旧托管路径。
- 新路径把本地手牌、最近有效出牌、上家 viewChair、地主 viewChair、各座位剩余手牌数映射传入 `CCardTrust.DoTrust()`。
- `CCardTrust.DoTrust(e,t,c,n,i,a)` 的第1个参数是当前手牌，第2个参数是最近有效出牌，第3个参数是出牌者 viewChair，第4个参数是地主 viewChair，第5个参数是各 viewChair 的剩余牌数 map，第6个参数是输出 CardSet。
- 地主视角 `n===0` 时，跟牌调用 `giveCardAsPossible`，首出调用 `giveCardFirstAsMiniHandCountIncludeMinlevel`。
- 农民分支会结合上家位置、队友/对手剩余牌数、是否需要压队友等条件选择出牌。

本次 v1 不替换这套已经恢复的出牌算法；只增强叫地主阶段。后续可以在相同模块中继续研究 `DoTrust` 的四人策略，不应在没有对照测试前覆盖原有队友协作逻辑。

## 3. 四人斗地主的玩法识别与特殊牌型

- `ServiceUtils.Is4PMode(playMode)` 的原始判断为 `playMode == 53 || playMode == 105`。
- `CCardHelp.FindBooms()` 按 `CCardTypeFactory.GetPlayingMethod()` 分派；`PlayingMethod === 7` 会进入 `FindBooms4P()`。
- `FindBooms4P()` 对任意牌点桶枚举4张及以上的同点牌：恰好4张标为 CardType 15，5张及以上标为 CardType 26。
- `FindBooms4P()` 还会收集大小王；两张小王加两张大王组成4张时，标为 CardType 28。
- `HaveKingBoom()` 对 `PlayingMethod === 7` 要求4张王才认定为王炸；普通模式的双王条件不能直接套用到四人模式。
- `Find_TUPLES()` 在 `PlayingMethod === 7` 时把对子枚举上限扩展到大王等级。

所以 v1 必须同时满足 `Is4PMode(playMode)` 和 `GetPlayingMethod() === 7` 才运行，不能只根据房间 UI 文案判断玩法。

## 4. 托管状态边界

原生 Trust 枚举：

| 状态 | 数值 | 本模块处理 |
|---|---:|---|
| Normal | 0 | 不处理 |
| ClientTrust | 1 | <strong>允许增强本地托管叫牌</strong> |
| Offline | 2 | 不处理 |
| SOAutoTrust | 4 | 不处理 |
| UserExited | 8 | 不处理 |
| SvrTrust | 16 | 不处理，服务端托管不由本地模块控制 |

拦截条件是 `ReqOrder(3)` 且本地玩家 Trust 包含 `ClientTrust`。这样手动操作、断线状态、服务端托管和其他玩法都不会被改写。

## 5. 叫牌值与分数门槛

原生代码中 `3` 是不叫；叫牌按钮生成 `4、5、6` 三种 `Order` 值，且按钮只允许高于当前 `GetPlayerMaxOrderScore()` 的值。模块不构造新网络协议，只把原本托管即将发送的 `3` 改成一个合法的 `4/5/6`，再调用原始 `ReqOrder`。

v1 评分使用游戏自己的 `CNewCardSet.GetLevelTuple()` 和 `CARD_LEVEL_*` 常量，避免把牌字符重新解码成另一套等级。评分考虑：

- 四人双副牌下的4张及以上同点炸弹、长炸；
- 两小王+两大王的四王炸；
- 2、A、K、Q 和大小王的控制力；
- 对子、三张结构；
- 单张碎牌惩罚和短顺子结构奖励；
- 当前最高叫分，不能低于已有叫分。

默认阈值是启发式初始值，不是胜率：

| 评分 | 目标 Order | 含义 |
|---:|---:|---|
| 低于 18.5 | 3 | 不叫 |
| 18.5–20.79 | 4 | 低档叫牌 |
| 20.8–23.19 | 5 | 中档叫牌 |
| 23.2及以上 | 6 | 高档叫牌 |

初始离线校准模型按双副牌108张、每种普通点数8张、大小王各2张、随机抽取25张手牌进行；300,000次随机样本中，跨过三个门槛的样本比例约为11.2%、4.1%、1.1%。这些比例仅代表该启发式分数在随机手牌中的触发频率，**不是赢牌概率，也不是实战收益率**。真机实战后还需要按实际发牌数量、房间规则和叫牌顺序校准。

## 6. LSPosed 模块工作方式

1. 只在微信 `com.tencent.mm` 进程中加载。
2. 观察 V8 脚本批次，定位原始 `ModuleInGameBase` bundle。
3. 在该 bundle 的 Webpack runtime 中包装模块 `58597` 的工厂，取得原始订单服务类 `w`。
4. 只包装该类的 `ReqOrder()` 方法。
5. 收到 `ReqOrder(3)` 时，读取当前场景玩法、PlayingMethod、本地 ClientTrust 状态、自己的手牌等级桶和当前最高叫分。
6. 只有四人模式且手牌达到门槛时，才把 `3` 改为 `4/5/6`；其余情况原样调用原方法。
7. 所有出牌、跟牌、队友协作、服务端判定和协议编码仍走游戏原代码。

模块不会尝试修改 `SvrTrust`，也不会绕过服务端叫牌规则。

原始文件路径、行号和 SHA-256 已整理在 `analysis/ai_enhance_4p/AI_Original_Source_Evidence.csv`，便于回到 Stage123_snapshot 对照。

## 7. 目前边界

- 已完成静态源码链路分析、评分器、V8/LSPosed 注入入口、模拟运行测试和 APK 构建脚本。
- 尚未在用户手机上安装或进行真实牌局测试。
- 尚未更改 `CCardTrust.DoTrust()` 的出牌选择；v1 只增强四人模式叫地主。
- 模块日志只记录玩法、Trust 数值、手牌张数、分数、炸弹数量和最终 Order，不记录完整手牌内容。
