# Stage187：Webpack 导出符号恢复与斗地主牌型接口识别

## 基线与范围
- 基线：Stage186 普通 Unity 分包 Webpack 函数级恢复结果（2,254 个函数、18,977 条去重数字依赖边）。
- 本阶段在每个函数体内使用 TypeScript AST，定位 Webpack `require.d(exports, {...})` 导出 Getter、显式 `exports.x = ...` 赋值，以及对数字模块导入结果的直接属性访问。
- 不重复 Stage182/183 已完成的4个微信插件；只分析普通小游戏/Unity bundle。
- 结果是构建产物导出符号和打包函数内的局部绑定，不等同于原始开发源文件中的完整类名、接口名或注释。

## 1. 函数级符号解析
- 扫描函数：2,254。
- AST 解析成功：2,254/2,254，解析错误：0。
- 有可识别导出的函数：2,147。
- 导出符号映射：6,610 条（导出键 → Getter/局部绑定表达式）。
- 数字 require 原始调用出现次数：19,017。
- 去重后的模块依赖边：18,977；其中 18,937 条指向唯一模块定义，40 条仍有多候选，缺失目标 ID：0。
- 局部绑定的直接属性读取扫描覆盖 17,175 个导入调用记录；其中 16,662 条至少与目标模块的一个导出键产生名称交集。此项是静态线索，不是运行时调用次数：相同标识符的嵌套作用域遮蔽、重导出、解构别名和动态属性访问仍可能造成漏计或过计。

## 2. 已识别的斗地主牌型算法接口
在分包 `_-1481313678_481.wxapkg` 的 `src/Unity/ModuleCardAlgorithmBase/game.js` 中，Webpack module `12432` 导出了76个有意义的公开键。该模块转发到同包 module `87074` 的实际对象/函数绑定。

接口组包括：
- 卡牌和牌组数据类型：`CNewCard`、`CNewCardReadOnly`、`CNewCardSet`、`CNewCardSetReadOnly`、`CNewCardSetSortDef`、`CardPool`。
- 牌点/牌数常量：`CARD_LEVEL_2` 至 `CARD_LEVEL_A`、大小王、万能牌、`CARD_NUMBER_BIGJOKER`、`CARD_NUMBER_SMALLJOKER`、`MAX_CARDS_NUMBER`、`CARD_POOL_SIZE` 等。
- 牌型判断入口：`isBomb`、`isSuperBomb`、`isJoker`、`is2Joker`、`isShunZi`、`isLianDui`、`isPlane`。
- 规则/座位/玩法枚举：`enumCardRuleType`、`enumNewCardType`、`EPlayMethod`、`EHandSortType`、`eViewChair` 等。
- C++/Emscripten 容器包装：`js_vector`、`js_map`、`js_string`、`_Rb_tree_iterator`、`__normal_iterator` 等。

在 `ModuleCardAlgorithm` 的 module `26701` 中，已找到更上层公开接口：`CCardHelp`、`CCardHinter`、`CCardHinterBaoHuang`、`CCardHinterBigTwo`、`CCardHinterDespair`、`CCardHinterTiePai`、`CCardHinterWrapper`、`CCardTrust`、`CCardType`、`CCardTypeFactory`、`CCardsIntelligenceAuto`、`CCardsSecSelectedCheck`、`CPlayMethodRule`、`EAlgorithmTypeName`、`guandan`。

module `39650` 的函数体明确导入 module `87074`，并实现包括 `HaveKingBoom`、`RemoveKingAnd2`、`RemoveKingAndLevelCard`、`RemoveKingAndWildCard`、`RemoveBoom`、`RemoveBombCard` 等牌组处理方法。这些代码中的规则常量引用与 `ModuleCardAlgorithmBase` 导出的牌点/牌组接口一致，形成了明确的跨分包模块依赖链：

`ModuleCardAlgorithm/module 26701` → `module 39650` → `ModuleCardAlgorithmBase/module 87074`，另由 `module 12432` 导出可读的公共 API 名称。

这证明牌型提示和卡牌规则并非只能推断，原包中保存了可读的接口名和编译后算法代码。它仍不是完整的原始 C++ 源码；module `87074` 是打包后的 JS/WASM 绑定层。

## 3. 三个重复数字模块 ID 的状态
`17944`、`75564`、`81817` 都在 `Framework`、`GVoiceSDKWX`、`Bootstrap` 三张 chunk 表中出现。Stage187 发现三个候选定义的导出键集合分别相同，但实现 SHA-256 不同。因此仅凭导出键名/消费属性无法消歧；40条依赖仍需结合 `exports.ids` chunk 注册、运行时模块缓存和加载上下文确定。没有把它们强行指定给某一包。

## 4. 新增产物与入库状态
**已提交 GitHub 并回读验证：**
- `tools/wxapkg/analyze_nonplugin_exports.js`：可复现导出符号与静态导入属性映射分析。
- `analysis/stage187/DDZ_Stage187_Card_Algorithm_Public_API.csv`：76个牌型算法公开 API。
- `analysis/stage187/DDZ_Stage187_Export_Name_Frequency_Top120.csv`：完整120项导出键频次。
- `analysis/stage187/DDZ_Stage187_Machine_Summary.json`：机器可读指标、限制和歧义记录。
- `analysis/stage187/Stage187_阶段报告.md`：本阶段记录。

**在当前分析工作区生成、可由脚本重建，但尚未单独上传 GitHub：**
- `DDZ_Stage187_NonPlugin_Webpack_Export_Inventory.csv`（2,254个函数）。
- `DDZ_Stage187_NonPlugin_Webpack_Export_Bindings.csv`（6,610条导出绑定）。
- `DDZ_Stage187_NonPlugin_Webpack_Import_Symbol_Crosswalk.csv`（19,017行，约1.9MB）。

未上传的原因是避免将大体量、可完全重建的派生表拆成多次仓库写入；解析器和关键业务接口清单已入库。

## 5. 进度
| 子任务 | 进度 | 结果 |
|---|---:|---|
| 2,254 个函数 AST 解析 | 100% | 2,254/2,254，0错误 |
| Webpack 导出键提取 | 100% | 6,610条绑定 |
| 数字导入调用扫描 | 100% | 19,017次原始调用 |
| 牌型算法公开接口识别 | 100% | 76个 ModuleCardAlgorithmBase API及15个上层算法 API |
| 40条多候选依赖消歧 | 0% | 需 chunk 运行上下文 |
| 原始 C++/TypeScript 作者源码恢复 | 未完成 | 当前只获得绑定层/打包函数 |
| 微信运行时验收 | 0% | 未执行 |

**总体进度维持96%**（工程范围加权估算，不是运行时等价率、源码原貌还原率或最终交付完成率）。本阶段补齐了函数导出符号与牌型算法 API 入口，但仍需解决原始源码边界、WASM/native 算法实现以及运行时依赖。

## 6. 未完成事项
1. 解析 chunk 注册器 `exports.ids`、chunk 加载队列和 module cache，消歧三个重复 ID 的40条依赖。
2. 继续追踪 `CCardHinter*`、`CCardType*`、`CCardsIntelligenceAuto` 等接口如何被 `ModuleBaseDDZ`、`ModuleInGameBase`、`ModuleOutGame` 调用。
3. 分析 module `87074` 及 `ModuleCardAlgorithmBase` 中 Emscripten glue/WASM 文件，寻找原始 `.wasm`、函数导出和映射文件。
4. 恢复 `ModuleBaseDDZ` / `ModuleInGameBase` / `ModuleOutGame` 的关键业务 API、状态流与对局事件链。
5. 执行 Stage185 的70个 AppBrand 包补采以定位 MiniGameChat provider；该项仍待用户设备执行。
6. 梳理 app-config 中尚未取得的分包根目录和对应缓存包，避免把未取得误当成不存在。

## 7. 下一阶段
Stage188：重点围绕斗地主牌型算法接口建立调用方关系，提取 WASM 及 Emscripten 绑定边界，并继续追踪 chunk 加载上下文以消歧重复模块 ID。
