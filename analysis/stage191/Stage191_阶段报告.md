# Stage191：58种牌型算法判定实现还原

## 基线与分析范围
继续使用第123阶段完整工程、Stage186函数级WebPack恢复代码和Stage190正式算法注册表。解析器读取实际构建JS中的58个算法类，解析自身方法、继承链、CardCountValidy、CheckCardType、构造参数和CardType枚举。没有重新下载或扫描微信缓存。

## 1. 全部58个算法均找到有效判定路径
- 58/58均解析到有效CheckCardType实现。
- 53个类自身实现CheckCardType；5个类从共同基类继承。
- 53个类自身实现CardCountValidy；同样有5个继承。
- 58个算法的判定方法共发现261个if条件和2,160个调用表达式。
- 与Stage190正式注册表按算法ID核对后，得到368条“玩法模式→算法”交叉记录；25种模式至少启用一个算法，模式19(eRuleBiPai)因配置分支clear()而为空。

### 5个继承算法的完整参数
| 算法 | CheckCardType/CardCountValidy基类 | 子类构造时传入的最小张数 |
|---|---|---:|
| eAlgorithmContinueSingle3 | de | 3 |
| eAlgorithmContinueSingle4 | de | 4 |
| eAlgorithmContinueSingle5 | de | 5 |
| eAlgorithmContinueTuple2 | Ce | 4 |
| eAlgorithmContinueTuple3 | Ce | 6 |

连续单牌基类会统计癞子、排序牌点、判断相邻点数间隔，并在可补足时生成连续单牌候选。PlayingMethod=13或21时，只接受5张输入进入特殊逻辑；若结果牌组为同花，则输出CARD_TYPE_GD_STRAIGHT_FLUSH(44)，否则仍输出CARD_TYPE_CONTINUE_SINGLE(2)。连续对子基类以牌点计数及癞子数补足连续对子，张数必须不少于最小值且为偶数。

## 2. 算法家族与张数约束
算法表中的CardCountValidy是真实封包函数表达式，不是按游戏常识推断的规则：
- 单张、对子、三张及三带类按固定张数检查。
- 连单/连对/连三类通过最小张数及3/2等倍数约束；连续单牌3/4/5与连续对子2/3由继承基类参数化。
- 四带三、四带二单张、四带两对子分别固定7、6、8张。
- 普通四炸与软炸、变炸、纯癞子炸弹有各自的点数/癞子结构检查。
- 连炸要求至少8张且张数为4的倍数，并逐级检查连续的四张炸弹段。
- 510K算法只接受3张，并检查5、10、K三个牌点；三张花色全同输出TRUE_FIVE_TEN_K，否则输出FAKE_FIVE_TEN_K。
- BaoHuang至少1张，根据大小王、等级牌及有效牌数分支决定是否成立。
- 炸弹牌Bombcard_Bomb1至Bomb8各自允许的张数不同，判定再转交共享函数。

完整58行规则摘要位于 `DDZ_Stage191_Algorithm_Rule_Overview.csv`；每个算法方法调用数、if数、CardType输出以及继承参数都保留。

## 3. Bombcard共享逻辑
Bombcard_Bomb1–Bomb8的CheckCardType均只有3个调用表达式，并统一转给 `CheckCardsBombCardPossible(e,t,c)`，其中c对应炸弹序号1–8。共享函数：
1. 清空临时牌组并读取当前PlayingMethod。
2. 对炸弹牌数量、总张数都符合特定分支时，复制牌组，按NumberToLevel计算最大点数，并通过 `GetAllBombCardType()[c]` 设置动态CardType。
3. PlayingMethod=9和12具有额外的尺寸/炸弹数量联合限制；模式12还会检查HaveKingBoom的王炸分支。
4. 对其余候选，非BombCard必须全部同点数；符合4张普通牌条件时，按 `GetAllBombCardType()[Size-4]` 设置牌型和最大点数。

因此Bombcard_Bomb1–8的具体CardType不能简单写成固定常量，必须保留其对运行时炸弹牌型表的动态引用。

## 4. CardType枚举补全
从ModuleCardAlgorithmBase的真实枚举恢复52个枚举值，包括：
- 普通牌型：单张、连续单张、对子、连续对子、三张、飞机及三带。
- 炸弹：硬炸、软炸、变炸、纯癞子炸、长炸、王炸、连炸及Bombcard系列。
- 特殊玩法：GuanDan同花顺44、真假510K 45/46、同花47、四带单48、宝皇49、五/六王50/51。
- -1、-2分别是动态三连牌带两单、特殊连续三张类型；0是INVALID，52是MAX哨兵。

## 5. 产物及验证
新增GitHub文件：
- `tools/wxapkg/extract_algorithm_checks_stage191.js`：可复现解析器，读取Stage190已提交的正式模式算法CSV；生成完整58算法索引、继承参数、368条玩法交叉表、52个CardType枚举及全部方法体JSON。
- `analysis/stage191/DDZ_Stage191_Compact_Algorithm_Checks.json`：含58算法规则、模式算法ID清单、继承参数和CardType枚举的精简机器索引。
- `analysis/stage191/DDZ_Stage191_Algorithm_Rule_Overview.csv`：58行规则摘要。
- `analysis/stage191/DDZ_Stage191_CardType_Enum.csv`：52个CardType枚举。
- `analysis/stage191/DDZ_Stage191_Machine_Summary.json`：机器QA结果。
- `analysis/stage191/Stage191_阶段报告.md`：本报告。

完整逐方法体文件约412KB，由解析器生成于工作区，可按需重新生成；本阶段GitHub主索引不依赖它作为唯一来源。

## 6. 进度
| 子任务 | 完成度 |
|---|---:|
| 58个算法有效CheckCardType解析 | 100% |
| 继承链和5个最小张数参数 | 100% |
| 58个CardCountValidy约束 | 100% |
| 52个CardType枚举 | 100% |
| 368条模式—算法关系 | 100% |
| Bombcard共享函数解释 | 100%（静态逻辑） |
| 牌型算法运行时样例测试 | 0% |
| C++/Emscripten原始作者源码恢复 | 未完成 |

**总体进度维持96%**（工程范围加权估算，不是运行时等价率、原始源码保真率或最终交付完成率）。

## 7. 未完成事项
1. 对58种算法建立输入牌组与输出CardType/MaxLevel的自动化样例，特别检查癞子、王、复制牌和同花条件。
2. 继续还原算法内部依赖的公共辅助函数：牌点计数、癞子分配、王炸可能性、连续炸弹检查、牌组排序。
3. 追踪CPlayMethodRule如何调用每个算法并比较MaxLevel、CardType，确认优先级和候选去重策略。
4. 继续还原Emscripten导出接口与C++对象生命周期；当前只恢复了JS绑定层及构建产物函数。
5. 消歧Framework/GVoiceSDKWX/Bootstrap中三个重复Webpack模块ID的40条引用。
6. 补齐仍未取得的分包和AppBrand资源，完成微信运行时验收。

## 8. 下一阶段
Stage192：恢复牌型算法共享底层辅助函数（GetLevelTuple、CheckCardsJokerPossible、CheckContinueBomb、牌组比较与CardType/MaxLevel写入），并建立58个算法的边界条件/测试向量；优先覆盖癞子补位、连续牌、Bombcard、510K和宝皇。
