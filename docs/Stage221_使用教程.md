# Stage221 完整使用教程（从微信采集到 191 个 PurePB 事件交叉表）

## 一、先理解这套工具分别做什么

Stage221 本身是**离线分析器**，不负责从手机里抓取数据。真实链路分为两部分：

1. **Stage220 测试包负责采集**：在目标小游戏运行时，读取 `AsyncLoadEventHook.SetLoadDefs()` 的宿主参数，写出 `DDZ_Stage220_AsyncLoadEventHook_Capture.json`。
2. **Stage221 分析器负责比对**：把手机导出的 JSON 与随工具包附带的 191 条 PurePB 网络监听基线 CSV 比较，生成 191 行交叉表和统计 JSON。

工具包中的 `fixtures/Stage220_Synthetic_Capture.json` 是模拟数据，只用于检查分析器能否工作，**绝不是手机采集结果**。不要把它作为真实结论。

## 二、电脑端准备

建议在 Windows 10/11 操作。分析器只使用 Python 标准库，不需要安装 pandas、protobuf、Acorn 等第三方依赖。

1. 下载 `DDZ_Stage221_AsyncLoad_PurePB_Analyzer_Kit.zip`。
2. 使用 7-Zip 或 Windows“全部解压”解压到一个短路径，例如：`D:\DDZ\Stage221\`。
3. 确认目录中至少存在：
   - `tools\analyze_stage220_async_load_capture.py`
   - `tools\test_stage221_analyzer.py`
   - `inputs\DDZ_Stage218_PurePB_Network_Listener_Coverage_191.csv`
   - `fixtures\Stage220_Synthetic_Capture.json`
4. 安装 Python 3.10 或更新版本，并在 CMD / PowerShell 中执行：

```powershell
py -3 --version
```

能显示 Python 3 版本号即可。若 Windows 没有 `py` 命令，可改用 `python --version`，后续命令中的 `py -3` 相应替换为 `python`。

## 三、先做一次离线自检（不需要手机）

打开 PowerShell：

```powershell
cd D:\DDZ\Stage221
py -3 .\tools\test_stage221_analyzer.py
```

正常结果应包含：

```json
{
  "test": "passed",
  "purepb_rows": 191
}
```

这个测试会读取工具包内的合成 fixture，并确认三种情况：静态监听加异步门控、只有异步门控、以及一个不属于 191 个 PurePB schema 的宿主事件。此步只证明分析器可运行。

也可以手动用合成 fixture 运行一次完整命令：

```powershell
py -3 .\tools\analyze_stage220_async_load_capture.py `
  --capture-json .\fixtures\Stage220_Synthetic_Capture.json `
  --coverage-csv .\inputs\DDZ_Stage218_PurePB_Network_Listener_Coverage_191.csv `
  --out-dir .\synthetic_output
```

输出目录会有：

- `DDZ_Stage221_PurePB_AsyncLoad_Gate_Crosswalk.csv`
- `DDZ_Stage221_Machine_Summary.json`

## 四、手机端采集真实 JSON（需要 Root）

### 4.1 下载并解压 Stage220 测试包

下载 `ddz_stage220_config810_async_load_capture_test.zip`，在电脑上解压。该 ZIP 中应有 `general` 目录，目标文件为：

- `general\_-1565087784_481.wxapkg`：加入 Stage220 异步事件依赖采集钩子的 ModuleInGameBase。
- `general\_1252569603_481.wxapkg`：保留 Stage204 配置 810 采集钩子的 GameBase。

两份都要一起替换，不能只替换第一份，否则会缺少 Stage204 配置 810 采集功能。不要把测试 ZIP 改名后覆盖原始 `ddz.zip`。

### 4.2 备份原始缓存包

先完全退出微信，或执行：

```powershell
adb shell su -c 'am force-stop com.tencent.mm'
```

你此前确认的目标缓存目录是：

`/data/data/com.tencent.mm/MicroMsg/appbrand/pkg/general/`

先查看实际文件名：

```powershell
adb shell su -c 'ls -l /data/data/com.tencent.mm/MicroMsg/appbrand/pkg/general/'
```

确认目录中存在 `_ -1565087784_481.wxapkg`（文件名中没有空格，正确名称为 `_-1565087784_481.wxapkg`）和 `_1252569603_481.wxapkg`。如果实际名称不同，先不要替换，先核对包 ID。

建立备份目录并保存原件：

```powershell
adb shell su -c 'mkdir -p /sdcard/DDZ_Stage220_Original_Backup'
adb shell su -c 'cp -p /data/data/com.tencent.mm/MicroMsg/appbrand/pkg/general/_-1565087784_481.wxapkg /sdcard/DDZ_Stage220_Original_Backup/'
adb shell su -c 'cp -p /data/data/com.tencent.mm/MicroMsg/appbrand/pkg/general/_1252569603_481.wxapkg /sdcard/DDZ_Stage220_Original_Backup/'
```

确认备份存在且不是 0 字节：

```powershell
adb shell su -c 'ls -l /sdcard/DDZ_Stage220_Original_Backup/'
```

### 4.3 把两份测试包传到手机

把电脑解压出的 `general` 文件夹复制到手机：

```powershell
adb push .\general /sdcard/DDZ_Stage220_Test/
```

然后检查：

```powershell
adb shell ls -l /sdcard/DDZ_Stage220_Test/general/
```

应看到上面列出的两个 WXAPKG 文件。若 ADB 连接不可用，也可以用文件管理器把这两个文件复制到同一 SD 卡目录。

### 4.4 替换前记录权限，再替换

Android 应用私有目录的文件所有者/权限必须正确。先记录原始文件属性：

```powershell
adb shell su -c 'stat -c "%n %u:%g %a" /data/data/com.tencent.mm/MicroMsg/appbrand/pkg/general/_-1565087784_481.wxapkg /data/data/com.tencent.mm/MicroMsg/appbrand/pkg/general/_1252569603_481.wxapkg'
```

然后由 root 复制测试包到原位置：

```powershell
adb shell su -c 'cp /sdcard/DDZ_Stage220_Test/general/_-1565087784_481.wxapkg /data/data/com.tencent.mm/MicroMsg/appbrand/pkg/general/_-1565087784_481.wxapkg'
adb shell su -c 'cp /sdcard/DDZ_Stage220_Test/general/_1252569603_481.wxapkg /data/data/com.tencent.mm/MicroMsg/appbrand/pkg/general/_1252569603_481.wxapkg'
```

复制后，将文件所有者和权限恢复为刚才记录的原值。可用 `chown UID:GID 文件` 和 `chmod 模式 文件` 完成，例如：

```powershell
adb shell su -c 'chown 原UID:原GID /data/data/com.tencent.mm/MicroMsg/appbrand/pkg/general/_-1565087784_481.wxapkg'
adb shell su -c 'chmod 原权限数字 /data/data/com.tencent.mm/MicroMsg/appbrand/pkg/general/_-1565087784_481.wxapkg'
```

第二个文件也执行相同操作，使用它自己的原 UID、GID、权限。**不要照抄示例中的占位字样**。替换后再次 `stat`，确认属性与原文件一致。

### 4.5 触发采集

1. 启动微信，打开原斗地主小游戏。
2. 正常进入一次实际对局/游戏场景，让 `ModuleInGameBase` 完成加载和 `SetLoadDefs()` 初始化；仅停留在微信首页不够。
3. 等待游戏资源加载完毕，再返回微信。
4. 完全退出微信后，用 Root 文件管理器搜索以下文件名：
   - `DDZ_Stage220_AsyncLoadEventHook_Capture.json`
   - `GameDecorationNewCfg_H5_810.json`
   - `GameDecorationNewCfg_H5_810.capture.json`

Stage220 JSON 位于小游戏的 `wx.env.USER_DATA_PATH` 下，物理路径由微信运行时决定，不应预设成 `general` 目录。也可用 Root shell 搜索：

```sh
find /data/data/com.tencent.mm -type f -name 'DDZ_Stage220_AsyncLoadEventHook_Capture.json' 2>/dev/null
```

找到后先检查文件大小和修改时间，不能是 0 字节。用 Root 文件管理器复制到 `/sdcard/Download/`。ADB 方式可在 root shell 中执行：

```sh
cp '/找到的实际路径/DDZ_Stage220_AsyncLoadEventHook_Capture.json' /sdcard/Download/
chmod 644 /sdcard/Download/DDZ_Stage220_AsyncLoadEventHook_Capture.json
```

再在电脑执行：

```powershell
adb pull /sdcard/Download/DDZ_Stage220_AsyncLoadEventHook_Capture.json .\
```

同样把配置 810 的两个文件复制出来。它们有助于继续还原 `32014156` 动态语音包，但不是运行 Stage221 分析器的必需输入。

### 4.6 恢复原始 WXAPKG（重要）

采集结束后，先强制停止微信，再把备份原件恢复：

```powershell
adb shell su -c 'am force-stop com.tencent.mm'
adb shell su -c 'cp -p /sdcard/DDZ_Stage220_Original_Backup/_-1565087784_481.wxapkg /data/data/com.tencent.mm/MicroMsg/appbrand/pkg/general/_-1565087784_481.wxapkg'
adb shell su -c 'cp -p /sdcard/DDZ_Stage220_Original_Backup/_1252569603_481.wxapkg /data/data/com.tencent.mm/MicroMsg/appbrand/pkg/general/_1252569603_481.wxapkg'
```

再次核对权限/所有者。如果小游戏启动失败，立即恢复原始文件，不要继续使用测试包。原始 `ddz.zip` 从始至终不需要修改。

## 五、用真实采集结果运行 Stage221

把从手机导出的 `DDZ_Stage220_AsyncLoadEventHook_Capture.json` 放到电脑，例如 `D:\DDZ\captures\`。回到 Stage221 工具包目录执行：

```powershell
cd D:\DDZ\Stage221
py -3 .\tools\analyze_stage220_async_load_capture.py `
  --capture-json "D:\DDZ\captures\DDZ_Stage220_AsyncLoadEventHook_Capture.json" `
  --coverage-csv ".\inputs\DDZ_Stage218_PurePB_Network_Listener_Coverage_191.csv" `
  --out-dir ".\real_capture_output"
```

命令成功后会生成：

- `real_capture_output\DDZ_Stage221_PurePB_AsyncLoad_Gate_Crosswalk.csv`
- `real_capture_output\DDZ_Stage221_Machine_Summary.json`

交叉表应有 **191 条事件记录**。机器摘要中会显示：

- `static_direct_listener_count`：静态源码中有直接网络监听器的事件数；当前基线是 7。
- `purepb_events_with_async_resource_gate`：真实采集显示进入异步资源依赖门控的 PurePB 事件数。
- `purepb_events_with_gate_but_no_static_listener`：有资源门控证据、但没有直接静态业务监听器的事件数。
- `purepb_events_without_static_listener_or_gate`：当前两种证据都未命中的事件数。
- `generated_internal_ids_out_of_range_count`：内部生成事件 ID 超出宿主提供范围的数量，正常应为 0。
- `dependency_event_ids_not_in_purepb_schema`：宿主依赖列表中不在这 191 个 PurePB schema 内的事件 ID，必须保留供后续分析。

## 六、如何正确解释结果

四种分类的含义：

| 分类 | 含义 |
|---|---|
| `static_listener_only` | 已有静态网络监听器；当前采集没显示异步资源门控命中。 |
| `static_listener_and_async_gate` | 有静态网络监听器，同时进入异步资源门控。 |
| `async_gate_only_no_static_business_listener` | 进入了异步资源门控，但静态包中没有直接业务监听器。可能是资源解锁/拆分事件，不能据此断言业务代码读取了 payload。 |
| `no_static_or_captured_async_gate_evidence` | 当前静态监听和这一次运行时采集都没有命中。不能等同于“协议不存在”或“消息无用途”。 |

**最重要的限制：异步资源门控命中只证明资源加载依赖/拦截关系，不证明业务 handler 消费了消息字段。** 后续仍需追踪 generated internal event 的回调和实际 payload 读取。

## 七、把结果交回还原工程

请把以下文件一起提供：

1. 原始 `DDZ_Stage220_AsyncLoadEventHook_Capture.json`；
2. `DDZ_Stage221_PurePB_AsyncLoad_Gate_Crosswalk.csv`；
3. `DDZ_Stage221_Machine_Summary.json`；
4. `GameDecorationNewCfg_H5_810.json`；
5. `GameDecorationNewCfg_H5_810.capture.json`。

若暂时只能导出一部分，优先提供第 1 项和第 4 项。不要修改 JSON 的字段名、事件 ID 或数组内容。

## 八、常见问题

- **提示找不到 `event_id` 列：** 检查 `--coverage-csv` 是否指向工具包里的 `inputs\DDZ_Stage218_PurePB_Network_Listener_Coverage_191.csv`，不要拿其它阶段的 CSV 替换。
- **提示不是 Stage220 capture：** 确认传入的是 `DDZ_Stage220_AsyncLoadEventHook_Capture.json`，顶层应有 `stage: 220` 和 `capture_type: AsyncLoadEventHook.SetLoadDefs`。
- **输出不是 191 行：** 不要手动改 CSV；把生成的摘要和输入文件交回检查版本/完整性。
- **手机里搜不到 JSON：** 确认测试包确实替换了两个目标 WXAPKG，微信已完全重启，并且已进入实际游戏场景。检查文件搜索范围是否覆盖 `/data/data/com.tencent.mm`。仍没有时恢复原包并反馈日志，不要反复覆盖缓存。
- **游戏启动失败：** 立即强制停止微信，恢复两份原始 WXAPKG 备份，并核查文件 UID/GID/权限。

---

**当前真实采集状态：** Stage220 测试包和 Stage221 分析器均已完成静态/合成测试，但尚未取得真实微信导出 JSON。工具包自带的 synthetic fixture 不可用作真实协议还原结论。