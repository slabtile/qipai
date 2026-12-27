# Stage194：牌型候选生成、类型族谓词与排序策略还原

## 基线
继续基于 Stage123 完整工程、Stage186 的2,254个Webpack函数恢复结果、Stage190正式算法注册表及Stage191–193的牌型规则分析。本阶段解析两个原始bundle函数：ModuleCardAlgorithm module39650、ModuleCardAlgorithmBase module87074。AST共提取10个关键方法和5个类型谓词，0个解析错误；不执行微信运行时，也不把静态结论描述为实战验证。

## 1. 两个对外类型谓词与三个内部分类函数

### XB（公开导出别名）
该函数的两个参数为CardType和PlayingMethod；第二参数省略时默认使用eRuleClassic。
- PlayingMethod为21（BigTwo）时，任何CardType均不被该谓词判为此类。
- 其他模式下它识别：四炸、软炸、变炸、纯癞子炸、长软炸、长变炸、长炸、BombCard0–8、三炸/三软炸/三变炸/三纯癞子炸、连炸、掼蛋同花顺、真假510K、五炸模式四炸。
- PlayingMethod为22（eRuleDespair_NoSoftBoom）时，CardType36（3-Soft-Bomb）被排除；其他列出的类型仍按分支判断。

因此，虽然模块对外导出的键名是 `XB`，其调用处也会将它用于bomb/overpower family判断，但它并非只代表“传统四张炸弹”：还包含BombCard族、特殊三炸、连炸、掼蛋同花顺和真假510K等类型。

### sJ（公开导出别名）
识别CardType 25、27、28、50、51，即两王、三王、四王、五王、六王组合类型。

### 私有谓词
- `K(type)`：只识别BombCard1–8（31–34、40–43），不包含BombCard0（30）。`CNewCardSet.SortByCardType`用它决定是否调用`SortByBombCard`。
- `Rt(type)`：只识别两王类型CardType25。
- `Et(type)`：连续三张主体及其附带组合类型，CardType为6、9、10、11和-2。

这几个函数语义相近但范围不同，不能将K与XB合并为一个通用炸弹分类器。

## 2. FindCardTypesPossible：候选牌型生成主流程

函数位于`CPlayMethodRule.FindCardTypesPossible(e,t,c,n,i)`：
1. 对非空输入牌组建立临时副本，并记录输入牌组与参考牌组是否同样张数。
2. 按PlayingMethod预处理：模式1/2/6/8/10/13/17/18/22重置癞子变牌；模式9/12重置BombCard等级；模式21执行`UpdateLevel(false)`。
3. 对输入副本执行`SortByLevel()`。
4. 按`m_vecAlgoritymName`的既有顺序逐项调用`ExecuteCardTypeCheck`。Stage190已确认该向量来自玩法注册表，按算法枚举数字ID排序。
5. RunFast（模式4）且bypass为false时，普通三张及三带单张算法要求候选与参考牌组等张数；ContinueTriplePlusMulti还要求第五参数为true。否则跳过该算法。
6. 每次算法检查成功后，把当前候选副本的CardType与MaxLevel写回输入CardSet；因此在非BigTwo模式下，最终CardType/MaxLevel通常体现注册顺序中最后一个成功算法。
7. BigTwo（模式21）在每次算法后重置/排序临时牌组；全部完成后，对候选向量按BigTwo类别等级、MaxLevel、最大等级处Shape排序，若多于一个候选，只保留第一个，并将该候选的CardType/MaxLevel写回输入牌组。

该方法没有通用候选去重步骤；BigTwo的“排序后只保留最佳一个”是特定模式的专门收敛行为，不应推广到其他玩法。

## 3. GetCardAllType：候选过滤与回退

`CCardHelp.GetCardAllType(e,t,c,n,i)`将候选生成封装成多处UI/出牌逻辑共用的入口：
- 第三个参数为true时，强制选择PlayingMethod 24（eRule5P）的规则对象，同时也作为FindCardTypesPossible的bypass参数；false时使用当前玩法规则。
- 第四参数传给FindCardTypesPossible第五参数，即RunFast模式中ContinueTriplePlusMulti是否允许参与的标志。
- 第五参数是用于比较张数的参考手牌。
- 输入CardSet的CardType或MaxLevel任一个为0时，允许所有算法候选进入输出；否则必须CardType和MaxLevel同时精确匹配。
- 每个保留候选会调用其自身的`SortByCardType`，这是候选内部的手牌整理，不是对外层候选向量排序。
- 模式11遇到CardType39（连炸），或模式20遇到CardType35（三炸），会清空输出并只保留当前第一个命中的特殊候选。
- 若过滤后输出为空但算法生成向量不空，则取生成向量最后一项，调用`SortByTuple`后加入输出。
- 返回值来自FindCardTypesPossible的成功结果；发生上述回退时也强制返回true；不能把这个布尔值简单理解成“输出Vector一定非空”的独立测试。

## 4. 候选内部整理 vs 候选集合排序

这是源码中两个不同层次：

### SortByCardType：整理单个CardSet里的牌
- 连续三张及其带牌类型（-2、6、9、10、11）→ SortByContinue3。
- 四带两对（CardType14）→ SortByTuple4。
- 三带单、三带对子、三带两单、四带两单、四带三单等 → SortByTuple。
- 两王/三王 → SortByJoker。
- 私有谓词K命中的BombCard1–8 → SortByBombCard。
- 其余 → SortByLevel。
注意：K不含BombCard0，因此CardType30在这里走默认SortByLevel路径。

### SortByTuple：先整理主体再整理带牌
先按等级排序；随后按“每个等级桶中牌的数量”从12向1遍历，再按等级从高向低添加。即四张组、三张组、对子、单张等按数量降序聚拢，组内保留高等级优先。这是每手牌内部顺序，不会改变CardType/MaxLevel。

### SortByBigTwoTypeLevel：BigTwo候选之间排序
排序键依次是：
1. GetBigTwoTypeLevel：CardType 2→101、47→102、8→103、48→104、44→105；其他类型保持原值。
2. MaxLevel由高到低。
3. 最大等级处Shape比较；CompareShapeByMaxLevel在该等级取最小Shape，较小者优先。
FindCardTypesPossible在候选多于一个时只保留排序首位。

### SortByChangeCount：掼蛋同花顺候选排序
`FindAllFlushGDByShape`生成CardType44候选后调用此函数。函数在后项癞子数少于前项时交换，因此最终按GetWildCardCount从少到多排序，优先不需要或较少需要变更癞子的同花顺组合。

## 5. 真实调用方的候选选择差异

| 调用位置 | 生成候选后的选择方式 |
|---|---|
| ModuleInGameBase 63654 / GetGiveCardSetHint | 上手牌CardType为0时重算其牌型，随后按对应模式走提示器，并执行HandleBottomCardFirst。 |
| ModuleInGameBase 88126 / 新托管路径 | 托管输出CardType为0时重新枚举，取候选向量第0项修复。 |
| ModuleInGameBase 88126 / 首出回退 | 当没有有效上手牌时，对整手牌枚举并取第0项。 |
| ModuleInGameBase 88126 / 旧托管路径 | 首出且手牌不超过10张时枚举，取最后一项；还会受LastHandCardSplitKingBoom约束。 |
| ModuleInGameBase 88126 / GetHintGive | 首出时取最后一项；无候选时调用ClientFirstHint。 |
| ModuleInGameBase 46781 / CheckGiveCard | 用GetCardAllType收集合法类型，再结合MustGive、上手牌比较、策略过滤和用户待选结果处理。 |
| ModuleInGameBase 25384 / OnSelfSelectedTypedCards | 对用户已选牌枚举类型；一个候选直接赋型，多个候选根据CardType排序/优先级更新UI状态。 |
| ModuleInGameBase 70327 / HasSameFollowCardTypeAsLast | 用XB与sJ将炸弹/特殊压制族和王牌族归并为同一跟牌大类；其他牌型必须精确同类型。 |

因此，不同业务入口对同一候选向量可能分别取第0项、最后一项、最优BigTwo项或让用户继续选择；不能制作一个全局“默认第一候选”替代所有调用路径。

## 6. 新增产物
- `tools/wxapkg/extract_rule_candidate_flow_stage194.js`：可复现10个关键方法与5个谓词抽取；修正了此前方法清单的method列空值问题，并覆盖私有谓词K/Rt/Et。
- `analysis/stage194/DDZ_Stage194_Candidate_Method_Manifest.csv`：10个方法索引。
- `analysis/stage194/DDZ_Stage194_Card_Type_Predicates.csv`：XB/sJ/K/Rt/Et精确类型范围。
- `analysis/stage194/DDZ_Stage194_Candidate_Flow_Pipeline.csv`：候选生成与过滤9步流程。
- `analysis/stage194/DDZ_Stage194_Candidate_Sort_Policies.csv`：候选内部整理与候选集合排序策略。
- `analysis/stage194/DDZ_Stage194_Caller_Crosswalk.csv`：8个业务调用点的候选选择路径。
- `analysis/stage194/DDZ_Stage194_Machine_Summary.json`：机器指标与限制。
- `analysis/stage194/Stage194_阶段报告.md`：本报告。

完整10个函数体及5个谓词体可由解析器重新生成，不替代Stage123中的原始wxapkg构建文件。

## 7. 进度
| 子任务 | 完成度 |
|---|---:|
| 10个候选/排序方法提取 | 100% |
| 5个CardType谓词范围 | 100% |
| FindCardTypesPossible候选生成逻辑 | 100%（静态代码） |
| GetCardAllType过滤与回退逻辑 | 100%（静态代码） |
| 候选内部排序与BigTwo候选优先级 | 100%（静态代码） |
| 8个业务调用点交叉映射 | 100% |
| 托管/提示候选选择的运行时实测 | 0% |

**总体进度维持96%**（工程范围加权估算，不是运行时等价率、原始源码保真率或最终交付完成率）。

## 8. 未完成事项
1. 进一步还原CPlayMethodRule中所有算法输出向量的去重/冲突行为；当前确认FindCardTypesPossible自身没有通用去重。
2. 还原FindCardTypesPossible对输入CardSet元数据最后写入策略在多算法命中时的准确调用覆盖。
3. 深入GetCardAllType的各个调用者，核对用户手牌多牌型时的UI候选优先规则。
4. 将58种算法的规则输入输出与候选排序连起来，生成跨模式测试向量；需要合成卡对象字段与C++ wrapper生命周期。
5. 消歧Stage186的40条重复Webpack模块ID依赖。
6. 补齐尚未取得的微信AppBrand/分包缓存并完成运行时验收。

## 9. 下一阶段
Stage195：深入GetCardAllType调用者的选择策略（出牌按钮校验、选中手牌类型展示、提示器与托管首出），并追踪CardSet对象池的GetCardSet/ReturnCardSet生命周期，避免静态候选流程中漏掉对象复制、清理和回收语义。
