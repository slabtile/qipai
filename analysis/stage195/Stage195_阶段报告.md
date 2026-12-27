# Stage195：候选类型调用策略与 CardPool 生命周期还原

## 基线
使用Stage123完整工程、Stage186函数级恢复树和Stage188–194牌型分析结果。分析7个模块、44个方法，AST解析错误0。未重新下载分包；未进行真实微信对局测试。

## 一、两套独立对象池

**算法模块池**位于 ModuleCardAlgorithmBase / webpack module87074 / class u。它通过 u.m_instance 懒创建单例；构造时建立卡对象池和牌组池。池空时，GetCard 批量创建2张 CNewCard，GetCardSet 批量创建8个 CNewCardSet，然后各 pop 一个。传入源对象则 assign/SetCards 复制内容，不传则 Clear。ReturnCard/ReturnCardSet 仅将非空对象 push 回池，不在归还时清空。

**游戏模块池**位于 ModuleInGameBase / webpack module23656 / class C。它通过 C.Instance=new C 建立静态实例，与算法模块的 u.m_instance 不同。它也批量创建2张 CNewCard 或8个 CNewCardSet，借出时复制或Clear、归还时只push。其 Reset() 方法为空。

两个池都没有显示固定容量上限：池再次耗尽会补充新的2/8批次。两池不能合并，也不能把 CNewCardSet.GetCard() 误算成独立CardPool借出。

## 二、生命周期约束
- 借出时清理/复制，归还时不清理；Return 后借用者必须放弃该对象，不能继续修改或保存为独占对象。
- 无所有权校验、重复归还保护或容量上限代码；这是可见实现特性，不代表已观察到真实重复归还。
- 算法池 disposeMember 把两个数组置null，dispose调用它；在这些方法中没有同步重置 m_instance。外部是否调用dispose、调用后如何销毁单例仍未确认。
- 游戏池 Reset 函数体为空，没有清理对象池数组。

## 三、算法池11个借用位置
GetCards(2 sets/2 returns)、GetCardsByNumber(2/2)、AddBuffChangeLevel(1 card/1 return)、GetMaxPoint(1/1)、IsSubSet(1 set/两条互斥Return分支)、SortByTuple(1/1)、SortByContinue3(2/2)、SortByBombCard(2/2)、SortByTuple4(2/2)、swap(1 card/1 return)、SortByJoker(1/1)。具体用途和分支平衡情况见 Pool_Use_Sites CSV。

## 四、候选生成调用点并不统一取同一索引
1. 46781 / CheckGiveCard：MustGive先执行 FilterCardType 和连续三张/四带二特殊处理，候选可用时取首项；跟牌路径先筛掉不能大过上一手的候选，再FilterCardType；没有候选返回-3、唯一候选直接选择，多候选可能自动选炸弹，否则保留-4。
2. 25384 / UpdateSelectCardTypeAnim：一个候选显示其CardType；多个候选检查是否全属于[6,9,10,-1,-2]特殊类型组，不满足则UI类型归零。
3. 70327 / HasSameFollowCardTypeAsLast：扫描全部候选，任意一项与上家牌型家族匹配即true；XB炸弹/特殊压制族与sJ王牌族分别按家族匹配，其他类型精确匹配。
4. 88126 / GetTrustGiveCardSet：修复CardType为0的托管结果时取vector[0]；首出回退也是复制vector[0]。
5. 88126 / GetTrustGiveCardsOld：首出、手牌不超过10张、生成成功且候选非空并通过KingBoom拆牌保护时取最后一项；否则可能走癞子处理和ClientFirstHint。
6. 88126 / GetHintGive：首出候选非空时取最后一项，空时调用ClientFirstHint。
7. 63654 / GetGiveCardSetHint：修复上一手缺少CardType的情况，再按PlayingMethod选择提示器并执行HandleBottomCardFirst。
8. 63654 / MakeRightCardTypeAndMaxLevel：将癞子规范化后枚举候选，对每个候选执行相同规范化，与输入集合内容匹配后恢复CardType/MaxLevel。

返回值含义沿用Stage194结论：GetCardAllType的布尔结果反映候选生成成功或回退，而不是简单判断输出vector长度。

## 五、GitHub增量
新增：
- tools/wxapkg/analyze_candidate_callers_and_pool_stage195.js
- analysis/stage195/DDZ_Stage195_Pool_and_Caller_Method_Manifest.csv（44方法）
- analysis/stage195/DDZ_Stage195_Pool_Lifecycle.csv（两套池）
- analysis/stage195/DDZ_Stage195_Pool_Use_Sites.csv（11借用位置）
- analysis/stage195/DDZ_Stage195_Candidate_Callsite_Strategies.csv（8调用策略）
- analysis/stage195/DDZ_Stage195_Machine_Summary.json
- analysis/stage195/Stage195_阶段报告.md

本地使用Node v22与TypeScript AST重新运行，44方法/7模块/0解析错误，脚本通过node --check。没有运行时验收。

## 六、进度
| 子任务 | 完成度 |
|---|---:|
| 两套CardPool定义/初始化 | 100%静态分析 |
| 借出/归还语义 | 100%静态分析 |
| 11个算法池借用点 | 100% |
| 8个候选消费调用点 | 100% |
| dispose/Reset的调用方生命周期 | 待确认 |
| 借用/重复归还压力测试 | 0% |
| 微信实际局内验收 | 0% |

**总体进度维持96%**（工程范围加权估算，不是运行时等价率、源码保真率或最终交付完成率）。

## 七、未完成事项
1. 查明两套池的dispose、Reset及模块卸载调用位置。
2. 深入GiveStrategy.FilterCardType、SpecialHandleContinueTriple、SpecialHandleFourPlusTwo、SortCardTypeTooMany和FindBombCardTypeIndex。
3. 恢复托管旧/新策略在各种PlayingMethod下的具体候选偏好。
4. 恢复CNewCardSet复制、赋值、清空、对象数组容量及customData复制细节。
5. 继续主程序、协议事件、分包加载和未取得的AppBrand资源；处理40条重复Webpack module ID运行时上下文歧义。
6. 所有部分完成整合与测试后再生成最终完整源码ZIP并存入资料库。

## 下一阶段
Stage196：追踪GiveStrategy多候选过滤/优先级函数和FindBombCardTypeIndex，建立候选排序与自动选炸弹决策表；同时追踪两个CardPool的dispose/Reset及模块初始化调用方。
