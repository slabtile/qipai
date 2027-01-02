# Stage 15 修复报告：队友领先时的地主风险拦截与 Status 快照修复

日期：2027-01-02；目标：微信 8.0.81 / wxapkg 485 / 四人斗地主 / PlayingMethod=7。

## 日志结论

- 三局共 30 条出牌决策、6 条叫分决策。30/30 回合门禁接受本机 chair 0；轮次平均年龄约 109ms，最大 128ms。
- 第 2 局 2027-01-02T11:01:16.922Z：上家队友 chair 2 出四张炸弹，地主 chair 1 剩 20 张且正是本机 chair 0 过牌后的下一位。本机有 2 个合法跟牌候选，却被旧版 protect_teammate 分支提前过牌；地主随后接手。
- 这不是轮次门禁故障，而是策略无条件保护队友：只看上家属于队友，没有预测下一位地主是否能打过这手牌。
- 本轮 10 次实际增强器出牌均符合四人 CardType 白名单；原生原始候选中未注册类型被过滤，不代表最终输出违法。
- 3 条 no_legal_4p_response_pass 对应 6 张长炸 CardType 26，原生生成候选全为白名单禁止的 7/13/14；目前没有证据证明存在合法漏牌，继续保留安全过滤并监测覆盖率。
- 2 条 bomb_saved 发生时地主尚有 12/10 张且候选仅余炸弹；没有证据要求放宽炸弹资源规则。
- Status JSON 停在初始化时间而 Log 正常增长。原因是 Cocos 事件总线及监听器上下文形成循环引用，JSON stringify 异常又被空 catch 吞掉。Logcat 未见微信 fatal exception 或 SIGSEGV。

## Stage 15 策略修复

- 本机视角固定 chair 0；只有 landlordSeat=1 才是本机过牌后立即行动的地主（原版回合座位按 0→1→2→3 推进）。
- 仅当上家为队友、地主下一位、地主余牌可信、未见牌池有效且牌型受采样器支持时，对地主做默认 64 次确定性抽样。
- 若抽样风险大于 0，取消 protect_teammate 提前过牌，进入正常候选评分/搜索和原生合法性复核；地主有机会压过队友牌时，允许用合法炸弹防守。
- 若风险为 0、地主不在下一位、历史不可信、牌型不支持或估算异常，则继续保护队友，不凭未知牌信息盲目抢牌。
- 新字段：landlordNextAfterSelf、teammateLeadThreatRisk、teammateLeadThreatSamples、teammateLeadThreatSampled、teammateLeadThreatReason、teammateProtectionBypassed。64 次采样是启发式，不代表完整博弈解或胜率保证。

## Status 快照修复

- 序列化时排除 turnListenerBus / turnListener，仅记录 turnListenerBusAttached。
- 序列化失败不再完全静默：累计 statusWriteFailures 并保存 lastStatusWriteError。
- 增加循环引用模拟测试，要求监听器安装后 Status 继续写入且 JSON 可解析。

## 验证与剩余事项

Stage 15 的 GitHub Actions Run 53290953012 已成功：包含源码生成、JavaScript 语法/策略/Hook测试、500 手牌压力测试、Java测试和 Java 编译。该结果不代表真机已验证。

新增 evaluator 测试覆盖地主下一位风险拦截、风险为零与地主非下一位时继续保护，以及更高炸弹识别；hook 测试覆盖真实队友炸弹场景和 Status 循环引用。Stage 14 轮次门禁、余牌和白名单测试保留。

真机仍需安装新 APK，重复检查队友出四张/长炸、地主在 seat 1 和非 seat 1、风险为零/大于零、历史牌池有效/无效，并观察 Status 时间戳。

**工程范围加权进度：96%。** 此数值估算源码与自动化验证范围，不代表实战胜率、运行时等价率或真机交付完成率。剩余为 Stage 15 真机回归、采样误差校准、长炸候选覆盖率和原版同发牌对照统计。