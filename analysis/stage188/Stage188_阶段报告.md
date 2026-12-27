# Stage188：牌型算法类与 Unity WASM 边界还原

## 基线与范围
基于 Stage186 的2,254个普通 Unity Webpack 函数和 Stage187 的6,610条导出键映射继续分析。本阶段复用 Stage123 完整工程中的现有文件，不重复采集微信缓存。

## 算法符号解析
经模块26701 → 39650、模块12432 → 87074的 Getter/require关系，91个公开符号全部解析到局部绑定（算法层15个，CardBase层76个）。识别到738条类成员证据，包括构造器、原型成员、静态成员和编译器生成别名，并非738个互不重复的原始源码方法。

关键API包括 CCardHelp、CCardHinter、CCardTrust、CCardType、CCardTypeFactory、CCardsIntelligenceAuto、CNewCard、CNewCardSet。方法族涵盖牌型识别、牌组变换、提示、托管、智能选牌、玩法注册与卡牌数据操作。

## 局内调用链
64条算法层导入记录来自 ModuleInGameBase 60条、ModuleOutGame 4条：
- 63654：GetGiveCardSetHint，连接 CCardTypeFactory 与不同玩法提示器。
- 27115：维护手牌触摸/滑动选择状态，使用 CCardsIntelligenceAuto.IntelligenceGive 执行智能选牌。
- 88126：托管出牌，在旧/新策略间分支，调用 CCardTrust.DoTrust；必要时通过当前规则枚举牌型并修正 CardType。
- 61339：接收癞子事件，刷新 WildNumber / ExWildNumber，并调用 CCardType.SetWildNum。
- 31526：按 Scene/RoomType 设置 CCardTypeFactory.SetPlayingMethod，连接回放、首出牌和同步手牌事件。
- 46781：出牌服务层，调用提示和合法性检查，过滤不大于上手的牌，处理特殊玩法炸弹选择、请求发送和手牌同步。

## Unity WASM边界
Stage123 mini_game 仅发现一个 WASM：wasmcode/ea47216f2e6d309b.webgl.wasm.code.unityweb.wasm。大小11,148,689 bytes，SHA256为 bd3d80e8c5a17f691ff3bec8c18b3d2d9c180ed85281dedfca3eaec3c68c8a17；Node WebAssembly.Module编译通过；imports 1,090、exports429、函数名称记录4,341。配套 wasm.br 解压后与 wasm 逐字节相同。符号包含 Mono、Emscripten、TSDKJS、WX、Mina 等运行时/平台接口；没有发现 card/poker/landlord/ddz/guandan/bomb/hint/algorithm 命名符号。不能据此断言该WASM实现了牌型算法JS bundle。

## 进度
| 子任务 | 进度 |
|---|---:|
| 算法公共符号两级解析 | 100%（91/91） |
| 类成员索引 | 100%（738条证据） |
| 局内调用交叉引用 | 100%（64条记录） |
| Unity WASM完整性检查 | 100% |
| 三个重复模块ID运行时消歧 | 0%（40条多候选） |
| 原始C++/TypeScript作者源码恢复 | 未完成 |
| 微信端运行时验收 | 0% |

**总体进度维持96%**（工程范围加权估算，不是运行时等价率、源代码原貌还原率或最终交付完成率）。

## 未完成事项
1. 还原 CCardHinter / CCardTrust 具体规则分支及参数、返回值。
2. 解析 CCardTypeFactory 与 CPlayMethodRule 的玩法注册和规则分派。
3. 从 module 87074 提取 Emscripten生成类/绑定方法，寻找 source map 或其他原始代码映射。
4. 根据 chunk loader/module cache 消歧 17944、75564、81817 的40条依赖。
5. 查明 MiniGameChat provider并执行 Stage185的70个AppBrand包定向补采。
6. 继续恢复 ModuleBaseDDZ、ModuleInGameBase、ModuleOutGame 状态与事件链。

## 下一阶段
Stage189：提取 GetGiveCardSetHint、GetTrustGiveCardSet、UIGiveCard、CheckGiveCard、癞子事件和玩法配置的具体条件、调用参数及调用次序，建立规则策略/托管/选牌/服务器出牌的可验证流程图。