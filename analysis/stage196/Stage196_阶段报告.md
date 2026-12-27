# Stage196：commLib 微信运行时分包解析及 MiniGameChat 加载路径推进

## 基线
按用户给出的固定GitHub提交 bab2278dbf3eaeb8f031ee5f925d27d155a7704e 读取 commLib.zip，并确认main上blob SHA相同。第123阶段完整工程仍为基线，本阶段只提交新增解析和差异证据，不覆盖完整归档。

## 输入包
- 外层ZIP：11,091,082 bytes，SHA-256 2899c1ccbbcbd6875eff1e5d7708ab5aed2082bf48aaf681cca016df34ec4bc2，CRC通过。
- 唯一内层成员：commLib/_1123949441_1697.wxapkg。
- 内层WXAPKG：41,949,027 bytes，SHA-256 96fcb49ba0b1e61cfd1d257b6184161995dcc76ef3297840b2be5179d5a7ad71。
- WXAPKG头标记0xBE/0xED，index length 2,956，data length 41,946,057，91个成员；索引长度、数据长度、路径安全唯一、边界/重叠检查全部通过。
- 与Stage123原始51个业务WXAPKG逐个SHA-256比较，0个匹配。

## 包类型和运行时版本
该文件不是斗地主业务分包，而是微信AppBrand公共运行时包：没有app.json、game.js、业务页面或斗地主资源Bundle。91个成员包括69 JS、9 HTML、4 fpcssb、3 WASM、3 JSON、2 TXT和1 fpiib。
WAVersion.json标注3.18.3、release、更新时间2026.12.23 17:30:42；启用injectGameContextPlugin、injectAppSeparatedPlugin、lazyCodeLoading2、earlyDispatchSubPkgReady、skyline和gameLive等功能。WABuiltinLibs.json清单all=77、ios=4、pc=9、devtool=1、android=0，合计91。
三个WASM均通过Node WebAssembly.Module编译：WAFlexLayout 73,085 bytes (9 imports/370 exports)，WASclBackend 1,584,083 bytes (49/101，element_*接口)，WAGfxEmsc 118,578 bytes (118/46)。这些是微信布局、Exparser/SCL及图形运行时，不是斗地主牌型算法实现。

## 插件与分包加载机制
在WAAgentAppMainContext.js的CodeManager类中用TypeScript AST提取21条方法记录（20个唯一方法名，setInitialSubPackage在两个class中各出现一次），0个AST解析错误。关键逻辑：
1. initSubPackagePlugin(config)先读config.plugins；显式subpackage直接绑定，未指定subpackage的provider暂存。
2. 再读config.subpackages[].plugins；相同provider若出现在某个subpackage，则绑定到该root；剩余provider放主包__APP__。
3. addSubPackagePlugin维护allPlugins(provider→info)和subPackagePlugins(root→provider)。
4. parseProtocol支持plugin://alias/path、直接18位provider、plugin-private://等协议；alias经allPlugins解析成真实provider。
5. getPluginSubPackage返回provider所在subpackage；getPluginRoutePrefix生成__plugin__/{provider}/或{subpackageRoot}__plugin__/{provider}/。
6. getEntryFiles读取WXConfig.separatedPlugins，以plugin_id和prefix_path选择插件入口；prefix_path为空时进入__extended__/{plugin_id}/路径。

WAServiceMainContext.js与WAGame.js都包含Webpack module106/619：
- module106处理isolated game plugin、gameContext和openDataContext的plugin.js注入；路径为__plugin__/{provider}/plugin.js。
- module619处理openDataContext，并为声明openDataContext的provider预置plugin.js入口。

这里恢复了微信宿主如何加载插件、如何将provider映射到分包root；没有取得实际WXConfig.separatedPlugins运行时值。

## 与MiniGameChat的调用证据
Stage123主包mini_game/game.js嵌入unity-sdk/chat.js。createMiniGameChat()调用requirePlugin('MiniGameChat', { enableRequireHostModule:true, customEnv:{wx} })，取得default后new MiniGameChat(options)，检查on方法，等待ready并保存到GameGlobal.miniGameChat，转挂缓存事件监听。
适配层暴露9个接口：WXChatCreate、WXChatHide、WXChatShow、WXChatClose、WXChatOpen、WXChatSetTabs、WXChatOff、WXChatOn、WXChatSetSignature。framework/game.js另有WXChat WASM/JS bridge glue。
游戏game.js尾部pluginInfoMap={}仅是兜底polyfill，并以global.requirePlugin = global.requirePlugin || function(...)方式安装，不覆盖已存在的微信宿主requirePlugin。因此alias/provider映射有可能由宿主提前注入。

## Provider未闭环
Stage123 app-config有138个subpackage root，但每项只有name/root，没有plugins子表；gamePlugins只有UnityPlugin、MiniGameCommon、qq-wxa-plugin、MiniGamePCHighPerformance四项。MiniGameChat不在四项中。commLib包本身没有MiniGameChat插件本体、provider ID或对应plugin.js。
Stage179清单中有三份commLib：本次已取得1697，另有1688、1694未提供；另有67个firstParty包未取得。因此不能仅凭当前runtime代码把MiniGameChat映射到某个provider AppID。

## GitHub增量
新增解析工具：
- tools/wxapkg/parse_commlib_runtime_package.py
- tools/wxapkg/extract_commlib_runtime_flow.js

新增索引/报告：
- DDZ_Stage196_commLib_Compact_File_Index.csv
- DDZ_Stage196_WASM_Inventory.csv
- DDZ_Stage196_GamePlugin_Config.csv
- DDZ_Stage196_JS_Syntax_QA.json
- DDZ_Stage196_Machine_Summary.json
- DDZ_commLib_Runtime_Method_Index.csv
- DDZ_Stage196_Runtime_Plugin_Loading_Flow.md
- Stage196_阶段报告.md

69个JS中67个通过Node --check，两个WAPCAdapter*Index.js未通过单文件检查；但全部69个TypeScript AST parse diagnostics为0。本阶段没有把Node检查失败误报为包损坏。
没有执行微信客户端运行时验证。

## 进度
| 子任务 | 完成度 |
|---|---:|
| 外层ZIP/WXAPKG解析 | 100%（91文件、0错误） |
| 与Stage123业务包哈希比对 | 100%（0重复） |
| 3个WASM编译检查 | 100% |
| CodeManager plugin/provider/subpackage静态机制 | 100%（21方法） |
| Game/OpenData plugin.js入口模块 | 100%静态提取 |
| MiniGameChat调用适配层 | 100%定位 |
| MiniGameChat provider/AppID | 未完成 |
| 另2个commLib包 | 0%（待补采） |
| 67个firstParty包 | 0%（待补采） |
| 微信运行时验收 | 0% |

总体工程进度维持96%（工程范围加权估算，不是运行时等价率、源码保真率或最终交付完成率）。

## 下一阶段 Stage197
从现有51个业务包、4个plugin包和app-config继续追踪MiniGameChat alias是否通过宿主动态配置注册；并按Stage179精确清单准备剩余2个commLib和67个firstParty包索引，优先查找provider、plugin.json和plugin.js。
