# Stage192：牌型算法共享辅助函数与数据层还原

## 基线与范围
继续基于Stage186恢复的普通Unity Webpack函数、Stage191的58种算法判定实现和第123阶段完整源码包。分析对象为：
- `ModuleCardAlgorithm` webpack module 39650；
- `ModuleCardAlgorithmBase` webpack module 87074。

使用TypeScript AST抽取类/原型方法、参数、函数体和调用表达式，并将Stage191的58个CheckCardType函数与共享辅助函数名做静态交叉索引。没有执行真实微信牌局，也没有重新采集设备缓存。

## 1. 辅助函数目录
两个模块合计提取57个目标方法：ModuleCardAlgorithm 26个，ModuleCardAlgorithmBase 31个。重要方法如下。

### 牌点计数与癞子/王判断
- `CNewCardSet.GetLevelTuple4CSharp(counts)`：先清空所有牌点桶；每张牌若`IsWildChanged()`则按`LevelChanged()`计数，否则按`Level()`计数。
- `CNewCardSet.GetLevelTuple(counts)`：调用上面的计数方法，统计非空牌点桶数量作为`nNumCount`；`nNumCountWithoutChange`初始相同，如果特殊桶`S`非空再减1。这里计的是有牌的不同等级数，不是手牌张数。
- `CCardType.CheckCardsJokerPossible(counts)`：只要两个王牌等级桶（源码别名`r.L$`或`r.SP`）任一大于0，就返回true；当前9个算法直接使用了它。
- `CCardType.GetCardsMaxNumberCount(counts)`：返回计数数组中最大的桶值。
- `CCardType.GetANumberWithoutChangeCard(exclude1,exclude2=0)`：在1到普通点数上限之间，寻找不等于两个排除值、当前癞子和副癞子编号的点数；没有找到时回退1。
- `CNewCardSet.GetWildCardCount()`和`GetBombCardCount()`分别遍历当前牌组，统计`IsWild()`与`IsBombCard()`为真的牌数。

### 连续牌判定
`CheckContinue3Tuple(counts,maxLevel,needRun,wildCount,startRef,wildRemainRef)`：
1. 从候选最高点往下检查连续点数桶。
2. 每一级的原始牌数加可用癞子必须不少于3。
3. 桶内超过3张的部分更新额外数量引用；少于3张时消耗癞子补足，若癞子余额变负则失败。
4. 找到`needRun`个连续三级桶后，将剩余癞子数量写回引用并成功。

`CheckContinueBomb(counts,maxLevel,needRun,unused,startRef,endRef)`：从给定最高等级向下扫描，要求每一个连续桶的计数恰好为4；找到`needRun`个连续四张桶就返回成功，否则失败。方法将两个引用值清零，但当前实现没有在成功路径写入新的起止等级。

### CardType与比较字段
`CNewCardSet.SetCardTypeAndMaxLevel(type,maxLevel=0,maxPoint=0)`直接写入：
- `m_eCardType`
- `m_cMaxLevel`
- `m_cMaxPoint`

`CardType()`、`MaxLevel()`、`Point()`是上述字段的读取接口。算法中写入的CardType值后续由模式规则和牌型比较逻辑使用。

`CNewCardSet.IsFlush()`会忽略`IsWild()`的牌，只比较其余非癞子牌的`Shape()`；若所有非癞子牌同花色则返回true。若整手牌均为癞子，循环内没有遇到冲突，函数也返回true。

### 牌点映射与排序
`CNewCard.NumberToLevel(number)`和`LevelToNumber(level)`是一对受静态`IsUseGDLevel`影响的映射。普通模式和掼蛋等级模式使用不同的偏移规则；两个方法都特别处理0值和特殊牌编号。对有效普通点数，两者是互逆转换路径。

`CNewCard.bigger(other,flag)`比较逻辑不只是点数：
- 只要任一牌是癞子，就使用当前Level/LevelChanged；两张牌处于特殊等级时再回到原始Number映射比较；
- 等级不同时先比较等级；等级相同再比较原始点数映射，最后比较花色/同点排序；
- 两张普通牌则先比较Level，再比较NumberToLevel与花色。

`CNewCardSet.SortByLevel(flag)`用上述`bigger()`进行双重循环排序；flag控制交换方向。 `ResetWildChange`、`ResetBombCardLevel`和`UpdateLevel`则批量调用牌对象对应方法，说明牌组在不同玩法切换时会重置或刷新等级状态。

## 2. 炸弹列表和炸弹枚举分派
`CCardTypeFactory.GetAllBombCardType()`懒初始化并返回9个CardType：
`[30,31,32,33,34,40,41,42,43]`。
索引0至8分别对应CardType枚举中的Bombcard_Bomb0、Bomb1、Bomb2、Bomb3、Bomb4、Bomb5、Bomb6、Bomb7、Bomb8。Stage191的Bombcard_Bomb1至Bomb8并非自己固定写死输出值，而是经共享`CheckCardsBombCardPossible`从此列表动态选择。

`CCardHelp.FindBooms(hand,out,c)`按当前PlayingMethod分派：
- 7 → `FindBooms4P`
- 24 → `FindBooms5P`
- 3 → `FindBooms2v2`
- 9或12 → `FindBoomsBombCard`
- 10或22 → `FindBoomsDespair`
- 13 → `FindBoomsGD`
- 其他 → `FindBoomsBase`

`FindBoomsBase`从牌点桶中找恰好4张的点数并写CardType 15；同时若两张王都在手牌中，输出CardType 25。 `FindBoomsDuoJin`还区分三张带BoomTick（CardType35）、四张硬炸（15）、超过四张长炸（26）以及两王（25）。

`CCardHelp.HaveKingBoom`会收集两个王的牌。普通模式中两张王即满足条件；PlayingMethod 7或13分支中要求收集到4张王牌才返回true。

## 3. 算法实际调用覆盖
从Stage191的58个CheckCardType函数中检索直接调用：
- `SetCardTypeAndMaxLevel`：135次；
- `GetWildCardCount`：37次；
- `NumberToLevel`：36次；
- `GetLevelTuple`：25次；
- `GetBombCardCount`：15次；
- `CheckCardsJokerPossible`：9个算法；
- `SortByLevel`：10次；
- `IsFlush`：4次；
- `CheckContinue3Tuple`：4个算法；
- `CheckContinueBomb`：连炸算法直接使用1次。

这说明等级桶、癞子计数和CardType写入是大多数牌型实现的公共底层，不是每个算法各自维护独立计数逻辑。Bombcard的炸弹列表由跨方法调用间接使用，因此不计入58个算法函数体中的直接`GetAllBombCardType`字符串次数。

## 4. 算法工厂过滤规则复核
`CCardTypeFactory.ExecuteCardTypeCheck(id,cardSet,out,bypass)`：
- 若`bypass`为false且工厂级`m_eRule===1`，会直接跳过算法ID12（TriplePlusTuple）、15（ContinueTriplePlusTuple）、20（FourPlusTwoTuple）。
- 其他情况下从`m_CardAlgorithmMap[id]`取已注册对象，存在时调用其`CheckCardType(cardSet,out)`，没有对象则返回false。

该规则与Stage190的缓存PlayingMethod不同：这里读的是工厂级当前`m_eRule`字段，后续仍需确认它在房间切换、回放和退出场景的更新时序。

## 5. GitHub增量产物与入库状态
已提交：
- `tools/wxapkg/extract_shared_card_helpers_stage192.js`：可复现57个共享方法抽取和Stage191算法调用覆盖。
- `analysis/stage192/DDZ_Stage192_Shared_Helper_Manifest.csv`：57个方法所属模块、owner、参数、体积和调用集合。
- `analysis/stage192/DDZ_Stage192_Helper_Usage_Summary.csv`：核心辅助函数调用频次摘要。
- `analysis/stage192/DDZ_Stage192_Machine_Summary.json`：阶段指标和范围说明。
- `analysis/stage192/Stage192_阶段报告.md`：本报告。

完整逐算法关系CSV、完整57个函数体集合以及25个重点函数体均可由解析器复现，当前未单独入库，以免把可重建的大体量中间文件重复拆成多次仓库提交。

## 6. 进度
| 子任务 | 完成度 |
|---|---:|
| 57个共享方法索引 | 100% |
| 等级桶/癞子/王判断 | 100%（静态方法体） |
| 连续三张/连续炸弹公共判定 | 100%（静态方法体） |
| CardType/MaxLevel写入与读取 | 100% |
| 炸弹枚举列表与模式分派 | 100% |
| 58个算法的共享函数调用覆盖 | 100% |
| 真实手牌输入输出测试 | 0% |
| Emscripten/C++原始实现恢复 | 未完成 |

**总体进度维持96%**（工程范围加权估算，不是运行时等价率、原始源码保真率或最终交付完成率）。

## 7. 未完成事项
1. 按实际牌点、王、癞子、BombCard标记构造合法输入，验证上述公共函数和58种算法的输出；当前只完成静态提取。
2. 恢复`GetCards`、`GetCardsByNumber`、`DelCards`对普通牌、癞子变牌和底牌的选择/复制细节。
3. 深入`CCardHelp.CompareShapeByMaxLevel`、`IsFirstCardsBig*`和牌型等级比较，建立完整的“同类型比较”规则。
4. 继续追踪Emscripten C++对象的分配/释放、vector/指针引用和WASM边界。
5. 处理三个重复Webpack模块ID的40条歧义调用、未取得分包及MiniGameChat provider。

## 8. 下一阶段
Stage193：恢复`GetCards` / `GetCardsByNumber` / `DelCards`及牌组比较函数；建立CardType相同、CardType不同、炸弹压制、癞子变牌、底牌与王牌特殊比较的静态判定矩阵，并为58种算法生成可复核的边界测试向量。
