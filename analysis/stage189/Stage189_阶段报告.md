# Stage189：牌型策略、托管出牌与客户端出牌校验流程

## 基线与方法
- 基于 Stage186 的2,254个 Webpack函数、Stage187 的导出接口索引、Stage188 的算法类/调用方交叉映射。
- 对 ModuleInGameBase 6个关键模块、ModuleCardAlgorithm 2个模块、ModuleCardAlgorithmBase 2个模块进行 AST 级结构分析。
- 本阶段扫描12个目标模块，识别165个类方法、1,209个函数调用表达式；不做游戏运行时执行。

## 一、玩法模式配置

ModuleInGameBase module31526 的 OnEventNotifyRoomBaseInfoSetted 根据房间和场景设置 CCardTypeFactory.SetPlayingMethod。普通模式按 BasePlayMode/Scene 分支，wild room 则先按 IsFightMode 和 RoomType 分支。映射值为原始数字，含义未经独立证明时不翻译成玩法名称。

| Scene/BasePlayMode | PlayingMethod |
|---|---:|
| 44、2044 | 4 |
| 48、49 | 5 |
| 50、51 | 6 |
| 54–58 | 8 |
| 62 | 11 |
| 63 | 12 |
| 64、79、201、69 | 13 |
| 30 | 10 |
| 67 | 14 |
| 78 | 15 |
| 4、27、114、89 | 16 |
| default | 0 |

WildRoom分支：
- FightMode且RoomType=3 → 18。
- FightMode且RoomType为2或26 → 17。
- 其他RoomType：2→1，3→2，26→8，22→6；未命中分支进入 assert。
- 完成设置后调用 getPlayingRule() 初始化/取得当前规则对象。

## 二、规则对象如何枚举牌型

ModuleCardAlgorithm 内部的 CPlayMethodRule.FindCardTypesPossible 接受待识别牌组、候选向量、参考手牌以及两个布尔参数。静态逻辑为：
1. 对输入牌组建立临时副本，并比较参考手牌与输入牌组的大小。
2. PlayingMethod 属于1、2、8、6、10、22、13、17、18时执行 ResetWildChange。
3. PlayingMethod 属于9或12时执行 ResetBombCardLevel；PlayingMethod=21时执行 UpdateLevel(false)。
4. 按当前牌点排序，再遍历 m_vecAlgoritymName 中注册的算法项，调用 CCardTypeFactory.ExecuteCardTypeCheck。
5. 对 method=4施加特殊限制：部分三带、多连牌算法只在手牌与输入牌组大小满足要求时参与。
6. 检测成功时将 CardType / MaxLevel 写回输入牌组；method=21还会按 Big Two 的类型/等级排序候选并只保留优先项。

这证明牌型识别不是单一硬编码 switch，而是由 PlayingMethod 对应的算法注册表和多个 ExecuteCardTypeCheck 入口协同完成。

## 三、提示器分派

ModuleInGameBase module63654 的 GetGiveCardSetHint 按当前 PlayingMethod 选择策略：
- 13：CCardHinter.SelectHint；
- 10或22：CCardHinterDespair.SelectHint；
- 21：CCardHinterBigTwo.SelectHint；
- 其他玩法但手牌存在癞子：CCardHinter.SelectHint；
- 23：实例化 D.rL 并调用 SelectHint；
- 其余：CCardHinterWrapper.SelectHint。

方法内部还会在必要时用当前规则重建无 CardType 的上手牌型，捕获并记录提示器异常，并在结束前调用 CCardHelp.HandleBottomCardFirst。对手牌为空或上手牌组 CardType 无效的情况有早期处理。

CCardHinter.SelectHint 根据待跟牌的 CardType 进入不同分支，覆盖单张、连单、对子、连对、三张、飞机及带翅膀组合等牌型，再统一加入炸弹候选。存在癞子时按 ChangeCount 调整候选顺序；当候选中出现与待跟牌张数相同的组合时，会将该候选提前。

## 四、托管出牌

ModuleInGameBase module88126 的 GetTrustGiveCardSet 先判断当前玩法/房间：
- WildRoom 且当前手牌有癞子、510K模式或比赛玩法 → GetTrustGiveCardsOld。
- 其他模式 → GetTrustGiveCardsNew；若结果 CardType 仍为0，则通过 CCardTypeFactory 当前规则重新枚举牌型；如果是首出牌并仍无结果，则再用整手牌做一次 fallback。

新路径 GetTrustGiveCardsNew：
- 读取上家座位和上家有效出牌；
- 若没有上家有效牌，要求当前提示向量为空，然后进入 GetTrustGiveCards；
- 若存在上家有效牌，仅当提示向量有候选时继续调用 GetTrustGiveCards。

GetTrustGiveCards 把当前手牌、上家有效出牌、上家视角座位、地主视角座位、各座位剩余手牌数映射以及输出牌组传入 CCardTrust.DoTrust。

CCardTrust.DoTrust 的关键分支：
- 若当前座位是地主视角0：有上手牌则走 giveCardAsPossible；首出时走 giveCardFirstAsMiniHandCountIncludeMinlevel。
- 农民路径使用上家位置和其他座位手牌计数，可能选择压队友上手、优先保留最小手数的单/对子组合，或走常规首出策略。
- 执行前先清空输出，并调用 finalOneHandOrTwoHandIncludeBoom 处理最后一手/两手且带炸弹的特殊情况。
- 另有 DoTrustRunFast 与 DoOldTrustLogic 等专门路径。

## 五、客户端出牌校验与发送

ModuleInGameBase module46781 是给牌/出牌服务层。其 UIGiveCard 先取得当前选择牌组，再调用 CheckGiveCard 校验：
- CheckGiveCardMustGive 提供是否必须出牌及上一手牌信息；
- 如果没有启用牌型校验，直接返回成功码；
- 调用 CCardHelp.GetCardAllType 枚举候选牌型；
- 必须出牌时会过滤候选并调用特殊处理（连续三张、四带二等），可能直接选择优先候选；
- 非必须出牌时会将候选过滤为能大过上一手的牌，再执行 FilterCardType；
- 对唯一候选直接选中；多个候选可能保留为“待选”，某些普通玩法允许自动选择炸弹。

代码中的结果码：
- 0：候选可接受/继续发送；
- -1：未选择牌但当前必须出牌；
- -2：空牌/牌型不可识别或首出不合法；
- -3：没有能够压过上一手的候选；
- -4：多个有效牌型候选尚待策略或用户选择；
- -6：RequestGiveCard 发送失败。

UIGiveCard 的两个发送路径：
- 比赛场景执行 executePreGivePipeline；
- 非比赛路径通过 GiveStrategy.RequestGiveCard 发送，timeout=5000ms，成功后设置本地出牌标记、更新剩余手牌数、从本地手牌移除已出牌，并触发出牌展示。
- PlayingMethod=4有一个特例：当牌型检查结果为-4，若候选中存在 CardType=-1，则把它修正为连续三张带两张单牌的类型。
- 若返回-2或-3，则通过 GiveCardTipsStrategy.HandleGiveFail 生成失败提示并清理已选牌状态。

## 六、癞子事件

ModuleInGameBase module61339 绑定事件29。收到通知后：
1. 读取 notifyWildcard.WildType 和当前 PlayMode；
2. WildType=1，或欢乐癞子模式且 WildType=0 时，重置牌模型；
3. 更新房间WildCard状态，取得 WildNumber / ExWildNumber；
4. 调用 CCardType.SetWildNum；
5. 调用 UpdateCardAfterWildCard 并发出本地事件109254。

## 产物与验证
- tools/wxapkg/trace_card_flow.js：可复现的 AST 方法/调用点提取器。
- analysis/stage189/DDZ_Stage189_PlayMethod_Scene_Map.csv：18条模式映射。
- analysis/stage189/DDZ_Stage189_Machine_Summary.json：本阶段机器可读结果。
- 本轮解析共165个方法、1,209个调用表达式；完整方法/调用证据CSV和方法体JSON由脚本重建，保留在本地分析工作区，不作为仓库中唯一来源。
- 所有结论均来自封包JS静态源码；没有做在线房间或微信客户端运行时验证。

## 进度
| 子任务 | 进度 |
|---|---:|
| 12个关键模块方法结构提取 | 100% |
| 玩法模式到PlayingMethod数值映射 | 100%（18个条件分支） |
| 牌型规则注册/枚举逻辑追踪 | 85% |
| 提示器分派和牌型覆盖 | 90% |
| 托管出牌路由与地主/农民分支 | 80% |
| 客户端校验/发送流程 | 90% |
| 40条重复模块ID运行时消歧 | 0% |
| 微信运行时验证 | 0% |

**总体进度维持96%**（工程范围加权估算，不是运行时等价率、原始源码还原率或最终交付完成率）。

## 未完成事项
1. 还原 m_vecAlgoritymName 的注册来源及每种 PlayingMethod 实际启用的算法名称。
2. 继续深入 CCardTrust 的各个农民分支与牌型选择优先级，提取可独立验证的规则表。
3. 追踪 46781 的 GiveStrategy 实际实例来源，建立策略类与玩法模式/房间模式映射。
4. 消歧 Framework、GVoiceSDKWX、Bootstrap中重复的三个数字模块ID。
5. 补齐当前缓存包以外的分包和 MiniGameChat provider。
6. 最终把函数级恢复结构整合回 Stage123完整工程基线，完成测试后再统一生成最终源码ZIP。

## 下一阶段
Stage190：追踪 CCardTypeFactory 的 m_PlayMethodRuleMap / m_CardAlgorithmMap 初始化与 RegCardAlgorithm 调用点，建立 PlayingMethod → Rule对象 → Algorithm名单映射；同时对照 GiveStrategy 实例化逻辑，继续补全斗地主、癞子、比赛场和跑得快等模式的实际算法分派。
