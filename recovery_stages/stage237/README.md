# DDZ Stage237 — 默认构造器（default-shape ctor）全量还原 Kit

本 kit 为 Stage237 交付物：在**不触碰手机、不修改任何 wxapkg、不覆盖 Stage220–236 原始资料**的前提下，把 Stage233 的
`$a` normalizer 字段映射（104 字段）与 24 个 normalizer helper 引用的**默认构造器 ctor** 全量汇总：
union **100** 个 ctor 名（80 个 `$a` inline 默认 + 20 个 helper 默认，0 重叠），其中 4 个（`Wt`/`An`/`N`/`Zn`）已在 Stage233 切片，
本阶段新增 **96 个 ctor 切片（10,446B，全部 `node --check` 通过）**，并解析其默认字段 **544 行**。

- **96 个默认构造器（`restored/functions/ctors/65333_Ctor_<name>.function.js`）**：全部为模块 65333 内唯一纯 `function X(){return{...}}`（无参数、无 Reader/Writer）。
  因 Windows 大小写不敏感导致 17 组重名（`Ai/ai`、`X/x`、`k/K`、`Pt/pt` …），这 34 个 ctor 文件名追加 `_up`/`_lo` 后缀（按首字母大小写）；其余 62 个用原名。
- **544 个默认字段（`Stage237_Ctor_Fields.csv`）**：默认值分布 `0=420, new Uint8Array(0)=59, BigInt(0)=25, void 0=20, []=15, ""=5`；
  最大 `Rn`(681B, 37 字段, BaseGameCfgData)、`bn`(578B, 36 字段, PlayerDetailInfo)、`X`(376B, 19 字段, PrivateRoomConfigInfoV2)；最小 `Dn`/`Vt`(31B)。
- **交叉校验**：
  - `$a` inline normalizer：**80/80** ctor 字段 == 表达式赋值字段（顺序一致）；3 个对象字面量默认字段（`LogoutPlayerInfo {Uin:0}`、`OBMatchInfo {Flag:0}`、`RtiEventScope {Scope:0}`）双侧均为字面量；
  - `Ma` 顶层解码器（104 外层字段）：解码器默认 ctor 名 == normalizer ctor 名 **104/104**（3 个 literal 字段解码侧亦为 `{...}` 字面量）；
  - normalizer helper：**20/24** ctor 字段 == `normalized_fields`（19 个 helper 形式 + `Ct`→`K`）；4 个为字面量 helper（`Wt/An/N/Zn`）。
- **事实（`Stage237_Field_Facts.csv`，F-01..F-10）**：ctor union 100 → 96 新切片（76 inline + 20 helper）；544 字段；96/96 纯 ctor；80/80；104/104；20/24；最大/最小；1:1 使用映射；与 Stage229 `_a` 的关系；跨阶段闭包。

> **安全声明**：仅读取本地已解包 482 包副本；未连接设备、未部署 LSPosed、未修改任何 wxapkg/`.zstd`/缓存/SELinux。
> 还原文件均为**未美化原始 minified JS 精确切片**（偏移 + SHA-256 见 `Stage237_Source_Index.csv`），不是原作者工程源码。
> 表为静态派生分析产物；交叉校验为静态文本解析，未在运行时观测。

## 目录结构

```
analysis/stage237/   Stage237_Progress_Report.md / Stage237_Source_Index.csv / Stage237_Ctors.csv
                     Stage237_Ctor_Fields.csv / Stage237_Normalizer_Crosscheck.csv
                     Stage237_Helper_Ctor_Crosscheck.csv / Stage237_Field_Facts.csv
                     Stage237_Machine_Summary.json / Stage237_Test_Results.json
restored/functions/ctors/  96 个 65333_Ctor_<name>.function.js（17 组大小写重名加 _up/_lo）
inputs/              Stage237_Input_Sources.json
tools/               stage237_restore.py、test_stage237_tools.py
```

## 工具用法

```bash
python tools/stage237_restore.py
python tools/test_stage237_tools.py --out analysis/stage237/Stage237_Test_Results.json
```

## 关键数字

- 还原 **96 个切片 / 10,446 字节**（ctor 函数）；全部 `node --check` 通过。
- 表：Ctors 96 行 + Ctor_Fields 544 行 + Normalizer_Crosscheck 104 行 + Helper_Ctor_Crosscheck 24 行 + 事实 10 行。
- 自测 **10/10 通过**（输入哈希、确定性重跑、偏移精确、Node 语法、Ctors、Ctor_Fields、normalizer 交叉、helper 交叉、事实与摘要、旧阶段哨兵未变）。
