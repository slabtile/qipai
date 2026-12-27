# Stage196：微信 AppBrand commLib 的插件与分包加载路径

## 输入与包验证
分析来源为用户给出的固定提交 `bab2278dbf3eaeb8f031ee5f925d27d155a7704e` 中的 `commLib.zip`。该提交与main中的文件blob SHA相同：`8cab99c0437d90b78a622fd96e28e4dc2925a10b`。

外层ZIP 11,091,082 bytes，SHA-256 `2899c1ccbbcbd6875eff1e5d7708ab5aed2082bf48aaf681cca016df34ec4bc2`，CRC通过。内层唯一包为 `commLib/_1123949441_1697.wxapkg`，41,949,027 bytes，SHA-256 `96fcb49ba0b1e61cfd1d257b6184161995dcc76ef3297840b2be5179d5a7ad71`。包头0xBE/0xED，index length 2,956，data length 41,946,057，91个成员；索引、数据长度、边界、不重叠、安全路径校验全部通过，与Stage123的51个业务包SHA-256没有相同项。

它不是斗地主业务分包，而是微信AppBrand公共运行时库：69 JS、9 HTML、4 fpcssb、3 WASM、3 JSON、2 TXT、1 fpiib。没有app.json、game.js、游戏页面或DDZ资源Bundle。

## Runtime版本和WASM
`WAVersion.json`标记version 3.18.3、release、更新时间2026.12.23 17:30:42。启用injectGameContextPlugin、injectAppSeparatedPlugin、lazyCodeLoading2、earlyDispatchSubPkgReady、skyline、gameLive等特性。

3个WASM均通过Node WebAssembly.Module编译：
- WAFlexLayout.wasm：73,085 bytes，9 imports / 370 exports。
- WASclBackend.wasm：1,584,083 bytes，49 / 101；导出大量element_* DOM/布局接口。
- WAGfxEmsc.wasm：118,578 bytes，118 / 46。
这些属于微信布局、Exparser/SCL和图形运行时，并不是斗地主牌型算法实现。

## CodeManager provider与subpackage映射
`WAAgentAppMainContext.js`中的CodeManager（类压缩名fe）提取出21条方法记录，20个唯一方法名，AST 0错误。关键逻辑：
1. `initSubPackagePlugin(config)`先扫描`config.plugins`；显式subpackage立即映射，无subpackage的provider先暂存。
2. 随后扫描`config.subpackages[].plugins`，把同provider重新映射到对应root。
3. 仍未匹配的provider归入主包`__APP__`。
4. `addSubPackagePlugin`同时建立`allPlugins[provider]`及`subPackagePlugins[root][provider]`。
5. `parseProtocol`可处理`plugin://alias/path`并经allPlugins查出实际provider；也支持直接18位provider及plugin-private://。
6. `getPluginRoutePrefix`生成主包`__plugin__/{provider}/`或分包`{root}__plugin__/{provider}/`。
7. `getEntryFiles`读取`WXConfig.separatedPlugins`，按plugin_id、prefix_path和subpackage root构造插件入口；prefix_path为空时使用`__extended__/{plugin_id}/`路径。
这里恢复的是宿主加载机制，不代表本包中包含实际运行时WXConfig.separatedPlugins值。

## Game/OpenData context plugin.js入口
WAServiceMainContext和WAGame中各有Webpack module106及619：
- module106导出createIsolatedGamePlugin、injectGamePlugin、getGamePlugins；按provider/context构造或复用隔离环境，入口为`__plugin__/{provider}/plugin.js`。
- module619针对openDataContext配置插件，预置相应provider的plugin.js入口。
两个文件中的模块ID相同，但属于不同运行上下文，必须分别保留。

## MiniGameChat调用关系
Stage123的`mini_game/game.js`内嵌`unity-sdk/chat.js`，通过`requirePlugin('MiniGameChat', {enableRequireHostModule:true, customEnv:{wx}})`取得default导出，new实例后监听ready/error并保存为`GameGlobal.miniGameChat`。适配层提供9个WXChat*方法；framework/game.js另有WXWASMSDK.WXChat*桥接。

游戏文件尾部的`pluginInfoMap={}`是兜底polyfill，并通过`global.requirePlugin = global.requirePlugin || function(...)`安装，不会覆盖宿主已注入的requirePlugin。因此alias可以由微信宿主在执行游戏代码前映射到真实provider。

## 未闭环项
commLib本身没有MiniGameChat字符串、provider AppID或插件plugin.js。Stage123 app-config的138个subPackages均无plugins子表，gamePlugins只有UnityPlugin、MiniGameCommon、qq-wxa-plugin、MiniGamePCHighPerformance四项。设备目标清单还有两份commLib（`_1123949441_1688.wxapkg`、`_1123949441_1694.wxapkg`）及67份firstParty包未提供。当前仅确认了alias使用层和宿主加载机制，不能猜测MiniGameChat provider。

## 验证限制
69个JS中67个通过Node --check，WAPCAdapterAppIndex.js与WAPCAdapterGameIndex.js两个单文件检查未通过；TypeScript AST对全部69个JS均无parse diagnostics。未做微信客户端运行时加载测试。