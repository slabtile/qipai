# Stage236 阶段报告：模块 72595（`C` 命名空间：RelationRoomKey 编解码/规范化 + RelationRoomInviteInfo 解码器）还原与 Stage235 未展开根闭合

## 0. 阶段范围与约束

**目标**：承接 Stage235（31 个嵌套消息根 → Ba/Ma 双侧各 192 行嵌套双表，唯一未展开根 `RelationRoomInfo.RelationRoomKey`，其 `C.u5`/`C.si`/`C.F4` 属模块 C 命名空间），本阶段：
1. 定位 `C = t(72595)`（模块 65333 头部），**还原模块 72595 全量**（abs 3443236..3445267，2,031B）及其 5 个函数与导出映射 `{F4:D, ms:b, si:G, u5:y}`；
2. 解析并交叉校验 **RelationRoomKey 6 字段**（encoder `u5`/`y` ↔ decoder `si`/`G` ↔ normalizer `F4`/`D` ↔ ctor `C` 默认 0）；
3. 解析模块 72595 导出的 **`RelationRoomInviteInfo` 解码器 `ms`（`b`）8 字段**，并定位其唯一消费点（模块 22036 解码器 `Ze` 字段 4 tag 34）；
4. **闭合 Stage235 唯一未展开根**：`RelationRoomInfo.RelationRoomKey`（depth 2，6 行）+ `SvrSocailTeamInfo.Relation.RelationRoomKey`（depth 3，6 行）→ 12 行扩展；嵌套双表 192 → **204 行**，根展开 30/31 → **31/31**。

**本阶段执行边界**：
- 仅读取本地已解包的 47 个 482 包副本（`scratch/stage223_p1/extracted`）、Stage224 slice/brace helper、Stage235 嵌套三表（只读基线）。
- **未连接手机、未部署 LSPosed、未修改任何 wxapkg / `.zstd` / 缓存 / SELinux**；未改动 Stage220–235 原始资料与产物。
- 还原文件为**未美化原始 minified JS 精确切片**（偏移 + SHA-256 全量记录）；表为静态派生分析产物。嵌套扩展为静态编解码文本解析，未在运行时观测。

## 1. 还原方法与产物

- **定位**：模块 65333 头部 `C=t(72595)`（abs 3239239）；模块 22036 头部 `y=t(72595)`（abs 3197197）；bootstrap `t(72595)`（abs 4335871）。
  模块 65333 使用 `C.u5`（3266887，`V` 编码器）、`C.si`（3267309，`H` 解码器）、`C.F4`（3267645，`ye` normalizer）；模块 22036 使用 `y.ms`（3229459/3229462，`Ze` 解码器字段 4）。
- **模块切片**：`module_index` 得 `[3443236, 3445267)`（2,031B，前缀 `72595:function(rn,be,t){`，含尾部 `,`）；导出 `t.d(be,{F4:()=>D,ms:()=>b,si:()=>G,u5:()=>y})` 与期望完全一致。
- **5 个函数**：模块内 `function <n>(` 唯一定位 + `match_brace` 取体，**首尾相接**：`C` 3443321–3443407(86B) → `y` 3443407–3443732(325B) → `G` 3443732–3444245(513B) → `D` 3444245–3444508(263B) → `b` 3444508–3445265(757B)。
  签名校验：encoder `function y(f,m=e.Writer.create()){`；decoder 含 `instanceof e.Reader`；normalizer `function D(f){`；ctor `function C(){return{`。
- **字段解析**：
  - ctor `C`：`return{...}` 对象字面量键（6）；
  - encoder `y`：`f.<F>!==0&&m.uint32(TAG).<type>(f.<F>)`；
  - decoder `G`/`b`：`case N:if(u!==TAG)break;n.<F>=h.<type>()` + 嵌套 helper 调用 `n.RelationRoomKey=G(h,h.uint32())`；
  - normalizer `D`：`m.<F>=(h=f.<F>)!=null?h:0`；
  - `ms` 默认值：`n={...}` 字面量。
- **校验**：6 个切片 `node --check` 通过（模块切片以 `const __M = {…};` 包装）；两次重跑字节一致；`y`/`G`/`D` 字段 6/6 一致；Stage235 三表哨兵哈希不变；扩展 12/12 match。

| 类别 | 文件数 | 字节数 | 说明 |
|---|---:|---:|---|
| module | 1 | 2,031 | `72595:function(rn,be,t){...},` 全文 |
| function | 5 | 1,944 | C(86B) + y/u5(325B) + G/si(513B) + D/F4(263B) + b/ms(757B) |
| **合计** | **6** | **3,975** | 全部带起始/结束偏移与 SHA-256（详细见 `Stage236_Source_Index.csv`） |

函数切片清单（`restored/functions/codec/`，另见 `Stage236_C_Namespace_Functions.csv`）：

| function | 导出 | 角色 | 偏移 [start, end) | 字节 | 字段数 |
|---|---|---|---|---:|---:|
| C | —（内部构造器） | default_ctor | 3443321–3443407 | 86 | 6 |
| y | u5 | encoder | 3443407–3443732 | 325 | 6 |
| G | si | decoder | 3443732–3444245 | 513 | 6 |
| D | F4 | normalizer | 3444245–3444508 | 263 | 6 |
| b | ms | decoder | 3444508–3445265 | 757 | 8 |

## 2. RelationRoomKey 字段（`Stage236_RelationRoomKey_Fields.csv`，6 行）

| field | wire_tag | field# | enc (y/u5) | dec (G/si) | normalizer D 默认 | ctor C | match |
|---|---:|---:|---|---|---:|---|---|
| CreateUin | 8 | 1 | uint32 | uint32 | 0 | yes | yes |
| ServerId | 16 | 2 | int32 | int32 | 0 | yes | yes |
| RoomId | 24 | 3 | int32 | int32 | 0 | yes | yes |
| TableId | 32 | 4 | int32 | int32 | 0 | yes | yes |
| CreateTs | 40 | 5 | uint32 | uint32 | 0 | yes | yes |
| CreateSeq | 48 | 6 | uint32 | uint32 | 0 | yes | yes |

- 构造器 `C`：`{CreateUin:0,ServerId:0,RoomId:0,TableId:0,CreateTs:0,CreateSeq:0}`；规范化器 `D(f)`：`C()` 后逐字段 `(x=f.X)!=null?x:0`；
- 编码器 `y` 与解码器 `G` 字段名/tag/类型逐一相同（**6/6 match**）。

## 3. RelationRoomInviteInfo 解码器 `ms`（`b`，`Stage236_RelationRoomInviteInfo_Fields.csv`，8 行）

| field | wire_tag | field# | ma_kind | ma_detail | 默认值（字面量 n={...}） |
|---|---:|---:|---|---|---|
| RelationRoomKey | 10 | 1 | message | message(G) | void 0 |
| SceneId | 16 | 2 | scalar | int32 | 0 |
| InviteSrc | 24 | 3 | scalar | int32 | 0 |
| NickLen | 32 | 4 | scalar | int32 | 0 |
| Nick | 42 | 5 | scalar | bytes | new Uint8Array(0) |
| HeadUrlLen | 48 | 6 | scalar | int32 | 0 |
| HeadUrl | 58 | 7 | scalar | bytes | new Uint8Array(0) |
| RoomNumber | 64 | 8 | scalar | int32 | 0 |

- 字段 1 `RelationRoomKey`（tag 10）经 `G`（`si`）嵌套解码（见第 2 节 6 字段）。
- **唯一消费点**：模块 22036（`y=t(72595)`）解码器 `Ze`（3228934..3229729，795B）字段 4 tag 34：`re.RelationRoomInviteInfo=(0,y.ms)(O,O.uint32())`（abs 3229459/3229462）。`Ze` 字段集：`ResultID`(8)、`ResultStrLen`(16)、`ResultStr`(26 bytes)、`RelationRoomInviteInfo`(34)、`TeamType`(40)、`PbRspCreateTeamInfoLen`(48)、`PbRspCreateTeamInfo`(58 bytes)。本包内无 RelationRoomInviteInfo 编码器（decoder-only）。

## 4. Stage235 未展开根闭合（`Stage236_Deep_Nested_Extension.csv`，12 行）

- **Stage235 基线**：`Stage235_Nested_Roots.csv` 中 `status=unresolved_module_C` 1 行（`RelationRoomInfo.RelationRoomKey`，encoder `helper:C.u5`、decoder `helper:C.si`、nested_rows 0）；`Stage235_Nested_Encoder_Subfields.csv` 中 `message(C.u5)` 1 行：`SvrSocailTeamInfo.Relation.RelationRoomKey`（depth 2，tag 26）。
- **Stage236 扩展**（以 y/G 的 6 字段展开，编码类型 == 解码类型）：
  - root `RelationRoomInfo.RelationRoomKey` → 6 行（depth 2）：`RelationRoomInfo.RelationRoomKey.{CreateUin,ServerId,RoomId,TableId,CreateTs,CreateSeq}`（tag 8/16/24/32/40/48）；
  - `SvrSocailTeamInfo.Relation.RelationRoomKey` → 6 行（depth 3）：`SvrSocailTeamInfo.Relation.RelationRoomKey.{同 6 字段}`。
- 12 行全部 `scalar`、`match=yes`（12/12）；note 标注 `closed via module 72595 C.u5(encoder y) / C.si(decoder G)`。
- **嵌套双表合计**：Stage235 192 + 12 = **204 行**；根展开 30/31 → **31/31**（unresolved 0）；Stage235 配对表 `C.u5→C.si` 行不变。

## 5. 事实（`Stage236_Field_Facts.csv`）

| fact | 符号 | 值 | 依据 |
|---|---|---:|---|
| F-01 | module 72595 (namespace C) restored | 2031 bytes + 5 functions / 1944 bytes | module abs 3443236..3445267 exports F4/ms/si/u5; contiguous inner functions C(86B) y/u5(325B) G/si(513B) D/F4(263B) b/ms(757B); all node --check ok |
| F-02 | RelationRoomKey fields (encoder y u5 = decoder G si = normalizer D F4) | 6 fields | CreateUin(8,uint32), ServerId(16,int32), RoomId(24,int32), TableId(32,int32), CreateTs(40,uint32), CreateSeq(48,uint32); ctor C defaults 0; normalizer D copies all 6 with default 0 |
| F-03 | RelationRoomKey encoder/decoder type cross-check | 6 / 6 match | same field names, tags and wire types on both sides |
| F-04 | RelationRoomInviteInfo decoder ms (b) | 8 fields | RelationRoomKey(10,message(G)), SceneId(16,int32), InviteSrc(24,int32), NickLen(32,int32), Nick(42,bytes), HeadUrlLen(48,int32), HeadUrl(58,bytes), RoomNumber(64,int32) |
| F-05 | ms consumer (single call site) | module 22036 decoder Ze field 4 tag 34 | Ze abs 3228934..3229729 (795B): `re.RelationRoomInviteInfo=(0,y.ms)(O,O.uint32())` at 3229462; no encoder for RelationRoomInviteInfo in this package |
| F-06 | Stage235 unresolved root closed | 2 instances / 12 extension rows / 12 match | root RelationRoomInfo.RelationRoomKey (depth 2, 6 rows) + nested SvrSocailTeamInfo.Relation.RelationRoomKey (depth 3, 6 rows) |
| F-07 | nested double-table totals after Stage236 | 192 + 12 = 204 rows; 31 / 31 roots expanded | Stage235 192 rows (30/31 roots) + Stage236 12 rows; unresolved_module_C 1 → 0 |
| F-08 | Stage236 restored slices | 6 slices / 3975 bytes | module 72595 (2031B) + 5 functions (1944B): C, y(u5), G(si), D(F4), b(ms) |
| F-09 | module 72595 importers | module 65333 (C) + module 22036 (y) + bootstrap | 65333: C=t(72595) → C.u5 at 3266887, C.si at 3267309, C.F4 at 3267645; 22036: y=t(72595) → y.ms at 3229459; bootstrap t(72595) at 4335871 |
| F-10 | cross-stage closures | Stage235 192 + 12 = 204; pair map unchanged | Stage235_Nested_Pair_Map C.u5→helper:C.si row already derived; Stage236 closes its 0-row instances; Stage234/235 tables retained unchanged |

## 6. 证据等级

- **A 静态源码（本阶段新增）**：6 个精确切片（模块 2,031B + 5 函数 1,944B = 3,975B），偏移/SHA-256 与源文件逐一对齐、`node --check` 通过；6 字段表、8 字段表、12 行扩展表、5 行函数表均由原文自动解析/派生。
- **B 运行时证据**：仍仅 Stage222 P3 的 1 条 `SetLoadDefs` 记录；未新增采集。RelationRoomKey 编解码未运行验证。
- **C 交叉印证**：`y`/`G`/`D` 三函数字段 6/6 一致；模块导出名与函数映射逐项一致；`C.y`/`C` 导入点（65333/22036/bootstrap）偏移记录在案；Stage235 三表哨兵哈希不变且 12 行扩展后 204 行、31/31 根闭合。
- **D 未确定**：`Ze`（模块 22036）与 `RelationRoomInviteInfo` 的编码器不在本包（decoder-only）；helper 消息更深子字段（Gt/Fe、Tt/ct、en/an 等）未展开；`$a` 内部 ctor 未切片；字段缺失/为 null 的默认语义未运行验证；`IsPauseMsgCrossStageGameResult=!0` 仍无静态赋值；运行时未观测。

## 7. 自测结果

`tools/test_stage236_tools.py` → `Stage236_Test_Results.json`：**10/10 通过**。

1. `input_hashes_match_baseline`：core JS / wxapkg 哈希与基线一致。
2. `restore_is_deterministic_and_matches_kit`：两次重跑字节一致且与 kit 产物一致。
3. `restored_slices_match_source_offsets`：6 个切片与源 `[start:end)`、字节长度、SHA-256 相等，总字节 3,975；symbol/起始/长度断言。
4. `restored_js_syntax_valid`：6 个切片 `node --check` 全部通过（模块切片以 `const __M = {…};` 包装）。
5. `c_namespace_functions`：5 行函数表、函数顺序/导出/角色、首尾相接（`end_exclusive == next start`）、长度 86/325/513/263/757、字段数 6/6/6/6/8、字段串断言。
6. `relation_room_key_fields`：6 行、字段/tag/类型/默认值/`in_ctor`/`match` 断言（`CreateUin` uint32 … `CreateSeq` uint32）。
7. `invite_info_fields`：8 行、`RelationRoomKey`(10, message(G), default void 0, note 含 `G (si)`)、`Nick`/`HeadUrl` bytes 默认 `new Uint8Array(0)` 等断言。
8. `deep_nested_extension`：12 行全 match=yes、depth 2=6 / 3=6、root 前缀、tag 序列 8/16/24/32/40/48、`enc_wire_kind==dec_wire_kind`、note 含 `C.u5`/`C.si`。
9. `facts_and_summary`：F-01..F-10 值与 summary 核对（含 `ms_call_site` 3229462、`ze_span` [3228934, 3229729]、`nested_rows_after` 204）。
10. `previous_stage_sentinels_unchanged`：Stage222–235 报告/索引/嵌套三表哈希不变（含 Stage235 report `a0b0304c…`、index `0c37a48a…`、嵌套 encoder `ac510059…`、crosscheck `f170fed0…`、roots `20a8aa7e…`）。

## 8. 总体进度估算（沿用 Stage223 工程范围口径）

| 工程范围 | 权重 | Stage235 | Stage236 | 加权 |
|---|---:|---:|---:|---:|
| A. 47 包解包/模块定位/PurePB 191 schema 静态基线 | 15% | 99% | 99% | 14.85% |
| B. AsyncLoad 钩子机制与动态事件映射（SetLoadDefs/split/gate/资源定义） | 20% | 95% | 95% | 19.00% |
| C. 事件生产者/消费者静态映射（109076 16 监听、3713 0 监听、191 覆盖） | 20% | 68% | 68% | 13.60% |
| D. 业务语义/状态机/UI 消费者/字段级使用 | 20% | 48% | 49% | 9.80% |
| E. 运行时端到端证据（实际派发/监听/payload/暂停恢复/场景切换） | 15% | 20% | 20% | 3.00% |
| F. 分析工具、自测、文档与归档可重复性 | 10% | 100% | 100% | 10.00% |
| **合计** | **100%** | 70.05% | — | **70.25%** |

- 说明：Stage236 把 D 提高 1 个百分点（模块 72595 全量还原 + RelationRoomKey 编解码/规范化双向校验 + RelationRoomInviteInfo 解码器 + Stage235 未展开根闭合，嵌套双表 192 → 204 行、31/31 根）；数值为工程范围加权估算。

## 9. 未完成事项与下一阶段建议

1. **运行时端到端验证（需新授权）**：捕获 `OnRoomNotify` TLV 实际解码值、`$a` normalizer 输出对象、`PauseForever`/`Resume` 时序。
2. **helper 消息更深展开**：`Gt/Fe`（HeroCardTeam）、`Tt/ct`（AvatarNewSkinItem）、`en/an`（ClientTransparentInfo）等 helper 消息子字段在 192/204 行表中只记一行。
3. **`RelationRoomInviteInfo` 编码器**：本包缺失（decoder-only）；`Ze` 所属消息的上层调用方未追踪。
4. **`$a` 内部 ctor**：80 个 inline 默认 ctor 与 helper 内 ctor 仅记录名称；可择机按需切片。
5. **Stage223 的 183 无监听事件清单与 Stage217/219/211/215-216 缺口**：沿用既有未决清单。
6. **`IsPauseMsgCrossStageGameResult=!0`**：仍无静态赋值（沿用 D）。
7. **归档**：本阶段产物按 Stage220–235 结构上传 GitHub（`recovery_stages/stage236/` + `analysis/stage236/` 镜像）。

## 10. 交付文件清单（scratch/stage236_kit/）

- `README.md`、`inputs/Stage236_Input_Sources.json`
- `tools/stage236_restore.py`、`tools/test_stage236_tools.py`
- `analysis/stage236/Stage236_Progress_Report.md`（本文件）
- `analysis/stage236/Stage236_Source_Index.csv`（6 行）
- `analysis/stage236/Stage236_C_Namespace_Functions.csv`（5 行）
- `analysis/stage236/Stage236_RelationRoomKey_Fields.csv`（6 行）
- `analysis/stage236/Stage236_RelationRoomInviteInfo_Fields.csv`（8 行）
- `analysis/stage236/Stage236_Deep_Nested_Extension.csv`（12 行）
- `analysis/stage236/Stage236_Field_Facts.csv`（10 行）
- `analysis/stage236/Stage236_Machine_Summary.json`
- `analysis/stage236/Stage236_Test_Results.json`
- `restored/modules/module_72595_RelationRoomKey.module.js`
- `restored/functions/codec/72595_RelationRoomKeyDefault_C.function.js`、`72595_RelationRoomKeyEncoder_u5.function.js`、`72595_RelationRoomKeyDecoder_si.function.js`、`72595_RelationRoomKeyNormalizer_F4.function.js`、`72595_RelationRoomInviteInfoDecoder_ms.function.js`
