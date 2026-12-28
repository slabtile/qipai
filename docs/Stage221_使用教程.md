# Stage221 工具包详细使用教程

Stage221 是**离线分析器**，本身不从手机采集数据。完整流程是：Stage220 测试包在微信中采集宿主的 AsyncLoadEventHook 参数，Stage221 再把采集 JSON 与 191 条 PurePB 事件静态监听基线做交叉分析。

## 1. 电脑准备与自检

使用 Windows 10/11，安装 Python 3.10+。分析器只依赖 Python 标准库，不需要 pip 安装第三方包。

下载并解压 DDZ_Stage221_AsyncLoad_PurePB_Analyzer_Kit.zip，例如解压到 D:\DDZ\Stage221。确认以下文件存在：

- tools\analyze_stage220_async_load_capture.py
- tools\test_stage221_analyzer.py
- inputs\DDZ_Stage218_PurePB_Network_Listener_Coverage_191.csv
- fixtures\Stage220_Synthetic_Capture.json

打开 PowerShell，执行：

    cd D:\DDZ\Stage221
    py -3 --version
    py -3 .\tools\test_stage221_analyzer.py

测试应显示 passed 和 purepb_rows=191。这里使用的是合成 fixture，只能证明分析器能运行，不能作为真实游戏结论。

## 2. 手机采集：先备份再替换

下载并解压 Stage220 的组合测试 ZIP：ddz_stage220_config810_async_load_capture_test.zip。里面的 general 目录应有两份目标文件：

- _-1565087784_481.wxapkg：新增 Stage220 异步资源依赖采集钩子的 ModuleInGameBase。
- _1252569603_481.wxapkg：保留 Stage204 配置 810 采集钩子的 GameBase。

必须同时替换两份。你此前确认的微信缓存目录是：

    /data/data/com.tencent.mm/MicroMsg/appbrand/pkg/general/

先强制停止微信：

    adb shell su -c 'am force-stop com.tencent.mm'

检查目录与包名：

    adb shell su -c 'ls -l /data/data/com.tencent.mm/MicroMsg/appbrand/pkg/general/'

先备份两份原包到手机 SD 卡：

    adb shell su -c 'mkdir -p /sdcard/DDZ_Stage220_Original_Backup'
    adb shell su -c 'cp -p /data/data/com.tencent.mm/MicroMsg/appbrand/pkg/general/_-1565087784_481.wxapkg /sdcard/DDZ_Stage220_Original_Backup/'
    adb shell su -c 'cp -p /data/data/com.tencent.mm/MicroMsg/appbrand/pkg/general/_1252569603_481.wxapkg /sdcard/DDZ_Stage220_Original_Backup/'

把电脑解压出的 general 文件夹传到手机：

    adb push .\general /sdcard/DDZ_Stage220_Test/

替换前用 stat 记录两个原文件的 UID、GID、权限数字：

    adb shell su -c 'stat -c "%n %u:%g %a" /data/data/com.tencent.mm/MicroMsg/appbrand/pkg/general/_-1565087784_481.wxapkg /data/data/com.tencent.mm/MicroMsg/appbrand/pkg/general/_1252569603_481.wxapkg'

然后复制测试包：

    adb shell su -c 'cp /sdcard/DDZ_Stage220_Test/general/_-1565087784_481.wxapkg /data/data/com.tencent.mm/MicroMsg/appbrand/pkg/general/_-1565087784_481.wxapkg'
    adb shell su -c 'cp /sdcard/DDZ_Stage220_Test/general/_1252569603_481.wxapkg /data/data/com.tencent.mm/MicroMsg/appbrand/pkg/general/_1252569603_481.wxapkg'

复制后，将每个文件的 UID:GID 和权限数字恢复为刚才记录的原值；不要照抄示例占位值。再次 stat 核对。原始 ddz.zip 不要覆盖或修改。

## 3. 触发运行时采集并导出

启动微信，打开斗地主小游戏，至少进入一次实际对局/游戏场景，确保 ModuleInGameBase 加载并执行 SetLoadDefs。完成资源初始化后退出小游戏，再完全退出微信。

Stage220 文件写在小游戏的 wx.env.USER_DATA_PATH 下，物理路径由微信运行时决定，不是固定的 general 目录。可用 Root 文件管理器在 /data/data/com.tencent.mm 下搜索，或用：

    adb shell su -c 'find /data/data/com.tencent.mm -type f -name "DDZ_Stage220_AsyncLoadEventHook_Capture.json" 2>/dev/null'

找到后复制到 /sdcard/Download/：

    cp '/实际找到的完整路径/DDZ_Stage220_AsyncLoadEventHook_Capture.json' /sdcard/Download/
    chmod 644 /sdcard/Download/DDZ_Stage220_AsyncLoadEventHook_Capture.json

再拉回电脑：

    adb pull /sdcard/Download/DDZ_Stage220_AsyncLoadEventHook_Capture.json .\

同一 USER_DATA_PATH 下还应检查并导出以下两个 Stage204 文件，它们用于恢复 32014156 语音包的真实配置：

- GameDecorationNewCfg_H5_810.json
- GameDecorationNewCfg_H5_810.capture.json

采集结束后，先停止微信，再用 DDZ_Stage220_Original_Backup 中两份原始 WXAPKG 覆盖回 general 目录，并核对原文件权限/所有者。若测试包导致小游戏无法启动，立即执行恢复，不要继续使用修改包。

## 4. 使用真实 JSON 运行 Stage221

把真实采集 JSON 放在电脑，例如 D:\DDZ\captures\。在工具包目录执行：

    cd D:\DDZ\Stage221
    py -3 .\tools\analyze_stage220_async_load_capture.py --capture-json "D:\DDZ\captures\DDZ_Stage220_AsyncLoadEventHook_Capture.json" --coverage-csv ".\inputs\DDZ_Stage218_PurePB_Network_Listener_Coverage_191.csv" --out-dir ".\real_capture_output"

成功后生成：

- real_capture_output\DDZ_Stage221_PurePB_AsyncLoad_Gate_Crosswalk.csv：191 个事件逐项交叉表。
- real_capture_output\DDZ_Stage221_Machine_Summary.json：汇总数字、内部 ID 范围检查和非 PurePB 事件清单。

重点检查摘要里的 static_direct_listener_count、purepb_events_with_async_resource_gate、purepb_events_with_gate_but_no_static_listener、purepb_events_without_static_listener_or_gate、generated_internal_ids_out_of_range_count 和 dependency_event_ids_not_in_purepb_schema。

## 5. 四种分类的正确解释

- static_listener_only：有静态网络 listener，当前采集没显示异步资源门控。
- static_listener_and_async_gate：有静态 listener，也被异步资源门控命中。
- async_gate_only_no_static_business_listener：有异步资源门控证据，但没有静态直接业务 listener。
- no_static_or_captured_async_gate_evidence：当前两种证据都未命中。

**异步资源门控命中只证明资源加载依赖/拦截关系，不证明业务 handler 读取了消息 payload。** 必须继续追 generated internal event 的回调和实际字段读取。

## 6. 结果回传

请一并提供原始 DDZ_Stage220_AsyncLoadEventHook_Capture.json、Stage221 生成的 CSV 和 JSON，以及 Stage204 的配置 810 JSON 和 capture manifest。不要手动改字段名、事件 ID 或数组内容。

如果输出不是 191 行，或报告提示输入格式不正确，请保留原始文件并回传错误文本，不要修改 CSV 结构。
