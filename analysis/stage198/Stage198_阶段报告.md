# Stage198：微信宿主 requirePlugin、provider alias 与 host module 注入机制

## 基线
在Stage196取得的commLib 3.18.3运行时 `WAGame.js` 中继续追踪Stage197的 `MiniGameChat`。本阶段直接抽取三个Webpack模块，并保留原始模块函数片段：
- module 87033：宿主 `requirePlugin` resolver（1,163 bytes）。
- module 82074：provider host API proxy / `requireHostModule`（11,017 bytes）。
- module 18870：ready时预热provider proxy（315 bytes）。

源文件 `WAGame.js` 为2,707,739 bytes，SHA-256 `cb45f76a291a1399dfcb033c4a7dbb82162eb12d275938ae19bced815bb2315d`。

## 1. 真正的 requirePlugin alias 解析器（module 87033）
调用时先把`alias/path`拆为alias与可选子路径，然后查询：
`appConfig.plugins || appConfig.gamePlugins`。
若配置对象中没有该alias，函数直接抛出：
`Plugin "<alias>" has not registered.`

若存在，则取：
- `pluginId = config[alias].provider`
- `contexts = config[alias].contexts`
- 入口路径：`__plugin__/{pluginId}/{optionalPath}`

随后按contexts选择加载上下文：
1. 配置含isolatedContext：调用module82074的provider环境工厂，再由`createIsolatedGamePlugin`创建隔离插件上下文。
2. 非isolated且没有subContext、contexts缺省或包含gameContext：使用`getGameContext().contextGlobal.__require`。
3. 指定subContext且contexts包含openDataContext：使用`getGameOpenDataContext().contextGlobal.__require`。
4. 其他组合抛出invalid context type。

最后由选中的context `__require` 加载实际 `__plugin__/{provider}/...` 入口。注意这里使用的是整个对象的 `plugins || gamePlugins` 选择：若 `plugins` 已存在且是空对象 `{}`，它仍为truthy，会优先屏蔽 `gamePlugins`，不会逐个alias合并两张表。

**这把MiniGameChat的关键约束明确了：**它不是只要调用了requirePlugin就一定能加载。运行时`appConfig.plugins || appConfig.gamePlugins`必须存在键名`MiniGameChat`，否则必然走“has not registered”错误分支。

## 2. enableRequireHostModule的真实含义（module 82074）
module 82074导出：
- `_`：创建provider对应的插件环境/host API代理。
- `u`：预热所有已配置provider的代理对象。

内部`qe(provider,{enableRequireHostModule,customEnv,subContext})`：
1. 调用`ze(provider)`取得provider专属的API代理对象。
2. 为8个宿主API增加provider绑定包装：openChannelsLive、insertWebRTCRendererView、updateWebRTCRendererView、removeWebRTCRendererview、isOpenSR、isSupportSR、requestSRFile、operateWebRTCVoiceRecord。
3. 把传入的customEnv写入代理对象。
4. 仅当enableRequireHostModule为true时，把`requireHostModule`设为当前Game或OpenDataContext的`contextGlobal.__require`。

因此Stage197的`customEnv:{wx}`会成为插件环境的customEnv；`enableRequireHostModule:true`并不是provider ID或插件入口，而是把宿主模块require能力暴露给插件环境。并且，这个赋值发生在isolatedContext分支使用`module82074._`创建环境时；如果配置没有isolatedContext，这个选项不会在本分支中发挥这一效果。

## 3. provider proxy预热（module 18870）
module18870在runtime onReady回调中执行环境判断；若`Zl()`为true，就调用module82074导出的`u()`。该函数对应module82074内部`Ke()`，遍历`appConfig.plugins || appConfig.gamePlugins`并对每个entry的provider调用`ze(provider)`，提前建立provider API代理缓存。

这说明provider列表不仅被requirePlugin单次查询，也参与运行时启动时的代理初始化。

## 4. 与本项目MiniGameChat的静态证据对照
Stage123的app-config.json静态`gamePlugins`仅有UnityPlugin、MiniGameCommon、qq-wxa-plugin、MiniGamePCHighPerformance四项，没有MiniGameChat；本次commLib运行时也没有MiniGameChat、WXChatCreate或WXSDKManagerHandler字符串。

所以当前有两种可能路径，但都尚未被本地静态资料证实：
- 运行时`appConfig.plugins`被宿主/独立插件配置注入了额外的`MiniGameChat` alias/provider。
- 运行时没有注册这个alias，requirePlugin会抛出错误；Stage197的createMiniGameChat外层catch会捕获异常、返回空字符串，游戏继续运行但聊天插件初始化失败。

**不能将第一种当作已确认成功加载，也不能仅凭Stage123静态app-config缺失就认定第二种实际发生。**需要真实运行时appConfig.plugins值、其对应provider AppID与plugin.js才能定论。

## 5. GitHub新增产物
- `tools/wxapkg/extract_wagame_plugin_require_stage198.js`：从WAGame.js精确切取module 18870、87033、82074。
- `analysis/stage198/WAGame_module_18870.js`：provider proxy预热调用。
- `analysis/stage198/WAGame_module_87033.js`：requirePlugin alias解析器。
- `analysis/stage198/WAGame_module_82074_Key_Functions.js`：从82074中摘录provider代理、八个host API wrapper、requireHostModule注入及provider预热函数；完整11KB模块可由提取器重建。
- `analysis/stage198/DDZ_Stage198_Host_Plugin_Loading_Crosswalk.csv`：三个模块职责交叉表。
- `analysis/stage198/DDZ_Stage198_Host_RequirePlugin_Summary.json`：机器可读解析结果。
- `analysis/stage198/Stage198_阶段报告.md`：本报告。

## 6. 进度
| 子任务 | 完成度 |
|---|---:|
| requirePlugin alias查找与错误分支 | 100%静态确认 |
| provider ID与plugin入口路径构造 | 100%静态确认 |
| Game/isolated/OpenData context分支 | 100%静态确认 |
| enableRequireHostModule具体注入对象 | 100%静态确认 |
| provider API代理与预热机制 | 100%静态确认 |
| MiniGameChat运行时appConfig.plugins条目 | 未取得 |
| MiniGameChat provider AppID及plugin.js | 未取得 |
| 微信客户端运行时验证 | 0% |

**总体工程进度维持96%**（工程范围加权估算，不是运行时等价率、源码原貌还原率或最终交付完成率）。

## 7. 下一阶段
Stage199：沿着WAGame module 87033依赖的runtime config对象继续追踪`appConfig.plugins`和`gamePlugins`的装载来源；检查WAServiceMainContext/WAService/AgentContext对插件表的初始化与同步，并将可见的host-provided plugin metadata同Stage179中的firstParty和两份commLib目标对应起来。继续优先寻找MiniGameChat alias的provider ID，不把宿主公共runtime当成插件本体。