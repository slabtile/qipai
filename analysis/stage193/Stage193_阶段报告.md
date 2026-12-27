# Stage193：牌组筛选、出牌大小比较与玩法牌型优先级还原

## 基线与方法
继续使用Stage123完整工程中的wxapkg原始包和Stage186恢复出的Webpack函数级模块。本阶段解析两个内部模块：ModuleCardAlgorithm（模块39650）和ModuleCardAlgorithmBase（模块87074）。使用TypeScript AST抽取54个方法（算法模块26个、CardBase模块28个）。没有执行真实微信牌局，也不把静态逻辑描述成已通过运行验证。

## 1. 牌组按点数取牌

### CNewCardSet.GetCards(destination, number, count)
该方法先复制当前牌组至临时对象并排序，再分三段填充destination；每一段选中的牌都会从临时源集合删除，防止重复选择。

1. **同点数底牌优先：**从排序集合尾部向前找 `Number()==number && IsBottomCard() && !IsWild()`。
2. **同点数普通牌：**数量不足时，再从尾部向前找 `!IsWild() && Number()==number`。
3. **变更癞子补足：**仍不足时，从头向后找 `IsWild() && IsWildChanged() && LevelChanged()==NumberToLevel(number)`。

最后将临时选中牌复制到destination，释放对象池临时牌组并返回实际取得数量。第三阶段只使用已经变更、且变更后等级正好对应目标点数的癞子；普通未变更癞子不会被此处直接用作点数替代。

### GetCardsByNumber(destination, number, count)
同样在临时牌组上排序并从尾部向前扫描，但只按 `Number()==number` 选牌，不检查 `IsWild`、`IsWildChanged`、`LevelChanged` 或 `IsBottomCard`。因此它不是 `GetCards` 的等价简化版：没有底牌优先和已变更癞子替代分支。

## 2. 单张查找与删除

### GetCard(number, shape=0)
当 `number!=0 && shape==0` 时扫描同点数牌：首次遇到的普通牌先作为候选继续扫描；若后续遇到底牌则立即优先返回；若没有底牌，保留 `Shape()` 最大的同点数牌。若没有取得候选，再按精确 `Number+Shape` 查找。索引读取对负数或越界索引返回null。

### DelCard
- `DelCard(card)`：若卡对象带非空 `customData`，先按 `GetChar()+customData` 完全匹配；未找到时回退到字符查找。
- 字符查找优先删除 `GetChar()` 相同且 `customData===null` 的牌；没有才删除第一张字符相同的牌。
- `DelCard(number,shape)`：先删除 `Number+Shape` 相同且 `customData===null` 的牌；没有才删除任意同点数/花色牌。
- 删除位置后，后续数组元素向前移动一位，牌组长度减1。
- `DelCards(otherSet)` 将只读卡逐张复制后调用 `DelCard`，继承上述customData优先语义。
- `AddCard(card)`复制卡对象并分配新ClientChar；双参数重载先执行 `ChangeToLevel` 再加入。

这说明原始牌面Number/Shape与当前变更Level是分别保存的；查找/删除身份不能只依赖变更后的等级。

## 3. 比较前先验证牌型是否合法

`CheckCardsType(candidate, reference, flags)`复制candidate为临时CardSet，调用当前 `CPlayMethodRule.FindCardTypesPossible` 枚举可用牌型；只有枚举结果中同时找到与candidate相同的 `CardType()` 和 `MaxLevel()` 才返回true。最后释放临时牌组与枚举容器。

因此 `IsFirstCardsBig*` 并非简单比较传入对象已有CardType字段；多个玩法会先按当前规则重验候选，再进行大小比较。

## 4. 玩法大小比较分派

`IsFirstCardsBig(candidate, previous, flags)` 按PlayingMethod分派：

| 分派 | PlayingMethod | 关键规则 |
|---|---|---|
| Base | 默认（不含3、9、12、10、22、13、21、23） | 同类型同张数先比较MaxLevel；跨类型进入炸弹等级表；Mode6用复制牌等级表；Mode24有5P特殊比较。 |
| 2v2 | 3 | 先尝试同类型同张数MaxLevel比较；跨类型只比较达到炸弹等级门槛的候选，并考虑长炸张数。 |
| BombCard | 9 | 使用BombCard等级表；同等级先比较张数，再按是否全为BombCard与MaxLevel判定。 |
| BombCard2 | 12 | 与Mode9使用不同BombCard等级顺序；特殊王等级相同情况下可直接比较MaxLevel。 |
| Despair | 10、22 | 同类型同长度有相邻等级特殊路径；跨类型从专用高炸弹阈值开始比较。 |
| GuanDan | 13 | 同类型同长度比较MaxGDLevel；跨类型等级表包含同花顺CardType44与按张数分级的长炸。 |
| BigTwo | 21 | 必须同张数；5张牌先比较牌型类别次序，再比较MaxLevel；顺子和同花顺先UpdateLevel(true)再按最大等级花色比较。 |
| BaoHuang | 23 | 先做当前规则合法性校验；张数相同且满足特殊王等级桶约束后比较MaxLevel。 |

## 5. 各玩法CardType等级覆盖

`FindTypeLevel(cardType,size)`按当前PlayingMethod转向不同映射，CardType数字不是跨玩法通用大小：
- 默认：软炸20、四炸15、变炸21、纯癞子炸22、长软炸23、长变炸24、王炸25、连炸39分别映射到20–27。
- 2v2：4炸、王炸、3王、4王、长炸单独排序；长炸CardType26按5/6/7/8张映射不同等级。
- BombCard(9)与BombCard2(12)：都使用 `GetAllBombCardType()` 但BombCard2把王炸排到BombCard1–8前面，不能共用等级表。
- Despair(10/22)：专用层级从CardType36开始，覆盖三炸、普通炸、变炸、长炸和王炸。
- GuanDan(13)：同花顺CardType44、CardType26长炸按张数映射。
- BigTwo(21)：把顺子2、同花47、CardType8、CardType48、同花顺44映射到101–105。
- FiveTenK(14)、Wuzha(15)、DuoJin(20)、FivePlayer(24)也各有独立映射；Mode6另有CopyCard映射，仅在Base比较路径覆盖部分类型。

完整数字覆盖见 `DDZ_Stage193_Type_Rank_Overrides.csv`。没有列出的CardType在对应函数中保持原始数值；长度相关类型只在源码指定张数下生效。

## 6. 比较中的特殊条件

- **Base/双癞子：**当 `IsPlayingMethodTwoWild()` 为真、候选与上一手均为类型21/22组合、至少一方为类型21且张数相同时，提前返回false。
- **Base/跨类型炸弹：**`FindTypeLevel(20)`为炸弹门槛。Mode6使用CopyCard等级表。长炸23/24/26/39先比较张数，再比较等级/MaxLevel；5王、6王等排除在该长度分支之外。
- **2v2：**以 `FindTypeLevel(15,4)` 为门槛；CardType26长炸先比较张数。
- **BombCard：**以 `FindTypeLevel(30)` 为门槛；双方均全由BombCard组成且张数相同，不能仅凭MaxLevel获胜。
- **Despair：**同类型同长度时，若上一手未达MaxLevel上限，候选MaxLevel高一级或达到上限，有专用成功路径；另有专属炸弹等级表。
- **GuanDan：**同类型同长度先比较MaxGDLevel，不是一般MaxLevel；CardType26长炸按张数映射层级。
- **BigTwo：**不同张数直接不成立；单张、对子、三张必须同CardType；5张组合的类别顺序为CardType2→101、47→102、8→103、48→104、44→105。
- **BaoHuang：**若上一手含特殊王桶 `SP`、张数不同，或上一手 `L$` 桶张数多于候选 `SP` 桶张数，则候选不能胜出；否则再比较MaxLevel。

`r.XB(cardType,playingMethod)` 在BombCard/Despair路径中充当类型排除谓词。本阶段保留为待解析helper，不根据调用位置猜测内部规则。

## 7. 新增产物
- `tools/wxapkg/extract_card_comparison_stage193.js`：复现54个目标方法提取。
- `tools/wxapkg/build_stage193_comparison_tables.py`：生成玩法比较矩阵、等级覆盖及牌组取牌优先级表。
- `analysis/stage193/DDZ_Stage193_Selected_Method_Manifest.csv`：54个方法索引。
- `analysis/stage193/DDZ_Stage193_Comparison_Mode_Matrix.csv`：玩法比较分派表。
- `analysis/stage193/DDZ_Stage193_Type_Rank_Overrides.csv`：玩法专用CardType比较等级覆盖。
- `analysis/stage193/DDZ_Stage193_Card_Selection_Priority.csv`：取牌/查找/删除优先级。
- `analysis/stage193/DDZ_Stage193_Machine_Summary.json`：机器指标。
- `analysis/stage193/Stage193_阶段报告.md`：本报告。

完整54个方法体JSON由解析器重新生成；原始函数仍保存在Stage123包的解包工程和Stage186函数级恢复树中，本阶段不把35KB的派生快照作为唯一代码来源。

验证：提取脚本通过 `node --check`，本轮解析54个目标方法，0个AST解析错误。未完成真实牌局或微信端验证。

## 8. 进度

| 子任务 | 完成度 |
|---|---:|
| 54个比较/牌组方法提取 | 100% |
| GetCards三段取牌策略 | 100%（静态函数体） |
| GetCard / DelCard对象身份语义 | 100%（静态函数体） |
| 8条比较路径及玩法分派 | 100%（静态函数体） |
| 玩法CardType等级覆盖表 | 100%（源码明确的映射分支） |
| 自动化模拟/真实牌局验证 | 0% |
| 原始C++/TypeScript作者源码恢复 | 未完成 |

**总体进度维持96%**（工程范围加权估算，不是运行时等价率、原始源码保真率或最终交付完成率）。

## 9. 未完成事项
1. 解析 `r.XB`、`r.sJ` 和 `FindTypeLevel`调用的类型筛选helper。
2. 还原 `CNewCard.isBiggerShape`、`bigger`、`NumberToLevel`、`LevelToNumber` 与掼蛋/复制牌等级的完整交互。
3. 构造明确卡对象字段的合成测试；没有可证实输入来源前，不声称等价于服务器规则。
4. 追踪 `CPlayMethodRule.FindCardTypesPossible` 对候选集的排序、去重和优先选择。
5. 解决Framework/GVoiceSDKWX/Bootstrap三个重复Webpack模块ID的40条静态引用歧义。
6. 补齐未取得的微信AppBrand包与MiniGameChat provider，并进行微信端运行验收。

## 10. 下一阶段
Stage194：深入解析 `r.XB`、`r.sJ`及玩法牌型比较调用的辅助谓词；还原CPlayMethodRule候选生成、排序和去重机制，然后以合成卡牌对象构造边界测试向量，验证静态比较矩阵的内部一致性。
