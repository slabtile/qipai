# Stage184 阶段报告：主包插件调用点与 provider 关系闭环

## 实际结果
- 从 app-config.json 确认 4 个配置插件及 provider，均与已提取的 4 个 AppID 一一对应。
- 主包和 GameBase 源码中识别到 5 个不同的字面量 requirePlugin 名称：4 个能在 gamePlugins 中匹配，另有 MiniGameChat 未匹配。
- 已把调用点、provider、版本、customEnv、初始化方式和实际调用 API 汇总为 JSON 清单。

## 四个已配置插件
1. **UnityPlugin**（provider wxe5a48f1ed5f544b7，版本 1.2.79）：主包传入 wx、unityNamespace、document、canvas、事件总线和 WXWASMSDK；默认导出作为 UnityManager 构造器。游戏调用 onLaunchProgress、onModulePrepared、onLogError 和 startGame，并将实例写入 GameGlobal.manager/unityManager。
2. **MiniGamePCHighPerformance**（provider wxda43d86614939198，版本 0.0.27）：仅在 Windows、SDK 3.17.6 及以上、支持 PCHP 且不处于 PCKernelVersion 2.6.0–2.7.0 区间时启用。调用 getLocalPackageInfo、launch、download、showReadyPanel、callWX，实例存入 GameGlobal.pchp；GameBase 也使用该全局实例。插件内部 Le.init 的 pluginVersion=1.0.0 是内部初始化常量，不等同于 app-config 的 provider 版本 0.0.27。
3. **qq-wxa-plugin**（provider wxa804f88ab7500362，版本 1.0.8）：主包执行 plugin.initPlugin(wx) 并写入 globalThis.qqPlugin。业务使用 isQQEnv、isUpgradeWx，并通过 QQ API 映射表桥接 19 项 native API。插件内部 PLUGIN_VERSION=1.0.5 与 app-config provider 版本 1.0.8 是不同来源的版本字段，不能直接视为冲突。
4. **MiniGameCommon**（provider wxaed5ace05d92b218，版本 latest）：GameBase 使用 wx 初始化默认导出工厂，检查返回对象的 canIUse，随后调用 getUserLabel。已找到“游戏页/解锁槽位1”标签请求，使用 labelId=iaa_feature_v2，并安排多次延迟重试。

## 未匹配的第五个运行时插件
- MiniGameChat 在 mini_game/game.js 内嵌的 unity-sdk/chat.js 中通过 requirePlugin 加载。
- 该名称不在 app-config.gamePlugins 中，51 个 WXAPKG 中也没有找到可对应的独立 provider 包。
- 其 JS 包装层导出 9 个接口：WXChatCreate/Hide/Show/Close/Open/SetTabs/Off/On/SetSignature。
- 目前只能确认它是外部运行时插件依赖；“由微信宿主内置提供”尚未被当前归档证实，不能当作已还原源码。

## 新增文件
- analysis/stage184/DDZ_Plugin_Runtime_Callsite_Matrix.json
- analysis/stage184/DDZ_Plugin_Unresolved_Runtime_Dependencies.json
- analysis/stage184/Stage184_阶段报告.md
- tools/wxapkg/audit_plugin_callsites.py

## 进度
- 4 个配置 provider 与 WXAPKG 对应关系：100%（4/4）。
- 已发现的字面量插件调用名称分类：100%（5/5）。
- 总体工程进度维持 96%（工程范围加权估算；不是运行时等价率、原生代码等价率或最终交付完成率）。

## 未完成事项
1. 查明 MiniGameChat 的 provider 来源、加载方式及是否存在未归档的动态插件包。
2. 继续追踪 UnityPlugin、PCHP、QQ 插件和 MiniGameCommon 的外部 API 调用链与平台权限。
3. 从主包和分包中恢复插件初始化顺序、异常回退和运行时生命周期。
4. 对照设备运行日志验证插件的真实加载与行为。

## 下一阶段
重点调查 MiniGameChat 的来源，并从主包 game.js 的插件 polyfill、配置及运行时注册表恢复插件加载机制；同时补齐 UnityPlugin 和 PCHP 的生命周期调用链。
