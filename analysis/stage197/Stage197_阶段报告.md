# Stage197：MiniGameChat 游戏侧适配器与 Unity/WASM 桥接还原

## 基线及输入
本阶段沿用第123阶段完整工程和Stage196的微信AppBrand运行时分析。解析对象是 `mini_game/game.js` 的 `unity-sdk/chat.js`、`mini_game/framework/game.js` 的WASM glue，以及它们在主bundle中的依赖。TypeScript AST解析主脚本与framework脚本均为0个parse diagnostics。

## 1. 九个游戏侧公开接口
`unity-sdk/chat.js`的默认导出对象提供9个方法：
- `WXChatCreate(optionsStr)`：调用formatJsonStr解析配置，再创建单例。传给插件构造器的字段是x、y、logoUrl、movable、enableSnap、scale，并固定autoShow=false。
- `WXChatHide()`、`WXChatShow(optionsStr)`、`WXChatClose()`、`WXChatOpen(key)`：转调实例相应API；Show只传x/y，Open空值回退空字符串。
- `WXChatSetTabs(keysStr)`：空值回退'[]'，JSON.parse后调用setTabs。
- `WXChatOff(eventType)`：逐个注销该事件类型保存在onList中的全部callback，并清空该组。
- `WXChatOn(eventType)`：生成20位随机callback ID；回调把插件数据转成JSON并回传Unity；把callback存入onList，在实例存在时立即订阅。
- `WXChatSetSignature(signature)`：调用setChatSignature({signature})。

## 2. 插件实例生命周期
Create先调用 `requirePlugin('MiniGameChat',{enableRequireHostModule:true,customEnv:{wx}})` 并读取default导出。若已有instance则不重复构造；否则new MiniGameChat(options)，检查其on方法，监听ready和error。ready后将实例写入GameGlobal.miniGameChat、转挂此前缓存的事件监听、emit('ready')并执行回调。构造函数在ready前返回一个uid；创建失败时会记录错误并返回空字符串。

## 3. Unity事件回传
`WXChatOn`的插件回调生成JSON：`{eventType,result}`，随后执行 `_moduleHelper.default.send('OnWXChatCallback',resStr)`。`module-helper.js`最终调用 `GameGlobal.Module.SendMessage(MODULE_NAME,method,str)`；`conf.js`将MODULE_NAME设为 `WXSDKManagerHandler`。故Unity回调目标精确为 `WXSDKManagerHandler.OnWXChatCallback`。

## 4. WASM/JS桥接层
framework/game.js恢复了九个`_WXChat*`桥接函数，统一调用`window.WXWASMSDK.WXChat*`。字符串参数由`_WXPointer_stringify_adaptor`转为JS字符串。Create额外把JS返回字符串用lengthBytesUTF8、_malloc、stringToUTF8写回WASM内存并返回指针。该层只证实游戏framework到WXWASMSDK的桥接，不证实宿主provider实现。

## 5. pluginInfoMap兜底的重要含义
main game.js有`pluginInfoMap={}`及`global.requirePlugin = global.requirePlugin || function(...)`。它只在host requirePlugin不存在时才安装；所以它不会覆盖微信宿主预先注入的requirePlugin。这解释了alias可能通过宿主动态注入，但不能证明具体provider ID。

## 6. Provider仍未闭环
Stage123 app-config只有四个gamePlugins，138个subpackage都无plugins映射；MiniGameChat不在四个静态provider中。Stage196的commLib_1697是微信runtime，不含MiniGameChat provider/plugin.js。设备目标清单还有另两份commLib（_1123949441_1688.wxapkg、_1123949441_1694.wxapkg）和67份firstParty未提供。当前不猜测provider。

## 7. GitHub增量产物
- `tools/wxapkg/extract_minigamechat_adapter_stage197.js`
- `analysis/stage197/DDZ_Stage197_MiniGameChat_Adapter_Methods.csv`
- `analysis/stage197/DDZ_Stage197_MiniGameChat_Framework_Bridge_Methods.csv`
- `analysis/stage197/DDZ_Stage197_MiniGameChat_Adapter_Method_Bodies.json`
- `analysis/stage197/DDZ_Stage197_MiniGameChat_Framework_Bridge_Bodies.json`
- `analysis/stage197/DDZ_Stage197_MiniGameChat_Dependencies.csv`
- `analysis/stage197/DDZ_Stage197_MiniGameChat_Adapter_Summary.json`
- `analysis/stage197/Stage197_阶段报告.md`

## 8. 进度
| 子任务 | 完成度 |
|---|---:|
| MiniGameChat alias调用点和require选项 | 100% |
| 游戏侧9个适配接口 | 100%（9/9） |
| Framework 9个WASM桥接接口 | 100%（9/9） |
| Unity Module.SendMessage回传 | 100%静态确认 |
| 单例/ready/error/事件缓存 | 100%静态确认 |
| 宿主实际provider ID及plugin.js | 未完成 |
| 微信客户端运行时测试 | 0% |

**总体工程进度维持96%**（工程范围加权估算，不是运行时等价率、源码原貌还原率或最终交付完成率）。

## 9. 下一阶段
Stage198：继续检查其余两份commLib和67份firstParty包的缓存来源，建立alias→provider→plugin.js→subpackage root证据链；优先解析plugin.json、WXConfig.separatedPlugins、firstParty provider清单。