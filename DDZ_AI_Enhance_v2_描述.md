# DDZ AI Enhance v3 描述文件（分支 ai-enhance-4p-stage2）

> 本文件是 GitHub 仓库 `slabtile/qipai` 分支 `ai-enhance-4p-stage2` 的描述文件，记录 DDZ AI Enhance（LSPosed 模块）在微信 8.0.81 / wxapkg 485 上的 v2 真机注入修复及 Stage 3–8 托管出牌增强实现、进度和验证边界。生成日期：2027-01-02（UTC+8）。

## 0. 一句话概要

对 `slabtile/qipai` 分支 `ai-enhance-4p-stage1` 的 v2 工作（真机诊断修复 + Cocos 叫分改写 + 炸弹门槛策略）的完整归档分支：在 stage1 最新提交 `9f9c22e` 基础上，新增 `device_packages/`（微信小游戏 wxapkg 485 的 41 个原始分包与解包结果、wxapkg 483 的旧 ModuleInGameBase）与本描述文件。

## 1. 分支与提交

| 项 | 值 |
|---|---|
| 仓库 | `https://github.com/slabtile/qipai.git` |
| 新分支 | `ai-enhance-4p-stage2`（从 `ai-enhance-4p-stage1` @ `9f9c22e` 分出） |
| stage1 关键提交 | `9f9c22e Fix DDZ AI runtime hook and add device diagnostics`；此前 `52d39dc`（v1 基线） |
| 对应 Draft PR | `https://github.com/slabtile/qipai/pull/1`（保持 Draft，不合并） |
| 本分支新增 | `device_packages/`（约 50.9 MB、267 文件）+ `DDZ_AI_Enhance_v2_描述.md` |

## 2. 进度

| 项 | 状态 |
|---|---|
| 注入链路（Java→V8→JS prelude） | ✅ 真机验证通过（`prelude_injected`，appbrand1） |
| 485 Cocos 挂接（`GameGlobal.txHappy`） | ✅ 真机验证（`cocos_g_found` / `cocos_wph_wrapped` / `cocos_order_wrapped`） |
| 叫分改写（`order(false)` → 叫 1 分） | ✅ 真机验证（2027-01-02 10:05 首次 `false→6`，随后按用户口径改为最高 1 分） |
| 叫分门槛（炸弹规则） | ✅ 代码完成并真机记录到 1 次不达标保持不叫；需更多强牌样本 |
| 出牌阶段托管 AI 增强（Stage 3–8） | ✅ **真机已生效**：`Wkc` 覆盖（四人斗地主读 0）→ `T2c → w_() → mIc → cocosDecidePlay → fJ/HKj`；session 5–9 迭代修复（炸弹纪律/地主识别/大牌成本/pressure 保护等） |
| 专项工程范围加权进度 | **约 90%**（策略与链路已真机跑通；剩余为候选扩容与阈值校准；非胜率/强度/真机成功率） |

### 用户口径（2027-01-02 确定）

- 托管叫分**最高只叫 1 分**（`maxBidOrder=4`），不叫 2/3 分。
- 门槛：**持有 5 个炸弹**，或 **4 个炸弹且其中至少 1 个为多张炸（5/6/7/8 张同点）**；四王炸（2 小王+2 大王）计 1 个炸弹。
- 他人已叫 1 分或更高（`currentMaxOrder >= 4`）→ 直接放弃。
- 随机发牌模型下该门槛触发率约 `0.065%`（详见 `analysis/ai_enhance_4p/AI_Bid_Heuristic_Calibration.json` 的 `bomb_rule_trigger_rate`）。
- Stage 3–8 在原版 `mIc` 输出之后增加有限策略修正；保留原版牌型生成与发送链路，详细设计见 `docs/AI_PLAY_STRATEGY_STAGE3_8.md`。

## 3. 实现方式

### 3.1 Java 入口（`android/src/ddz/aienhance/DDZAIEnhanceEntry.java`）

- 遍历微信类加载器定位 `com.eclipsesource.mmv8.V8`：`lpparam.classLoader`（PathClassLoader）→ context → **Activity.onCreate / Instrumentation.callApplicationOnCreate 回退**（小游戏实际跑在 appbrand1 Activity 的 `DelegateLastClassLoader` 加载的第二份 V8 上）。
- Hook `V8.r(java.util.ArrayList, java.lang.String, ExecuteDetails)`；逐候选打印签名。
- 每个 V8 实例在**首个脚本批次**（或命中 `ModuleInGameBase` 目标批次时）通过 7 参 `V8.t(String, String, int, String, String, int, ExecuteDetails)` 注入 JS prelude 一次；失败可重试（`WeakReference` 身份列表，禁止对 V8 调 `hashCode`——会触发原生 `_identityHash` SIGSEGV）。
- 分级日志：`[DDZAI][BOOT|V8|BATCH|INJECT]`。

### 3.2 JS prelude（`src/bid_evaluator.js`、`src/play_evaluator.js`、`src/play_search.js`、`src/runtime_hook.js`，由 `tools/build_module.py` 生成 `src/ai_prelude.js` / `AIEnhancePrelude.java`）

- 阶段状态机 + 状态文件 `DDZ_AI_Enhance_Status.json`（`stageHistory`、`cocos.*`）；存储就绪重试；配置损坏回退默认。
- Cocos 挂接（wxapkg 485 的 `GameGlobal.txHappy`）：
  - 记录 `g.S.Fh.WPh`（叫分发送，`CGa`）、`g.S.Fh.Ihg`（托管请求，`Jc`）、`g.S.Jb.CT`（托管状态）——仅观察；
  - 包装 `g.S.qa.Ja().order`（并包 `qa.Ja` 以覆盖每局新逻辑对象 `g.Hy`）：参数为 `false`/`0`（托管"不叫"）、`trustType ∈ {1,9}`、`g.pG().Jh === 7`、4 人局时，用 `g.OH.instance.xg(0)`（回退 `g.S.Xb.xg(0)`）读 25 张手牌 → `Number()` 映射 `1=A,2=2,3..13=3..K,14=小王,15=大王`（`NumberToLevel` 1..13/14/15）→ 调用评分器 → 达标时把 `false` 改为 `4`（叫 1 分），走原 `order(4)` 链路（`WPh(4)` + `DX(0,4)`，与手动点"1 分"等价）。
- 旧 Unity runtime 路径（module 58597 `ReqOrder`）保留，同样走新评分规则。
- 每次叫分决策写 `DDZ_AI_Enhance_Log.json`（`phase=cocos_order`）；新增出牌记录 `phase=cocos_play`，包括阵营、地主剩余张数、候选数、搜索节点、采样风险和最终选择。

### 3.3 构建与测试

- 构建：Windows 11 + Git Bash、JDK 21（`-source 8 -target 8`，本机无 JDK17）、Android SDK Platform 35、Build Tools 36.0.0、官方 Xposed API `de.robv.android.xposed:api:82`（SHA-256 `f48c635f…`）、`bash android/build.sh` → `build/DDZ_AI_Enhance.apk`。
- 测试：保留 `tests/test_bid_evaluator.js`、`tests/test_runtime_hook.js` 和 Java 假 V8 测试；新增 `tests/test_play_evaluator.js`、`tests/test_play_search.js`、`tests/test_play_hook.js`、`tests/test_play_stress.js`。CI 固定测试 500 手牌并校验搜索节点预算。
- CI：`.github/workflows/ai-enhance-4p.yml` 同时监听 `ai-enhance-4p-stage1` 与 `ai-enhance-4p-stage2`，先生成注入源码，再运行 JS/Java 回归测试。

## 4. 项目源码结构（分支根目录）

| 路径 | 说明 |
|---|---|
| `android/` | LSPosed 模块源码（`DDZAIEnhanceEntry.java`、生成的 `AIEnhancePrelude.java`、AndroidManifest、build.sh） |
| `src/` | `bid_evaluator.js`（叫分及运行参数）、`play_evaluator.js`（出牌评估）、`play_search.js`（有界搜索）、`runtime_hook.js`（运行时挂接）、`ai_prelude.js`（生成物） |
| `tests/` | JS 测试、Java 假 V8 功能测试（`java_test/`）、Xposed/Android stub（`java_stubs/`） |
| `tools/` | `build_module.py`、`finalize.py`、`calibrate_bid_thresholds.py`、`wxapkg/extract_wxapkg.py` 等 |
| `docs/` | `INSTALLATION.md`、`DEVICE_DIAGNOSTICS.md`、`ORIGINAL_AI_ANALYSIS.md` 等 |
| `analysis/ai_enhance_4p/` | 进度报告、校准 JSON、源索引、`DEVICE_VALIDATION_REPORT.md` |
| `device_packages/` | **本分支新增**：wxapkg 485 全部分包与解包、wxapkg 483 ModuleInGameBase、清单与 sha256 |
| `mini_game/` `recovery_stages/` `analysis/stage*` | v1 之前的历史还原资料（已有） |
| `*.zip` `*.bin` `*.bundle` | 历史原始资源包（已有） |

## 5. 小程序分包代码（device_packages/）

### 5.1 统计

- `wxapkg485/`：41 个原始分包，合计 20,995,990 字节；来源微信 8.0.81 / Android 13 设备 `appbrand/pkg/general/*_485.wxapkg`。
- `wxapkg485_extracted/`：221 个成员（20.01 MB；45 个 .js 共 14.81 MB）；解包 0 错误（`tools/wxapkg/extract_wxapkg.py`）。
- `wxapkg483_module_ingamebase/`：`_-1565087784_483.wxapkg`（4,431,155 字节）+ `extracted/game.js`（`/src/Unity/ModuleInGameBase/game.js`，4,431,090 字节，sha256 `a7bcc564…`）——旧 Unity 四人斗地主模块，含 `ReqOrder`；485 未加载该分包。
- 清单：`wxapkg485_manifest.json`（221 条 `package/member/offset/size/sha256/output`）、`wxapkg485_sha256.csv`（41 条）、`wxapkg483_module_ingamebase/manifest.json`。

### 5.2 wxapkg 485 分包清单（41 个，按大小降序）

| 分包 | 成员数 | 字节 | 主 JS 成员 |
|---|---:|---:|---|
| `_-2091833040_485.wxapkg` | 90 | 3,701,021 | `/game.js (+89)` |
| `_468376753_485.wxapkg` | 90 | 2,779,841 | `/game.js (+89)` |
| `_63611552_485.wxapkg` | 3 | 2,775,631 | `/wasmcode/game.js (+2)` |
| `_400978107_485.wxapkg` | 1 | 2,523,706 | `/src/Common/game.js` |
| `_53256342_485.wxapkg` | 1 | 1,515,729 | `/src/MainCocos/game.js` |
| `_1252569603_485.wxapkg` | 1 | 1,200,868 | `/src/GameBase/game.js` |
| `_-885060785_485.wxapkg` | 1 | 1,175,166 | `/framework/game.js` |
| `_-1621635973_485.wxapkg` | 1 | 820,027 | `/src/GameSvr/game.js` |
| `_466078532_485.wxapkg` | 1 | 818,132 | `/src/OutGameUI/game.js` |
| `_-620758693_485.wxapkg` | 1 | 386,481 | `/src/InGameUI/game.js` |
| `_-1149524376_485.wxapkg` | 1 | 309,369 | `/src/Friend/game.js` |
| `_2030090215_485.wxapkg` | 1 | 205,227 | `/src/XunBao/game.js` |
| `_-1658550005_485.wxapkg` | 1 | 152,874 | `/src/SelectTabPlay/game.js` |
| `_770383065_485.wxapkg` | 1 | 148,295 | `/src/Merged_Bag_BackFlow/game.js` |
| `_-1660037836_485.wxapkg` | 1 | 147,561 | `/src/Merged_HeroCardSkinLink_GuideToAppLogin_SwapThreeCard_ThreeVSThree/game.js` |
| `_18039217_485.wxapkg` | 1 | 144,587 | `/src/Merged_HongBaoShare_WSKActivity_CollapseEntry/game.js` |
| `_-1387136830_485.wxapkg` | 1 | 138,650 | `/src/GuanDan/game.js` |
| `_852740682_485.wxapkg` | 1 | 134,873 | `/src/ShopPanel2024/game.js` |
| `_1934498235_485.wxapkg` | 1 | 128,989 | `/src/Merged_LuckyGoldenEgg_MouthlyCard_SelfSelectCard/game.js` |
| `_532140684_485.wxapkg` | 1 | 128,512 | `/src/Merged_CPTrophy_BattlePass2026/game.js` |
| `_1295955085_485.wxapkg` | 1 | 124,532 | `/src/Merged_Welfare_EndlessGift_Turnplate_Precious/game.js` |
| `_1588684660_485.wxapkg` | 1 | 121,305 | `/src/Merged_ReloginBP_ZhenPinMiBao_MysteryShop_SelectCollectionScene_DailySign/game.js` |
| `_-1386571365_485.wxapkg` | 1 | 118,139 | `/src/Merged_HongZhongMaJiang_GDY/game.js` |
| `_-1117166294_485.wxapkg` | 1 | 114,422 | `/src/NewbieAndBackflow/game.js` |
| `_1234607540_485.wxapkg` | 1 | 112,600 | `/src/BundledConfig/game.js` |
| `_-631371710_485.wxapkg` | 1 | 110,840 | `/src/SNSFriend/game.js` |
| `_1929568161_485.wxapkg` | 1 | 110,141 | `/src/Merged_DDZChallengeAct_PersonalInfo/game.js` |
| `_119153555_485.wxapkg` | 1 | 106,469 | `/src/Merged_BeanBank_OneYuanGift_DaLiCardAct_HappyOrchard_Setting/game.js` |
| `_-1186569014_485.wxapkg` | 1 | 103,695 | `/src/ShopPanel/game.js` |
| `_2041422022_485.wxapkg` | 1 | 89,535 | `/src/Merged_NewPlayTraining_SocialTeam_GameCircle_DailySharing_PersonalInteractive/game.js` |
| `_996840725_485.wxapkg` | 1 | 81,991 | `/src/DreamGold/game.js` |
| `_-596235304_485.wxapkg` | 1 | 80,421 | `/src/ShareOp/game.js` |
| `_-1008183479_485.wxapkg` | 1 | 79,042 | `/src/BuyBeans/game.js` |
| `_1794491785_485.wxapkg` | 1 | 71,670 | `/src/Merged_ScreenShotShare_DailyGift_WishingWell_AdTreasure_FirstRecharge/game.js` |
| `_-1754023504_485.wxapkg` | 1 | 54,984 | `/UnityBundleInfo.js` |
| `_-1755822441_485.wxapkg` | 1 | 54,492 | `/src/Merged_CertainlyWinLottery_Feedback_LuckyCharm_CustomVideoAd_Bankrupt/game.js` |
| `_1008350868_485.wxapkg` | 1 | 39,998 | `/src/Merged_PlayModelRule_GamePromotionActivity_GuideAHP_FourLandlord_RedeemPrizes/game.js` |
| `_1107759958_485.wxapkg` | 1 | 31,025 | `/src/Merged_Theme_CooperationActivities_XunDengJianLi_AdAutoTransformToShare_ShakeCoupon/game.js` |
| `_-278508434_485.wxapkg` | 1 | 20,411 | `/src/Merged_PrivacyCompliance_BombCard_SelectTeamMode_IncreaseGet_DouXian/game.js` |
| `_185967705_485.wxapkg` | 1 | 16,544 | `/src/Merged_LianZha_ThreeKingdom_GuideDownList_DailyBeans_GoodReputation/game.js` |
| `_-1938730031_485.wxapkg` | 1 | 2,417 | `/src/Merged_Mahjong8Act_GameDesk_RunFast_BeginnerGuide_TwoVTwo/game.js` |

### 5.3 关键文件导读（与模块相关）

| 分包 | 文件 | 内容 |
|---|---|---|
| `_400978107_485` | `/src/Common/game.js` | 485 四人斗地主+托管核心：`g.e3c.order()`、`g.S2c`（托管控制器 `local req trust`/`trustType`）、`g.T2c`（`playerOpDefault timer`/`trustGive()`→`w_()`→`mIc`）、叫分 UI（`tCk/Nsf/ACk/BCk/CCk/DCk`→`le.order(1/0/3/4/5/6)`）、牌集类 `g.Wo`（`Size()/la(i)`） |
| `_-620758693_485` | `/src/InGameUI/game.js` | 网络请求：`WPh(a)`（叫分 `CGa`）、`Ihg(a)`（托管 `Jc`）、`l5e`、`Pg` 等；`g.S.Fh` 绑定类 |
| `_1252569603_485` | `/src/GameBase/game.js` | 引擎/状态：`g.Hy`（每局逻辑实例）、`g.S.qa` 代理、`g.S.Jb`（`Uh().dD` trustType、`YQh()` 最高叫分）、`g.S.Xb`（`zx()`、`te()`、`Mh()`、`DX/Kca`）、`NumberToLevel` |
| `_468376753_485` / `_-2091833040_485` | `/game.js`（主包） | 启动、`launcher.loadModule`/`require`、内嵌 `src/Unity/runtime.js`、`Bootstrap.js`、`ModuleJSAppRoot.js`、app-config（140 个 subPackages） |
| `_-1621635973_485` | `/src/GameSvr/game.js` | 服务端消息与房间逻辑 |
| `_63611552_485` | `/wasmcode/*`（br+js） | Unity WebGL wasm 块 |
| `_-885060785_485` | `/framework/game.js` | Unity framework |
| `_53256342_485` | `/src/MainCocos/game.js` | Cocos 主入口 |
| `_-1754023504_485` | `/UnityBundleInfo.js` | `GameGlobal.unityResInfo` 资源索引 |

### 5.4 关键 485 Cocos 逆向要点（摘要）

- 叫分链路：`g.S.qa.Ja().order(a)` → `g.S.Fh.WPh(a)`（`CGa: typeof a==="boolean" ? (a?1:0) : a`）→ `g.S.Xb.DX(0,a)`；`order(3/4/5/6)`=手动 1/2/3 分与不叫，`order(false)`/`order(0)`=托管不叫（`T2c`→`kM[9]=Nsf`→`order(!1)`）。
- `YQh()`=全场 `kxa` 最大（3=未叫，4/5/6=1/2/3 分）；trustType 1=ClientTrust、9=叫牌期本地托管、4=服务端托管。
- `g.pG().Jh`=PlayingMethod（4 人斗地主=7，由 `g.n3c.initData(){g.lH(7)}` 设置）；`g.S.Xb.te()`=人数（4）。
- 手牌：`g.OH.instance.xg(0)`（`g.Wo` 牌集）；`Number()`：1=A、2=2、3..13=3..K、14=小王、15=大王。
- 两处 V8 类（PathClassLoader 与 DelegateLastClassLoader）；`V8.r` 批次不含 `src/Unity/Module*`（485 不加载 Unity 子包，`rt.m` 为空，旧 module 58597 不存在）。

## 6. 真机验证摘要（2027-01-01 ~ 01-02，Redmi 23049RAD8C / Android 13 / LSPosed v2.2.1）

- 修复 3 层 v1 根因：DelegateLastClassLoader 的第二份 V8；485 无 ModuleInGameBase 批次；`WeakHashMap` 对 V8 哈希致 `_identityHash` SIGSEGV。
- `prelude_injected` 成功；`cocos_g_found → cocos_wph_wrapped → cocos_order_wrapped`；`order(false)` 决策 3 次命中托管过滤（trust=1、PlayingMethod=7、players=4）。
- 2027-01-02 10:05 首次改写：`score=27.75 → finalOrder=6（3分）`；用户随后要求"最高 1 分 + 炸弹门槛"。
- 10:51：新门槛下 `totalBombCount=2 → below_bid_threshold`，保持不叫（且 `currentMaxOrder=4` 已有人叫分 → 放弃）。
- Stage 3–8 已针对原版 `mIc` 的队友保守分支增加一手走完优先和队友保护修正；这一版尚无真实设备出牌样本，不能据此声称实战胜率提升。

## 7. 校验

- `wxapkg485_sha256.csv`（41 个 wxapkg 的 sha256）
- `wxapkg485_manifest.json`（221 个成员 sha256）
- `wxapkg483_module_ingamebase/manifest.json`（wxapkg sha256 `c6182cb0…`，game.js sha256 `a7bcc564…`）

## 8. 已知限制与待办

1. Stage 3–8 已在真机生效（s5–s9）；剩余问题见第 13 节（候选池偏窄、nYb 扩容未生效、阈值校准等）。
2. 叫分炸弹门槛（约 0.065% 随机发牌触发）仍需更多真实强牌样本验证。
3. 手动叫牌 / 非目标玩法对照的正式样本未收集。
4. 真机完整 logcat 与状态文件仅保留在本地 `F:\下载\DDZ\运行\DDZ_AI_Enhance_v2_diag\`，未上传。


## 9. Stage 3–8 托管出牌增强（2027-01-02）

### 9.1 真实运行路径

新策略只包装 485 Cocos 的原生托管路径：`T2c` 触发 `w_()` → 原版 `Otc.mIc(first, output)` → 新策略在原生结果上做修正 → 原版 `fJ(output)`。原版网络发送、校验和状态同步不替换。

新层以 `g.MH` / `g.Ltc` 生成候选，以 `g.sA` / `g.Jtc` 做原生合法性判断，选中后再次校验。若新层不能获取手牌/桌面状态、候选生成出错或重验证失败，则保留原版 `mIc` 输出。

### 9.2 Stage 3–8 实现清单

| 阶段 | 内容 | 代码/测试 |
|---|---|---|
| Stage 3 | 能合法压过当前牌且一手出完时优先走完 | `src/play_evaluator.js` / `tests/test_play_hook.js` |
| Stage 4 | 地主/农民阵营识别、保护队友、地主或农民即将走完时紧急拦截 | `cocosDecidePlay` |
| Stage 5 | 对炸弹、长炸、对子、三张、顺子、连对的手牌结构与拆牌代价评分 | `scoreHandShape` / `scoreCandidate` |
| Stage 6 | 根据未见牌池做确定性有限采样，估计简单牌型和炸弹被压风险 | `estimateSampledThreat` |
| Stage 7 | 同手牌分解 beam search，深度/宽度/节点数均有硬上限 | `src/play_search.js` |
| Stage 8 | 固定局面、Hook 集成、确定性压力测试和 CI | `tests/test_play_*.js` |

默认参数：采样 24 次/候选、搜索深度 2、宽度 8、节点预算 120、搜索首选候选上限 10；均可在 `DDZ_AI_Enhance_Config.json` 中关闭或调整。

### 9.3 当前验证边界

GitHub Actions 需要运行新增 JS 测试、500 手牌确定性压力测试和 Java 假 V8 编译/回归；只有 CI 成功后才会生成更新后的源码索引和进度报告。该自动化测试仍不能代替真实设备牌局。Stage 3–8 的真实设备挂接、日志、运行时负载和胜率对照状态均标记为待验收。


## 10. Stage 3–8 真机测试结果（2027-01-02，session 1–4）

本轮日志已上传：`analysis/ai_enhance_4p/device_logs/2027-01-02_stage3_8_session/`
（`DDZ_AI_Enhance_Status.json`、`DDZ_AI_Enhance_Log.json`、`DDZ_AI_Enhance_Config.json`、`ddzai_logcat_excerpt.txt`、`README.md`）。

| 项 | 结果 |
|---|---|
| Java 注入 / Cocos 挂接（`prelude_injected`、`cocos_order_wrapped`、`cocos_play_hooked`、`mIcWrapped=true` 等） | ✅ 正常 |
| 叫分改写 | ✅ 正常（13:16:53 `score=28.4 → order=4`，炸弹门槛满足叫 1 分） |
| Stage 3–8 出牌决策 `playDecisions` | ❌ **0 条**（策略层从未被调用） |
| 客户端出牌请求 `g.S.Fh.HKj`（`diag.hkjCalls`） | ❌ 从未调用 |

### 10.1 diag 实测（session 3/4）

```
wkc=1   (服务器 setEnableClientTrustAI → g.S.Gaa.Wkc)
pd=13   (四人斗地主；pd∈{7,200} 才是 lG()，pd=13/105 是四人斗地主 → lG()=false)
dD∈{1,9}（本地 ClientTrust）；wCalls=0；mIcCalls=0；playDecisions=0
rSaCalls=38 → 调用栈来自 UI：g.xL.pO → g.xL.yn → g.ov.MM → m3c.byb（onGiveOp 查询，非 T2c 托管分支）
hkjCalls=null（g.S.Fh.HKj 未调用）；hBrCalls/hfJCalls 未调用
```

### 10.2 结论

- 485 `T2c.yn` 本地托管分支：`dD∈{1,9}` → 100ms 后 `Wkc || lG() || v_c()`；**`Wkc=1` → `q.stop()`（停倒计时）且不调用 `w_()`**。
- 因此 485 四人斗地主的托管出牌**不走客户端 `w_()`/`mIc()`**，客户端也未发出任何出牌请求 —— **出牌由服务端托管 AI 执行**。
- v3 Stage 3–8 策略层包在 `w_()`/`mIc()` 上，真机上**没有获得任何决策机会**；用户体感"托管不如原版"实际是在比较**服务端原版托管 AI**，不是 v3 策略输出。
- 上一轮"显示托管却不出牌、重开托管恢复"与 `q.stop()` 停表 + `w_()` 不执行一致（原版 485 状态机行为，非 v3 策略错误）。
- **Stage 3–8 真机验收：未通过（阻塞于挂接点）**。下一步需研究 `Wkc=1` 路径下客户端是否有其它本地托管出牌入口；若该版托管完全由服务端执行，则客户端 hook 无法影响出牌。


## 11. AI 托管实现方法（真机生效版）

### 11.1 注入与挂接链路

- Java `DDZAIEnhanceEntry`：所有微信类加载器（lpparam/context/Activity/Instrumentation 回退）定位 `com.eclipsesource.mmv8.V8`，Hook `V8.r(ArrayList,String,ExecuteDetails)`；每个 V8 实例首个脚本批次用 7 参 `V8.t(...)` 注入 JS prelude（10–12 段 8000 字符 Java 字符串常量，避免常量池超限；V8 实例用 WeakReference 身份列表跟踪，禁止调 `hashCode`）。
- JS prelude = `bid_evaluator.js` + `play_evaluator.js` + `play_search.js` + `runtime_hook.js`（`tools/build_module.py` 拼接生成 `src/ai_prelude.js` 与 `AIEnhancePrelude.java`）。
- 485 Cocos 挂接（`GameGlobal.txHappy`）：
  - 观察记录：`g.S.Fh.WPh`（叫分发送）、`g.S.Fh.Ihg`（托管开关）、`g.S.Jb.CT`（trust 状态）、`g.S.Fh.HKj`（4p 出牌请求）；
  - **叫分**：包装 `g.S.qa.Ja().order` —— 托管"不叫"（`false`/`0`）时评估，满足炸弹门槛改叫 1 分（`maxBidOrder=4`：5 炸 或 4 炸含 5–8 张长炸，四王炸计 1 炸；他人已叫 ≥1 分 → 放弃）；
  - **出牌**：包装 `g.S.qa.Ja().w_`（进入托管出牌时激活上下文）+ `Otc.prototype.mIc`（原版选牌后由 `cocosDecidePlay` 评估/改写 `output`）→ 原版 `fJ` 校验并发送。

### 11.2 Wkc 覆盖 —— 让客户端托管 AI 真正被调用

- 485 服务器下发 `setEnableClientTrustAI` → `g.S.Gaa.Wkc=1`；`T2c.yn` 在 `dD∈{1,9}` 时 100ms 后判断 `Wkc || lG() || v_c()`：`Wkc=1` 走 `q.stop()`（停倒计时）且**不调 `w_()`**，出牌实际由服务端托管（客户端零 `HKj` 请求）。
- 修复：`forceClientTrustGive=true`（默认）时把 `g.S.Gaa.Wkc` 重定义为访问器 —— `g.Ff.getInstance().pd(g.tu)` 为 **13/105（四人斗地主）** 时读为 0，其它模式返回真值；`T2c` 于是重新调用 `w_()` → 原版 `mIc` → 策略层 → `fJ` → `HKj`。
- 实测：`cocos.diag.wkcForceHits≈500`，`wCalls = mIcCalls = hkjCalls = playDecisions`（每局 5–18 次）。

### 11.3 决策上下文（每手）

- 手牌：`g.OH.instance.xg(0)`（`g.Wo` 牌集；`la(i).Number()` → 1=A、2=2、3..13=3..K、14=小王、15=大王）。
- 桌面：`proxy.a4()`（需压的牌）、`proxy.h6e()`（最后出牌座位）、`proxy.zw`（出牌历史，含 `Xi/Gh`）。
- 角色/残局：地主座位优先读 `g.S.Xb.Dw`（回退 `YQh()/kxa` 反推）；`remainingBySeat`（`xg`/`GB` + 108 张一致性校验 + `zw` 按座位兜底）；`enemyRemaining`（农民只看地主；地主看 3 农民的最小）；`teammateRemaining`；`urgent`（敌 ≤2）、`pressure`（敌 ≤5）。
- 记牌/猜牌：未见牌池 `unseen` = 108 − 手牌 − 出牌历史；按敌方座位数 `opponentSizes` 做确定性采样（24 次/候选，上限 64）得每候选 `risk`。

## 12. AI 出牌逻辑

1. 前置校验：`trust∈{1,9}`、`PlayingMethod 7`、4 人、手牌解码一致（否则回退原版）。
2. 候选池：原生 `g.MH`（首出）/`g.Ltc`（跟牌）提示列表 + `g.MH({bxa,wG,nYb:true})` 全量尝试（跟牌用 `g.Jtc` 过滤）；`g.sA` 校验；与 `mIc` 原结果合并去重，上限 160。
3. 风险评估：`estimateSampledThreat`（未见牌池按敌方座位抽样，计算被压概率）。
4. 有限搜索：`DDZAIPlaySearch.rankCandidates`（beam 同手牌分解，depth 2 / width 8 / nodes ≤120 / firstMoves 10）。
5. `choosePlay` 决策顺序：
   - `immediate_finish`：能一手出完 → 必胜优先；
   - `protect_teammate`：上家是队友且非 urgent，且（非 pressure 或队友剩 ≤2 张）→ 过牌；
   - **炸弹纪律**：非（urgent/pressure/目标为炸弹）时过滤所有炸弹；只剩炸弹 → 过牌 `bomb_saved`；
   - 打分：`shape(出后手牌结构) + splitPenalty(拆牌代价) + resource(大牌/王/炸资源) + risk×riskWeight − sizeReward`；
     - 资源权重：K0.32 / A0.45 / 2 0.85 / 小王1.7 / 大王2.2；炸 9.5 / 长炸 12 / 四王炸 16；urgent ×0.28 / pressure ×0.6；
     - riskWeight：urgent 2.4 / pressure 1.4 / follow 1.25 / lead 0.55；
     - `scoreHandShape`：预计手数×10 + 散牌脆弱度 + 炸弹小加成 − 顺子/连对/飞机潜力。
   - 取 `score+searchScore` 最小；再次 `g.sA/g.Jtc` 校验 → `output.Clear(); output.cb(chosen.native)` → 原版 `fJ` 继续发送。
6. 异常/无候选 → 保留原版 `mIc` 输出（安全回退）。

## 13. 存在问题与后续优化

1. **候选池仍偏窄**：`g.MH` 默认仅返回提示组（1–9 个）；`nYb:true` 未能扩容（s9 `rawCandidateCount == candidateCount`）→ 需继续逆向原生枚举器或自建牌型生成。
2. `no_native_candidates` 回退原版（多为要不起，如长炸/炸弹；已记录 `lastGiveStrength` 便于核对）。
3. 评分/资源/风险权重为启发式，缺大量真机样本校准；尚无"原版 vs 增强"同等样本对照统计（胜负、误压队友、拆炸弹率等）。
4. 威胁采样为简化均匀采样，不含对手行为推断。
5. `protect_teammate` 只按"上家是队友"判断，未实现顶牌抬门槛等高级配合。
6. 搜索规模小（depth 2 / width 8 / nodes 120），仅对首选候选展开。
7. 依赖 485 运行时字段（`Dw`、`zw`、`mIc`/`w_` 等），微信/小游戏更新后需重新适配。

## 14. AI 生效后的真机对局日志（session 5–9）

- 目录：`analysis/ai_enhance_4p/device_logs/2027-01-02_ai_play_sessions/`（s5–s9 的 Status/Log JSON + README）。
- 修复轨迹：s5 炸弹纪律/余牌读取 → s6 地主识别（`Dw`）/未知地主不保护 → s7 大牌成本 → s8 pressure 停保护 + `nYb` 尝试 → s9 队友将赢仍保护（本轮）。


## 15. Stage 9：候选生成与运行时状态校验（2027-01-02）

### 新增源码
- `src/pattern_generator.js`：合并原版 mIc 结果、`g.MH`、`g.Ltc` 与原生 `g.JG().Nuh(target, hand, out)` 牌型枚举结果；按牌面多重集去重，记录来源和生成指标。
- `src/runtime_state.js`：校验双副牌的每点数张数、未见牌数量和 108 张总量；校验四座位剩余牌数与已出牌历史的总量守恒。
- `tools/build_module.py`：将以上两个模块打入 `src/ai_prelude.js` 和生成 Java Prelude。
- 新增 `tests/test_runtime_state.js`、`tests/test_pattern_generator.js`；更新 Cocos hook fixture 以模拟 Nuh 原生枚举接口和双副牌真实数量。

### Stage 9 决策路径
1. 调用原生 `JG.Nuh` 获取模式枚举结果，再合并 MH/Ltc 与 mIc 原结果。
2. 通过 `g.sA` 和 `g.Jtc` 二次验证，非法候选不进入评分和搜索。
3. 以候选牌面签名去重，保留每个来源；默认最多 512 个候选，并记录候选生成耗时、来源、去重和截断信息。
4. 依据 `xg()/GB()` 与历史出牌牌数验证剩余牌守恒。仅一个座位未知时才尝试用 108 张剩余数推导；多个未知或矛盾时不猜测。
5. 未见牌池严格扣牌；任何非法牌号、点数超量或历史牌解码不完整，都禁止把该采样结果用于风险评分。
6. 当余牌状态无效时，不用错误的地主紧急值和队友剩余张数触发保护/拦截策略；保留原生决策及可独立验证的局部策略。

### Stage 9 验证边界
- CI 增加 `runtime_state` 与 `pattern_generator` 单元测试，并更新 Cocos mock。
- 原生 Nuh 的真实行为依赖 wxapkg 485 运行时，mock 测试只验证接口调用、候选合并和安全约束；必须在手机上检查真实调用、结果覆盖、候选生成时间和是否发生截断。
- Stage 9 代码推送后，仍需等待 Actions 结果和 Redmi 真机新构建验证。当前不能根据候选数增加就推断胜率提升。


## 16. Stage 10：四人规则误选修复（2027-01-02）

三场真机日志定位到四人模式候选没有严格遵循原生 `eRule4P` 注册表。最终选择记录中有 5 次三带单/带单连续三张类（CardType 7），1 次双王炸（CardType 25）；候选预览中还有四带单/对子（CardType 13/14）。

已在 `src/play_evaluator.js`、`src/runtime_hook.js` 增加白名单 `1,2,3,4,5,6,8,10,15,26,28`，并在候选、搜索 catalog、写回 output 三处执行规则检查。允许三带对子、飞机带对子及注册的四王炸；不允许三带单、双王炸、三王炸、炸弹带牌。无合法跟牌候选时清空非法输出，避免无效选牌动画。

## 17. Stage 11：庄家未知时禁止推断敌方威胁（2027-01-02）

庄家座位未知时，不再以其他座位最小余牌数判定敌方 urgent/pressure，也不运行按敌方座位抽样的风险预测；新增 `landlordRoleKnown`、`opponentSeatCount`、`riskSamplingUsed` 诊断字段和回归测试。

Stage 10/11 GitHub Actions #59/#60 均通过。新版本仍需安装到目标手机复测；自动化测试通过不等于真机验收完成。
