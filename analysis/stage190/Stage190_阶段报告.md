# Stage190：PlayingMethod 到具体牌型算法注册表还原

## 基线与方法
继续以 Stage123 完整工程和 Stage186–189 的普通 Unity bundle 函数级源码为基线。本阶段聚焦 `ModuleCardAlgorithm` 的 `CCardTypeFactory`，解析构造函数注册、算法类型枚举、`configPlayingMethod` 的前置条件与 switch 分支，以及每种玩法的缓存规则对象。

## 1. 算法注册清单
- 算法类型枚举 `EAlgorithmTypeName` 共61项，ID 0–60。
- `CCardTypeFactory` 构造函数实际调用 `RegCardAlgorithm(new ...)` 共58次。
- 58个类全部通过各自 `GetAlgoName()` 返回值映射到枚举，且58个注册ID互不重复。
- 三个未注册枚举：`eAlgorithmUnknow=0`、`eAlgorithmGuanDanStraightFlush=52`、`eAlgorithmMax=60`。其中52不是哨兵值：在整个 `ModuleCardAlgorithm` bundle 中只有枚举声明这一次引用，未见对应算法类注册。不能据此断言完整游戏完全没有其他路径实现同花顺，但这个算法工厂没有注册它。

## 2. 每种玩法最终启用的算法数
`configPlayingMethod(e)` 会先按条件写入两个基础算法，再执行 switch：
- `eAlgorithmSingle`：仅当 `e!==23` 时添加。
- `eAlgorithmFourHardBoom`：仅当 `e!==13 && e!==15 && e!==21 && e!==23` 时添加。
- switch 分支追加特定玩法算法；模式19在分支内执行 `clear()`，会清空此前已加入的基础算法。
- 最后按算法数字ID排序，再构造返回向量。

| PlayingMethod | 枚举名 | 最终算法数 |
|---:|---|---:|
| 0 | eRuleClassic | 14 |
| 1 | eRuleOneWildClassic | 16 |
| 2 | eRuleTwoWildClassic | 19 |
| 3 | eRule2V2 | 17 |
| 4 | eRuleRunFast | 12 |
| 5 | eRule3TuplePlus2Single | 14 |
| 6 | eRuleCopyCard | 18 |
| 7 | eRule4P | 11 |
| 8 | eRuleHappyWildClassic | 19 |
| 9 | eRuleBombCard | 23 |
| 10 | eRuleDespair | 15 |
| 11 | eRuleLianZha | 15 |
| 12 | eRuleBombCard2 | 23 |
| 13 | eRuleGuanDan | 12 |
| 14 | eRuleFiveTenK | 15 |
| 15 | eRuleWuzha | 17 |
| 16 | eRuleFightClassic | 14 |
| 17 | eRuleFightHappyWildClassic | 19 |
| 18 | eRuleFightTwoWildClassic | 19 |
| 19 | eRuleBiPai | 0 |
| 20 | eRuleDuoJin | 16 |
| 21 | eRuleBigTwo | 7 |
| 22 | eRuleDespair_NoSoftBoom | 15 |
| 23 | eRuleBaoHuang | 1 |
| 24 | eRule5P | 15 |
| 25 | eRuleAll | 2 |

完整算法ID集合见 `DDZ_Stage190_PlayMethod_Algorithm_Registry.csv`；每个算法ID和枚举名/实现类的对应关系见注册清单。

## 3. 发现原始 switch 的重复分支
`ModuleCardAlgorithmBase` 的规则枚举中，`eRule5P=24`。而 `configPlayingMethod` 中先出现 `case r.Dq.eRule5P`，后面再次出现字面量 `case 24`：
- 前一个分支命中值24，添加15个算法。
- 后一个分支写有40个算法，但同样匹配值24；JavaScript switch 按源码顺序，只执行第一个匹配分支，因此后面的40项分支永远无法命中。
- `eRuleAll=25` 没有独立 case，落到无匹配分支，只保留前置条件满足的两个算法（Single、FourHardBoom）。

这是原始打包JS中的可证实重复 case 现象。不能未经服务端/运行时验证，擅自把后一个 case24改写为25；但它很可能是后续检查 5P/All 规则行为的重点。

## 4. 规则对象缓存及工厂状态
- `m_PlayMethodRuleMap` 以 PlayingMethod 为键缓存 `CPlayMethodRule`。
- 首次 `getPlayingRule(mode)`：插入新规则对象，调用 `SetAllowAlgoritym(configPlayingMethod(mode))` 和 `SetPlayMethod(mode)`。
- 已缓存时：直接复用原对象。
- `RemovePlayingRule(mode)`：只删除对应缓存项；下次取用才重建。
- `SetPlayingMethod(13)` 置 `IsUseGDLevel=true)，模式21置 `IsCopyLevel=true)，其他模式将两个标志清零。
- `SetCardRuleType` 设置工厂级字段 `m_eRule`；`ExecuteCardTypeCheck` 也读取这个工厂级字段，而不是从缓存的每个规则对象取值。当 `m_eRule===1` 且调用未传入绕过标志时，会跳过算法ID12、15、20（TriplePlusTuple、ContinueTriplePlusTuple、FourPlusTwoTuple）。

这说明玩法规则对象按模式缓存，但部分辅助规则状态仍保存在算法工厂的全局当前字段中；还需继续追踪房间切换、回放和对局退出时是否正确更新/清理这些状态。

## 5. 新增 GitHub 产物
- `tools/wxapkg/extract_playmethod_algorithm_registry.js`：从 recovered module 39650 与 87074 复现算法注册表、玩法模式表和 switch 重复分支审计。
- `analysis/stage190/DDZ_Stage190_Registered_Algorithm_Inventory.csv`：58个已注册算法类、枚举名和数字ID。
- `analysis/stage190/DDZ_Stage190_Algorithm_Enum_Inventory.csv`：完整61项算法枚举。
- `analysis/stage190/DDZ_Stage190_Algorithm_Registration_Gaps.csv`：3个未注册枚举项。
- `analysis/stage190/DDZ_Stage190_PlayMethod_Enum.csv`：26项规则模式枚举。
- `analysis/stage190/DDZ_Stage190_PlayMethod_Algorithm_Registry.csv`：每种模式实际启用的算法ID集合和数量。
- `analysis/stage190/DDZ_Stage190_Switch_Case_Audit.csv`：switch分支顺序、重复命中与不可达分支记录。
- `analysis/stage190/DDZ_Stage190_Machine_Summary.json`：机器可读的关键指标、缓存机制及重复分支结论。

完整逐项算法展开清单由脚本生成，不替代原始bundle或函数级源码。

## 6. 进度
| 子任务 | 进度 |
|---|---:|
| 58个注册类与算法枚举ID映射 | 100% |
| 26种规则模式的最终算法数量 | 100% |
| 基础算法前置条件及模式19清空行为 | 100% |
| 重复 case24 与 eRuleAll 默认行为核查 | 100% |
| 规则对象缓存生命周期与工厂状态 | 100%（静态实现路径） |
| 58种算法具体 CheckCardType 规则实现 | 待后续逐类分析 |
| 微信运行时/真实牌局验证 | 0% |

**总体进度维持96%**（工程范围加权估算，不是运行时等价率、作者源码原貌还原率或最终交付完成率）。

## 7. 未完成事项
1. 逐类提取58个算法的 `CheckCardType`，还原输入条件、牌型编号、最大牌点、癞子/炸弹处理。
2. 检查ID52同花顺枚举在其它玩法组件或服务端协议是否有独立处理路径。
3. 追踪 `SetCardRuleType`、`SetPlayingMethod`、`RemovePlayingRule` 的调用时序，确认缓存和全局标志在切换房间/回放/退出时的生命周期。
4. 对模式24的重复分支进行上下文对照；保留原包实际行为，不在还原源码里擅自“修复”。
5. 继续梳理 `ModuleBaseDDZ`、`ModuleInGameBase`、`ModuleOutGame` 的牌局协议、状态机和UI交互。
6. 补齐当前已知缺少的AppBrand包与其它分包；相关设备定向采集仍待运行。

## 8. 下一阶段
Stage191：从已注册58类中逐个提取 `CheckCardType` 和依赖辅助函数，先覆盖基础牌型、三带/连牌、炸弹与癞子算法；建立“算法ID → 判定条件 → 输出CardType/MaxLevel → 启用模式”的完整表，并优先核查GuanDan同花顺ID52缺少注册的现象。
