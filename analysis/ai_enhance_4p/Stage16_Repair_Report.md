# Stage 16 修复报告：对子候选恢复与炸弹结构保护

目标：微信 8.0.81 / wxapkg 485 / PlayingMethod 7 / 四人斗地主。

## 三局日志定位

日志目录：`analysis/ai_enhance_4p/device_logs/2027-01-02_stage15_session/`。共 40 条 `cocos_play`、7 条 `cocos_order`；40/40 次轮次门禁接受本机 chair 0，`w_()`、`mIc()`、HKj 提交链均有 40 次记录，Status 持续更新。

**第一局**（`2027-01-02T11:44:25.318Z`）：地主出对子 8。旧候选日志有对子 9、对子 J，却没有用户指出的对子 10；最终选对子 J，从四张 J 中拆出两张。是候选不全与炸弹拆分代价偏低两个问题。

**第三局**（`2027-01-02T11:50:29.565Z`）：地主出对子 9，进入评分的两个候选均为炸弹，最后以 `bomb_saved` 过牌。该局起手 `WPh` 快照有两张 J，此前已选牌记录未消耗这两张 J。旧版 `native_MH_follow_full=0`，对子 J 没有进入评分。

根因：wxapkg 485 原版 `Otc.ldb(a,b,e)` 跟牌时将目标牌 `a` 传给 `g.MH` 参数 `bxa`，本机手牌传给 `wG`；旧收集器错误地把整手牌传给 `bxa`，遗漏普通同牌型对子响应。

## Stage 16 修复

1. 跟牌枚举改为 `g.MH({ bxa: new g.Wo(lastGive), wG: hand, nYb: true }, out)`，候选来源为 `native_MH_follow_target`；仍与 JG.Nuh/Ltc 合并去重，并经原生 `g.sA/g.Jtc` 和四人白名单复核。
2. 新增完整四张同点炸弹损失计数（含四王炸识别）。普通非紧急跟牌时，只要存在不拆炸弹的合法候选，就过滤拆弹对子/单张；拆除完整炸弹增加 18 分结构代价。
3. 若唯一普通跟牌必须拆弹，返回 `bomb_split_saved`。一手走完优先；目标本身是炸弹、urgent/pressure 沿用原有使用炸弹例外。
4. 新增 `nativeRejectedReasons`、最多 16 条 `nativeRejectedSamples`，以及 `bombSplitFilteredCandidates`，用来区分候选解码失败、不在手牌、原生比较器拒绝和炸弹保护过滤。

## 其他日志

- 15 次 `no_legal_4p_response_pass` 中多条目标为 5–7 张长炸，并有 CardType 7/13/14 未注册候选；不放宽 eRule4P 白名单。
- 6 次 `bomb_saved` 中第三局对子 9 为候选遗漏造成的误过牌；其他记录主要仅有炸弹候选，继续保留炸弹节制。
- 12 次 `protect_teammate` 暂无充分证据判定漏压；本组三局地主座位为 2/3，没有触发 Stage15 的 landlord seat 1 下一手采样场景。
- Status 的 `lastStage=module_poll_gave_up` 与 `playHooked=true`、`mIcWrapped=true` 并存，且实际有 40 次 play hook 记录；这是通用 Runtime module poll 未找到另一入口，不代表 Cocos 斗地主 Hook 停止。

## 回归与验证

- `test_play_evaluator.js`：四张 J + 对子 10 对抗对子 8；仅拆 J 炸弹时保留炸弹；urgent 例外；两张 J 对抗对子 9。
- `test_pattern_generator.js`：断言跟牌 MH.bxa 收到实际目标对子。
- `test_play_hook.js`：端到端模拟上述两种异常。
- GitHub Actions Run [53295557988](https://github.com/slabtile/qipai/actions/runs/53295557988) 已通过源码生成、JS 语法/策略/Hook、500 手牌压力测试、Java 测试及 Java 编译。

**工程范围加权进度：97%。** 此估算代表源码与自动化验证范围，不代表实战胜率、运行时等价率或真机交付完成率。Stage16 APK 仍需目标手机验证。
