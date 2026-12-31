# Stage237 阶段报告：默认构造器（default-shape ctor）全量还原 —— 96 ctor / 544 默认字段与三层交叉校验

## 0. 阶段范围与约束

**目标**：承接 Stage233（`$a` normalizer 104 字段映射 + 24 helper，含 `default_ctor` 列）、Stage234/235（`Ma` 解码器及其 helper）、Stage236（模块 72595），本阶段：
1. 汇总 Stage233 两张表引用的**默认构造器（default-shape ctor）名称全集**：union **100**（80 个 `$a` inline 默认 + 20 个 normalizer helper 默认，0 重叠）；其中 4 个（`Wt`/`An`/`N`/`Zn`）已在 Stage233 切片 → 本阶段新增 **96 个 ctor 切片（10,446B）**；
2. 解析每个 ctor 的对象字面量默认值，得 **544 个默认字段**（`Stage237_Ctor_Fields.csv`）；
3. 三层交叉校验：`$a` inline normalizer 赋值字段（80/80 + 3 literal）、`Ma` 顶层解码器默认 ctor（104/104）、normalizer helper ctor（20/24 + 4 literal）；
4. 处理 Windows 大小写不敏感重名（17 组、34 个 ctor 加 `_up`/`_lo` 后缀）。

**本阶段执行边界**：
- 仅读取本地已解包的 47 个 482 包副本（`scratch/stage223_p1/extracted`）、Stage224 slice/brace helper、Stage233 两张 normalizer 表、Stage234 正则/区间（只读基线）。
- **未连接手机、未部署 LSPosed、未修改任何 wxapkg / `.zstd` / 缓存 / SELinux**；未改动 Stage220–236 原始资料与产物。
- 还原文件为**未美化原始 minified JS 精确切片**（偏移 + SHA-256 全量记录）；表为静态派生分析产物。交叉校验为静态文本解析，未在运行时观测。

## 1. 还原方法与产物

- **ctor 名称全集**：`Stage233_Normalizer_Field_Map.csv` 中 `form=inline` 且 `default_ctor≠{literal}` 的 80 个不同 ctor；`Stage233_Normalizer_Helpers.csv` 中 `default_ctor≠{literal}` 的 20 个不同 ctor（19 个 helper 形式 + `Ct`→`K`）；两组交集为空。
  `Wt`/`An`/`N`/`Zn`（对象字面量默认构造器，已在 Stage233 作为 `*Default_*` helper 切片）在 80 个 inline ctor 之中；排除后待切片 **96** 个（76 inline + 20 helper）。
- **定位与校验**：模块 65333 内 `function <name>(` 唯一定位 + `match_brace` 取体；正则 `^function <name>\(\)\{return\{(.*)\}\}$` 断言其为纯默认 ctor（无参数、无 Reader/Writer）；
  顶层逗号切分对象字面量得到 `(field, default)` 列表，`default ∈ {0, new Uint8Array(0), BigInt(0), void 0, [], ""}`，否则报错。
- **文件命名（Windows 大小写冲突）**：`Xe`/`xe`、`X`/`x`、`k`/`K`、`Pt`/`pt` 等 17 组（34 个名称）仅大小写不同；这些 ctor 文件名追加 `_up`（首字母大写）/`_lo`（首字母小写）后缀，其余 62 个保持 `65333_Ctor_<name>.function.js`。
- **三层交叉校验**：
  1. `$a` inline：表达式 `(<tmp>=Pe.F,(<obj>=<ctor>()).<F1>=…)` → 取 `<obj>.<F>=` 序列（含 ctor 调用后紧接的 `<F1>`）与 ctor 字段顺序逐一比对（80/80 相等）；3 个 `{literal}` 字段（`LogoutPlayerInfo {Uin:0}`、`OBMatchInfo {Flag:0}`、`RtiEventScope {Scope:0}`）字面量键 == 赋值字段；
  2. `Ma` 顶层解码器：`OUTER_RE` 遍历 104 外层字段：inline 解码体取 `St=<ctor>();for(` 或 `St={…};for(`（literal），helper 解码字段取 Stage234 decoder helper 体 `,<v>=<ctor>();for(`；与 normalizer 侧 ctor 比对 **104/104**；
  3. normalizer helper：19 个 helper 形式 + `Ct` 的 ctor 字段 == `normalized_fields`（20/20）；`Wt/An/N/Zn` 为字面量 helper（4，n/a）。
- **校验**：96 切片 `node --check` 通过；两次重跑字节一致；96 个文件名在大小写不敏感文件系统下互异；交叉表全 yes。

| 类别 | 文件数 | 字节数 | 说明 |
|---|---:|---:|---|
| default_ctor | 96 | 10,446 | 纯 `function X(){return{...}}`，全部为模块 65333 内唯一定义 |
| **合计** | **96** | **10,446** | 全部带起始/结束偏移与 SHA-256（详细见 `Stage237_Source_Index.csv`） |

## 2. 96 个 ctor 与 544 默认字段（`Stage237_Ctors.csv` / `Stage237_Ctor_Fields.csv`）

- **字段默认值分布（544）**：`0=420, new Uint8Array(0)=59, BigInt(0)=25, void 0=20, []=15, ""=5`。
- **体量最大**：`Rn` 681B/37 字段（BaseGameCfgData normalizer helper `In` 的 ctor）、`bn` 578B/36 字段（PlayerDetailInfo helper `bt`）、`X` 376B/19 字段（PrivateRoomConfigInfoV2 helper `We`）、`r` 320B/19 字段（TDR2PBTClientInfo，`$a` inline）、`Pt` 306B/20 字段（PlayerViewSeatInfo，`$a` inline）。
- **体量最小**：`Dn` 31B（GameID）、`Vt` 31B（Reason）、`Ei` 32B（SceneID）、`Ni` 33B（GroupId）、`U` 35B（MaxAiBotNum）。
- **使用映射**：ctor 级 1:1（每个 ctor 名称只被一个 normalizer 站点引用；`Ut`→GameMsgInfo/PBGameMsgInfo、`ht`→PlayerMoneyChangeInfo/PlayerMoneyChangeInfoForGold 是 helper 级复用，ctor 仍各 1 个）。
- 样例：
  - `Xe`(73B)：`{CompeteBufferLen:0, CompeteBuffer:new Uint8Array(0)}`（`$a:CompeteBuffer`）
  - `x`(119B)：`{MoneyChangeReason:0, MoneyChangeValue:BigInt(0), MoneyCurValue:BigInt(0), ServiceTag:0, NoNeedDiBao:0}`（helper `ht`）
  - `K`(60B)：`{AvatarID:0, AvatarType:0, AvatarSeqNum:0}`（helper `Ct`）
  - `n`(74B)：`{<tag8 字段>:0, AppointmentKey:new Uint8Array(0)}`（helper `o`）
  - `mi`(…)：`{WxAppLetOpenID:"", WxAppLetOpenKey:""}`（`$a:WxAppletInfo`，字符串默认 `""`）
  - `$`(54B)：`{DataLen:0, Data:new Uint8Array(0)}`（helper `yt`）
  - `Rn`(681B,37 字段) 含 `MaxMoneyLimit:BigInt(0)`、`RoomMaxGameMoneyLimit64:BigInt(0)` 等；`bn`(578B,36 字段) 含 `Money:BigInt(0)`、`AvatarSkillID:[]`、`AvatarNewSkinItems:[]` 等（`[]` 为 repeated 默认）。

## 3. 三层交叉校验

- **`Stage237_Normalizer_Crosscheck.csv`（104 行）**：列 field, form, normalizer_ctor, ctor_fields, expr_fields, norm_match, ma_decoder_ctor, decoder_match。
  - inline ctor 字段 80/80：`norm_match=yes`（ctor 字段 == 表达式赋值字段，顺序一致）；
  - inline literal 字段 3/3：`norm_match=yes(literal)`（`normalizer_ctor={literal}`、`ma_decoder_ctor={literal}`）；
  - helper 字段 21/21：`form=helper:<h>`，`normalizer_ctor` 为 helper 的 ctor（如 `AppointmentKey`→`n`、`PlayerMoneyChangeInfo`→`x`），`norm_match=yes`；
  - `decoder_match` **104/104 = yes**。
- **`Stage237_Helper_Ctor_Crosscheck.csv`（24 行）**：19 个 helper 形式 helper + `Ct`（`K`）→ 20/20 `match=yes`（ctor_fields == normalized_fields）；`Wt`/`An`/`N`/`Zn` → 4 行 `match=literal`。
- 与 Stage229 `_a`：`_a()` 是 OtherInfo 顶层默认（104 字段全 `void 0`）；Stage237 的 100 个 per-message ctor 是各自消息的带类型默认值（`BigInt(0)`/`new Uint8Array(0)`/`[]`/`void 0`/`""`），同时被 normalizer 与解码器共用。

## 4. 事实（`Stage237_Field_Facts.csv`）

| fact | 符号 | 值 | 依据 |
|---|---|---:|---|
| F-01 | default ctor slices restored (module 65333) | 96 functions / 10446 bytes | union 100（80 inline + 20 helper，0 重叠）；4 已在 Stage233 切片（Wt,An,N,Zn）→ 96 新（76 inline + 20 helper） |
| F-02 | ctor default fields | 544 fields | 0=420, new Uint8Array(0)=59, BigInt(0)=25, void 0=20, []=15, ""=5；96 新切片 544 + 4 旧 ctor 8 = 100 ctor union 552（inline 401 / helper 151） |
| F-03 | ctor signature closure | 96 / 96 pure ctors | 全部匹配 `^function <name>\(\)\{return\{...\}\}$`；node --check ok |
| F-04 | $a inline normalizer cross-check | 80 / 80 ctor fields == assigned fields (+3 literal) | 80 个 inline ctor 字段顺序一致；3 个字面量字段（LogoutPlayerInfo {Uin:0}、OBMatchInfo {Flag:0}、RtiEventScope {Scope:0}）双侧字面量 |
| F-05 | Ma decoder default-ctor cross-check | 104 / 104 match | 104 外层字段（92 inline 解码体 + 12 helper 解码字段）解码器默认 ctor 名 == normalizer ctor 名；3 literal 字段解码侧亦 `{...}` |
| F-06 | normalizer helper ctor cross-check | 20 / 24 helpers (4 literal) | 19 helper 形式 + Ct 的 ctor 字段 == normalized_fields；Wt/An/N/Zn 为字面量 helper |
| F-07 | largest / smallest ctors | largest Rn(681B,37f); smallest Dn(31B) | 最大 Rn(681B,37f), bn(578B,36f), X(376B,19f)；最小 Dn(31B), Vt(31B), Ei(32B), Ni(33B) |
| F-08 | ctor usage mapping | 1:1 (no shared ctor name) | 100 个 ctor 各只被一个 normalizer 站点引用；helper 级复用（Ut、ht）不形成 ctor 复用 |
| F-09 | relation to Stage229 _a | _a top-level (104 fields void 0) + 100 per-message ctors | `_a()` 为顶层默认；Stage237 ctor 为 per-message 类型化默认 |
| F-10 | cross-stage closures | 104/104 fields + 24/24 helpers + 96 new slices | Stage233/234/235/236 表保留不变；ctor 引用 100/100 解析 |

## 5. 证据等级

- **A 静态源码（本阶段新增）**：96 个精确切片（10,446B），偏移/SHA-256 与源文件逐一对齐、`node --check` 通过；Ctors 96 行、Ctor_Fields 544 行、Normalizer_Crosscheck 104 行、Helper_Ctor_Crosscheck 24 行均由原文自动解析/派生。
- **B 运行时证据**：仍仅 Stage222 P3 的 1 条 `SetLoadDefs` 记录；未新增采集。ctor 默认值未运行验证。
- **C 交叉印证**：`$a` inline 80/80 字段顺序一致；`Ma` 解码器 ctor 名 104/104 相等；normalizer helper ctor 20/20 相等；ctor union 100 = 80+20 无重叠、无遗漏。
- **D 未确定**：仅在 normalizer 层未引用、但解码器/编码器使用的其他 ctor（如模块 72595 的 `C`、Stage234 嵌套解码器的 `ot`/`Wn`/`De` 等，其中 `C` 已在 Stage236 切片）不在本阶段范围；`$a` 内部 `(0,C.F4)` 等非 ctor 辅助未展开；运行时未观测。

## 6. 自测结果

`tools/test_stage237_tools.py` → `Stage237_Test_Results.json`：**10/10 通过**。

1. `input_hashes_match_baseline`：core JS / wxapkg 哈希与基线一致。
2. `restore_is_deterministic_and_matches_kit`：两次重跑字节一致且与 kit 产物一致。
3. `restored_slices_match_source_offsets`：96 个切片与源 `[start:end)`、字节长度、SHA-256 相等，总字节 10,446；96 个文件名（大小写不敏感）互异；切片首尾 `function <sym>(){return{` / `}}`。
4. `restored_js_syntax_valid`：96 个切片 `node --check` 全部通过。
5. `ctors_table`：96 行、唯一名、15 个 ctor 的起止/长度/字段数断言（Xe/r/Be/pn/Pt/he/Rn/bn/X/n/$/K/U/Dn/Vt）、`fields`/`defaults`/`used_by` 断言、字段数合计 544。
6. `ctor_fields_table`：544 行、默认值分布 420/59/25/20/15/5、seq 连续、关键字段断言（CompeteBuffer/ MoneyChangeValue BigInt(0)/ WxAppLetOpenID `""` 等）、`n` 的 tag8 字段与 AppointmentKey。
7. `normalizer_crosscheck`：104 行、norm_match 全 yes（80 yes + 3 yes(literal) + 21 yes）、decoder_match 全 yes、3 literal 字段、关键行断言。
8. `helper_ctor_crosscheck`：24 行、20 yes + 4 literal、9 个 helper 的 ctor/字段数断言。
9. `facts_and_summary`：F-01..F-10 值与 summary 核对。
10. `previous_stage_sentinels_unchanged`：Stage222–236 报告/索引/嵌套表哈希不变（Stage236 report `472cf31c…`、index `3050ac59…`）。

## 7. 总体进度估算（沿用 Stage223 工程范围口径）

| 工程范围 | 权重 | Stage236 | Stage237 | 加权 |
|---|---:|---:|---:|---:|
| A. 47 包解包/模块定位/PurePB 191 schema 静态基线 | 15% | 99% | 99% | 14.85% |
| B. AsyncLoad 钩子机制与动态事件映射（SetLoadDefs/split/gate/资源定义） | 20% | 95% | 95% | 19.00% |
| C. 事件生产者/消费者静态映射（109076 16 监听、3713 0 监听、191 覆盖） | 20% | 68% | 68% | 13.60% |
| D. 业务语义/状态机/UI 消费者/字段级使用 | 20% | 49% | 50% | 10.00% |
| E. 运行时端到端证据（实际派发/监听/payload/暂停恢复/场景切换） | 15% | 20% | 20% | 3.00% |
| F. 分析工具、自测、文档与归档可重复性 | 10% | 100% | 100% | 10.00% |
| **合计** | **100%** | 70.25% | — | **70.45%** |

- 说明：Stage237 把 D 提高 1 个百分点（96 个默认 ctor 切片 + 544 默认字段 + 三层交叉校验）；数值为工程范围加权估算。

## 8. 未完成事项与下一阶段建议

1. **运行时端到端验证（需新授权）**：捕获 `OnRoomNotify` TLV 实际解码值、`$a` normalizer 输出对象、`PauseForever`/`Resume` 时序。
2. **仅解码器/编码器侧引用的 ctor**：Stage234/235 嵌套解码器的默认 ctor（如 `ot`/`Wn`/`Vn`/`De` 等）未纳入本阶段 union；可另立阶段切片。
3. **helper 消息更深展开**：`Gt/Fe`（HeroCardTeam）、`Tt/ct`（AvatarNewSkinItem）、`en/an` 等。
4. **Stage223 的 183 无监听事件清单与 Stage217/219/211/215-216 缺口**：沿用既有未决清单。
5. **`IsPauseMsgCrossStageGameResult=!0`**：仍无静态赋值（沿用 D）。
6. **归档**：本阶段产物按 Stage220–236 结构上传 GitHub（`recovery_stages/stage237/` + `analysis/stage237/` 镜像）。

## 9. 交付文件清单（scratch/stage237_kit/）

- `README.md`、`inputs/Stage237_Input_Sources.json`
- `tools/stage237_restore.py`、`tools/test_stage237_tools.py`
- `analysis/stage237/Stage237_Progress_Report.md`（本文件）
- `analysis/stage237/Stage237_Source_Index.csv`（96 行）
- `analysis/stage237/Stage237_Ctors.csv`（96 行）
- `analysis/stage237/Stage237_Ctor_Fields.csv`（544 行）
- `analysis/stage237/Stage237_Normalizer_Crosscheck.csv`（104 行）
- `analysis/stage237/Stage237_Helper_Ctor_Crosscheck.csv`（24 行）
- `analysis/stage237/Stage237_Field_Facts.csv`（10 行）
- `analysis/stage237/Stage237_Machine_Summary.json`
- `analysis/stage237/Stage237_Test_Results.json`
- `restored/functions/ctors/65333_Ctor_*.function.js`（96 个）
