# Stage186：普通 Unity 分包 Webpack 内部模块还原

## 基线与范围
- 继续使用资料库中的 `DDZ_Deep_Recovered_Source_Stage123.zip` 完整工程基线、`ddz.zip` 原始微信分包，以及 GitHub Stage180/181/182/183 已有的解析产物。
- 本阶段不重复提取四个插件的 define 模块（Stage182 已完成110个），也不重复解析插件内部 Webpack 模块（Stage183 已完成109个）。
- 本阶段针对51个原始 wxapkg 包中普通游戏/Unity bundle，恢复其 `exports.modules={...}` 内部数字模块函数和依赖。
- 该工作提取的是构建产物中的 Webpack 函数表达式，不是原始作者编写的 TypeScript/ESM 文件；不恢复不存在的注释、变量原名或 source map。

## 1. 外层模块基线
- Stage180 的外层 define 提取清单共有307条记录：插件110条、普通小游戏/Unity模块197条。
- 普通模块来自197个已提取的 JS wrapper 文件；本阶段跳过插件文件，避免与 Stage182/183 重复。

## 2. 普通 Unity Webpack 模块表
使用 TypeScript Compiler API 定位 `*.modules = { numericId: function(...) {...} }` 对象，而不是使用简单正则猜测函数边界。

| Unity bundle / source member | Webpack 函数数 |
|---|---:|
| ModuleBase | 835 |
| ModuleOutGame | 591 |
| ModuleInGameBase | 566 |
| Framework | 115 |
| ModuleBaseDDZ | 84 |
| ModuleCPGame | 16 |
| Bootstrap | 14 |
| ModuleActivityIconBase | 10 |
| ModuleJSMinaRoot | 8 |
| GVoiceSDKWX | 6 |
| ModuleGameUpdateMina | 3 |
| ModuleCardAlgorithm | 2 |
| ModuleCardAlgorithmBase | 2 |
| ModuleJSMinaLiteRoot | 1 |
| ModuleJSAppRoot | 1 |
| **合计** | **2,254** |

- 在15张 Webpack 模块表中提取2,254个函数，模块函数源码共14,126,625 bytes。
- 每个函数独立写入 `recovered_modules/<wxapkg>/<source-member>/webpack_modules/<id>.function.js`，并生成包含包名、源成员、外层模块ID、数字模块ID、参数、依赖ID、SHA-256与输出相对路径的清单。
- 2,254个模块ID在各自所属表内唯一；跨表共有3个重复数字ID：`17944`、`75564`、`81817`。

## 3. 语法完整性验证
将全部2,254个提取函数表达式组成单个语法检查文件，并通过 Node.js `v22.16.0` 的 `node --check`：
- 检查函数：2,254
- 语法错误：0
- 检查文件大小：14,197,712 bytes

该验证只证明提取片段语法边界完整，不代表它们能脱离原始 Webpack runtime 独立执行，也不代表小游戏整体运行正确。

## 4. 数字 require 依赖关系
TypeScript AST 在模块函数第三个参数（Webpack require alias）上收集直接数字调用，生成18,977条模块到模块的依赖边：
- 同一 Webpack bundle 内可唯一定位：8,401条。
- 跨 Webpack bundle 可唯一定位：10,536条。
- 目标数字ID有多个不同实现：40条边，均落在3个重复ID上。
- 没有发现完全不存在于这15张模块表中的目标数字ID；但40条重复ID引用仍不能仅凭静态数字ID确定正确的实现副本。

重复ID明细：
- `17944`：Framework / GVoiceSDKWX / Bootstrap 各有1份，三份 SHA-256 均不同。
- `75564`：同上，三份实现不同。
- `81817`：同上，三份实现不同。

这三个 chunk 分别通过 `exports.ids` 注册为 `Framework`、`GVoiceSDKWX`、`Bootstrap`。因此模块加载上下文/运行时 chunk 注册顺序是后续消歧的关键，不能仅凭“目标ID存在”就将40条边分配给任意一份。

唯一目标解析率为18,937 / 18,977 = **99.79%**；剩余0.21%是“多候选歧义”，不是已经证实的缺失代码。

## 5. GitHub 增量产物
本阶段将向 GitHub 增量提交以下可复用工具与轻量索引：
- `tools/wxapkg/extract_nonplugin_webpack_modules.js`
- `tools/wxapkg/validate_recovered_module_syntax.js`
- `tools/wxapkg/build_stage186_compact_indices.py`
- `analysis/stage186/DDZ_Stage186_NonPlugin_Webpack_Table_Summary.csv`
- `analysis/stage186/DDZ_Stage186_Module_ID_Collisions.csv`
- `analysis/stage186/DDZ_Stage186_Syntax_QA.json`
- `analysis/stage186/DDZ_Stage186_Machine_Summary.json`
- `analysis/stage186/Stage186_阶段报告.md`

完整逐函数清单、逐边 CSV 和 compact 依赖图由提交的解析/索引脚本重建，并在当前分析工作区中完成了 QA；本阶段不把2,254个函数的14MB生成代码重复拆成数千次仓库写入。最终完整源码整合时会把函数源码与完整依赖图一并纳入交付工程。

## 6. 进度
| 子任务 | 进度 | 结果 |
|---|---:|---|
| 普通 outer define wrapper 盘点 | 100% | 197条，和插件110条区分 |
| 普通 Unity Webpack 模块表识别 | 100% | 15张表 |
| 内部模块函数拆分 | 100% | 2,254个 |
| 拆分函数语法检查 | 100% | 2,254/2,254通过 |
| 静态 require 唯一目标定位 | 99.79% | 18,937条唯一；40条多候选 |
| 原始源码文件名/注释/source map 恢复 | 低 | 当前包中尚无完整作者源码映射证据 |
| 微信端运行时加载验收 | 0% | 尚未执行运行时验证 |
| AppBrand 70个 commLib/firstParty 包补采 | 0% | Stage185采集脚本仍待设备端运行 |

**项目总体进度维持96%**（工程范围加权估算，不是运行时等价率、源码原貌还原率或最终交付完成率）。本阶段显著增加了普通Unity分包的可读函数级代码，但仍有3个重复模块ID的运行时消歧、原始源码名称恢复、MiniGameChat来源、AppBrand补采及动态资源链未闭环。

## 7. 未完成事项
1. 追踪 `Framework`、`GVoiceSDKWX`、`Bootstrap` 三个 chunk 的注册与运行时 module cache，消歧 `17944/75564/81817` 的40条依赖边。
2. 根据每个函数的 `exports`、导入符号和调用点构建可阅读的语义模块目录，继续识别牌型算法、局内状态、结算、好友、活动等业务类。
3. 追踪 `ModuleBaseDDZ`、`ModuleCardAlgorithm`、`ModuleInGameBase`、`ModuleOutGame` 与主程序 `Bootstrap` 的启动/加载调用顺序。
4. 执行Stage185定向采集脚本并解析70个AppBrand插件包，以定位MiniGameChat provider；不重新扫描general或legacy缓存。
5. 对照app-config 138个分包根目录和BundleDeps，继续厘清当前51个缓存包以外的未取得分包。
6. 最终集成时保留原始压缩构建产物、格式化源码树、Webpack函数级恢复树三种不同层次，不互相覆盖。

## 8. 下一阶段
Stage187：从2,254个函数中解析Webpack导出表（`__webpack_require__.d(exports, {...})`）、导入变量与业务类名，建立“模块ID → 导出符号 → 依赖模块 → 业务调用方”的关系；同时对三个重复ID结合 chunk 加载器和启动入口做运行时上下文分析。
