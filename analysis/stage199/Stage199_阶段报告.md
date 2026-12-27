# Stage199：provider元数据来源、verifyPlugin验证与分包版本更新链

## 基线与方法
继续使用Stage196取得的commLib 3.18.3运行时。Stage198已恢复WAGame module87033的requirePlugin alias解析。本阶段直接分析：
- WAServiceMainContext.js：3,337,559 bytes，SHA-256 `649b4e6882ab1a39c166ed130a26ec84eb3e3dcdce6c8a467c8dfd03e8cf8347`
- WAGame.js：2,707,739 bytes，SHA-256 `cb45f76a291a1399dfcb033c4a7dbb82162eb12d275938ae19bced815bb2315d`

两份JS都通过TypeScript Compiler API AST解析，0个语法诊断；提取9个完整函数/回调节点。此处读取的是runtime实现代码，不含设备运行时的配置对象或后端返回值。

## 1. 三种标识不能混为一谈

### alias
游戏代码调用 `requirePlugin('MiniGameChat')`。Stage198已确认WAGame module87033用`WXConfig.plugins || WXConfig.gamePlugins`按alias查找配置，然后读取配置里的`provider`和`contexts`。因此alias是调用方使用的逻辑名称。

### provider ID
WAServiceMainContext的`appContactInfo.call_plugin_info`数组以`plugin_id`提供provider ID、内部版本等字段。Service侧把数据写入`jH[plugin_id]`；WAGame侧建立`p_[plugin_id]`。这两张表均以provider ID作key，不以alias作key。

提取的字段：
- `plugin_id`：provider ID。
- `inner_version`：宿主/插件内部版本。
- `plugin_version`：自定义/展示版本。
- `glass_easel_compatible`：若为true，调用环境的兼容性登记接口。

Service侧还会遍历`WXConfig.plugins`，通过`Object.values(plugins).find(entry.provider===plugin_id)`尝试找出配置版本；找不到就标为`specifiedVersion="unknown"`。

### separated plugin ID
`WXConfig.separatedPlugins`记录以`plugin_id`为核心的分离插件入口配置。这里的`plugin_id`也是provider ID，并不是`MiniGameChat`这类alias。

这三层现在已形成可证实的静态关系：
`alias → WXConfig.plugins/gamePlugins[alias].provider → provider metadata / separatedPlugins`。
但当前commLib归档没有实际配置值，尚不能把MiniGameChat alias映射成一个具体AppID。

## 2. Service侧 provider元数据初始化

WAServiceMainContext的`plugin_metadata_bootstrap`在runtime onReady中执行：
1. 读取`appContactInfo?.call_plugin_info`，同时取得`WXConfig.plugins||{}`。
2. 如果call_plugin_info是数组，就对每项以`plugin_id`为key建立`jH[plugin_id]`记录：`version=inner_version`、`customVersion=plugin_version||0`、`specifiedVersion`由plugins表内相同provider项的version确定，找不到则为unknown。
3. 若call_plugin_info不是数组，则退回遍历`WXConfig.plugins`的值，按provider/version建立jH记录。
4. 若某记录的`glass_easel_compatible`为true，则登记该provider的兼容特性。
5. 标记元数据初始化完成；若之前已收到separatedPlugins事件，逐项补处理；然后进入后续批量联系人与插件验证流程。

此外，Service helper `Be(provider)`会从`appContactInfo.call_plugin_info`里按plugin_id查找并返回inner_version；无匹配时返回0。

## 3. verifyPlugin：后端运行状态/签名/域名验证

Service函数`nK`（日志名invokeVerifyPlugin）将`jH`转为请求数组：
`[{provider,inner_version}, ...]`，并生成provider → Boolean(separated)的附加标记表。

随后调用宿主API `verifyPlugin`，超时设置10秒；成功返回的list项会按`plugin_id`更新对应jH记录：
- `banning`
- `running_flag_info` → runningFlag
- `noncestr`、`timestamp`、`host_sign` → hostSign
- `request_domain`
- `upload_domain`
- `download_domain`
- `wsrequest_domain`

其中latest配置在某些分离标记组合下会修正runningFlag；请求失败会按重试间隔再次调用，最终才执行降级处理。

这说明provider是否可运行还会受后台校验和运行标记影响。静态包没有保存这次请求的实际返回值，因此不能推导某个具体provider的当前运行状态、签名或域名。

## 4. separatedPlugins：独立分包入口版本更新

Service的`oK`接收带`separatedPlugins`数组的配置/事件：
- 如果provider元数据尚未完成初始化，则先将条目复制到队列`YH`；
- 初始化完成后，逐项传给`sK`，然后重新安排插件验证。

`sK`以`e.plugin_id`查找`jH[plugin_id]`；如果记录存在且`custom_version`有效，则更新customVersion、inner_version，并设置`separated=true`。部分内部provider还会额外触发刷新。

CodeManager的`getEntryFiles`（Stage196）随后根据provider所在的subpackage root与prefix_path生成入口文件；prefix_path为空时走`__extended__/{provider}/`路径，并会按需读取plugin.json。

因此，`separatedPlugins`不是游戏侧alias表，而是provider级的分离入口与版本状态清单。

## 5. WAGame侧 provider联系人及网络域名

WAGame的`m_()`同样以`appContactInfo.call_plugin_info`为首选来源，为每个plugin_id建立provider记录；若该数组不可用，则遍历`WXConfig.plugins`中的provider与version。

WAGame的`v_()`再调用`batchGetContact`，以provider IDs请求联系人/插件详情。如果结果含`plugin_list[0]`，它会把PluginNetWork里的RequestDomain、UploadDomain、DownloadDomain、WsRequestDomain、TCPDomain分别写入该provider的domains对象。

Service侧verifyPlugin和WAGame侧batchGetContact是两个不同数据源/流程：前者负责运行标记、签名和域名更新；后者补充联系信息与网络域名配置。不能把二者的响应混为同一个插件表。

## 6. 三条配置读取路径的优先顺序不同

本阶段核对到：
- WAGame requirePlugin resolver：`plugins || gamePlugins`。
- Service provider metadata fallback：`plugins || {}`。
- Service game/openData plugin context preload：`gamePlugins || plugins || {}`。

这些是不同代码路径，不会自动合并两个map；如果两张表同时存在且内容不同，各路径可能观察到不同的表。报告保留源码本身的优先级，不把它们规整成一个假想的统一配置。

## 7. 对MiniGameChat的结论

现在可以确认：
1. 游戏侧使用alias `MiniGameChat`（Stage197）。
2. WAGame宿主按alias查找运行时plugins/gamePlugins映射，并从条目读取provider ID（Stage198）。
3. Service/WAGame再按provider ID构造版本、运行状态、签名、域名和分离入口记录（Stage199）。
4. 当前commLib只有这些运行机制，没有实际的`appContactInfo.call_plugin_info`内容，没有运行时`WXConfig.plugins`或`separatedPlugins`值，也没有MiniGameChat的provider ID/plugin.js。
5. Stage123静态gamePlugins仍仅有四项且不含MiniGameChat；但不能仅凭此认定运行时alias一定不存在，因为运行时WXConfig可由宿主提供。

所以provider依旧未闭环；本阶段没有猜测或填入一个AppID。

## 8. GitHub增量产物
- `tools/wxapkg/extract_runtime_provider_metadata_stage199.js`：复现两份runtime JS的AST提取。
- `analysis/stage199/WAServiceMainContext_*.js`：Service侧6个函数/回调原文。
- `analysis/stage199/WAGame_*.js`：WAGame侧3个函数原文。
- `analysis/stage199/DDZ_Stage199_Provider_Metadata_Method_Index.csv`：9项原始代码节点的来源、offset、大小和hash。
- `analysis/stage199/DDZ_Stage199_Provider_Metadata_Crosswalk.csv`：alias/provider/provider metadata/separatedPlugins/入口路径交叉表。
- `analysis/stage199/DDZ_Stage199_Machine_Summary.json`：机器可读结果。
- `analysis/stage199/Stage199_阶段报告.md`：本报告。

## 9. 进度
| 子任务 | 进度 |
|---|---:|
| alias到provider读取规则（Stage198） | 100%静态确认 |
| call_plugin_info字段/schema | 100%静态确认 |
| Service provider map初始化 | 100%静态确认 |
| verifyPlugin请求与回填字段 | 100%静态确认 |
| separatedPlugins队列/版本更新 | 100%静态确认 |
| WAGame batchGetContact域名填充 | 100%静态确认 |
| MiniGameChat实际provider值 | 未取得 |
| 运行时verifyPlugin响应 | 未取得 |
| 微信实际运行时加载验收 | 0% |

**总体工程进度维持96%**（工程范围加权估算，不是运行时等价率、源码原貌还原率或最终交付完成率）。

## 10. 未完成事项
1. 取得剩余commLib包`_1123949441_1688.wxapkg`及`_1123949441_1694.wxapkg`，比较3.18.3以外版本的provider/alias注册和分离配置差异。
2. 取得67个firstParty包，定位实际provider包内容、plugin.json和plugin.js。
3. 还原runtime`appContactInfo.call_plugin_info`及`WXConfig.plugins/separatedPlugins`在设备上的真实值；当前静态包只有代码和字段结构。
4. 对照MiniGameChat alias的加载异常/ready事件进行微信端验证，确认插件是否实际启动。
5. 继续分析firstParty/commLib版本之间的provider差异，不要将AppBrand公共runtime代码误归类为斗地主源码。

## 下一阶段
**Stage200：**对Stage179精确清单里的3个commLib、67个firstParty目标建立可验证的包名/hash/版本/索引差异工具；先充分检查当前已取得commLib_1697是否存在内嵌的plugin registry或runtime injection配置线索，再把缺失项整理为设备端定向采集清单。不要重扫已完整归档的general 51包。