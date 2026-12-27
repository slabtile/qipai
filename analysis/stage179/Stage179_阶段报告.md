# Stage179：QuickChat Protobuf 与设备音频 Bundle 对象级解析

## 本阶段输入与边界

- 输入：`Device_Cache_Targeted_Collection.zip`（本轮上传）以及项目资料库中已确认的 `ddz.zip`（本阶段不重复采集 `appbrand/pkg/general`）。
- 本阶段实际解析了设备采集 ZIP 中的 `QuickChatVoiceCfg.pbbin.mina`、4 个 `.ab` UnityFS Bundle、14 个 MP3，以及 `Targeted_File_Inventory.csv`。
- 不访问聊天数据库、联系人、个人媒体或语音消息目录；不重新扫描 `legacy_wxanewfiles`；不重复下载已采集的 194 个文件。

## 1. QuickChatVoiceCfg Protobuf 结构

`QuickChatVoiceCfg.pbbin.mina` 大小 116,008 bytes。使用通用 Protobuf wire-format 解码器遍历全部顶层记录，成功解码 1,736 条顶层记录：

| 顶层字段 | 记录数 | 本阶段观察到的结构 |
|---|---:|---|
| field 1 | 7 | 分类 ID、分类名称、分类图标路径 |
| field 2 | 1,549 | 快捷聊天记录，含 ID（有一条缺省）、聊天文本、可选替代文本、field 4 数字型资源字段、分类及标志字段 |
| field 3 | 127 | 语音事件组，含数值字段、逗号分隔 ID 列表及重复事件名称 |
| field 4–9 | 53 | 其他配置记录，已按顶层字段和 wire field 序列导出，尚未完成业务语义命名 |

1,549 条快捷聊天记录的分类分布：个性 1,393、角色 54、限时 48、玩法 17、经典 16、农场 15、热门 6。46 条记录没有 field 4；field 4 有 330 个不同取值。第一条记录未显式携带 field 1 ID，因此导出时保留为空，没有擅自补成 0。

已确认的分类图标路径包括 `image/Icon/chattag/jb_gx_yy.png`、`jb_xs_yy.png`、`jb_rm_yy.png`、`jb_jd_yy.png`、`jb_js_yy.png`、`jb_wf_yy.png`、`jb_nc_yy.png`。

**重要限制：** field 4 目前只确认是数字型资源字段；尚未证明它就是 `chat_81.mp3` 等文件名编号，也尚未将 1,549 条快捷聊天与 MP3 一一对应。127 条语音事件组中的 `Order`、`NoOrder`、`Rob2`、`chaojijiabei`、`buyao2`、`dani2`、`baojing1`、`shunzi`、`zhadan`、`wangzha` 等字符串已经提取，但其与实际运行时播放链的关联仍需其它配置或源码证据。

## 2. 四个 UnityFS Bundle / SerializedFile v22

此前解析器失败的原因已定位：这批 SerializedFile v22 的 TypeTree 标志为启用（1），旧 Stage174 解析器只支持 TypeTree 关闭。Stage179 解析器已按 v22 类型记录结构跳过 TypeTree 节点与字符串缓冲区，并继续解析类型依赖、对象表和 AssetBundle Container。

| Bundle 文件尾名 | CAB 大小 | 对象数 | Container 数 | AssetBundle m_Name |
|---|---:|---:|---:|---|
| `audioconfigs_1365190732.ab` | 378,312 | 1,402 | 1,400 | `assets_resources_media_audioconfigs.ab` |
| `audioconfigs_401504134.ab` | 267,912 | 838 | 836 | `assets_resources_media_audioconfigs.ab` |
| `audioconfigs_650800290.ab` | 194,576 | 598 | 596 | `assets_resources_media_audioconfigs.ab` |
| `audioruntime_2670288432.ab` | 15,403 | 13 | 10 | `assets_resources_media_audioruntime.ab` |

验证结果：4/4 Bundle 的 UnityFS 块解压成功；4/4 SerializedFile v22 对象表边界检查通过；2,842/2,842 Container 引用目标均在当前 CAB 对象表中找到；2,842/2,842 Container preload 范围检查通过。

对象类别方面，3 个 `audioconfigs` Bundle 共含 2,832 个 classID 114（MonoBehaviour）配置对象、3 个 MonoScript 对象及 3 个 AssetBundle 对象。`audioruntime` Bundle 含 1 个 AudioSource（classID 82）、1 个 AudioMixerController（241）、7 个 AudioMixerGroupController（243）、1 个 AudioMixerSnapshotController（245）、1 个 Transform（4）、1 个 GameObject（1）、1 个 AssetBundle（142）。本次 4 个 Bundle 中没有 AudioClip（classID 83）对象。

Container 键名显示这些 Bundle 确实包含大量音频配置条目：1365190732 Bundle 中可见 `Voice_11`、`Voice_aoshu_101` 等键；另外两个配置 Bundle 中可见 `assets/resources/media/audioconfigs/voice/voice_*.asset` 和 `.../monster/*.asset` 等路径。

交叉比较：`audioconfigs_650800290.ab` 的 596 个 Container 键全部包含于 `audioconfigs_401504134.ab` 的 836 个键中；两者 CAB 名称相同。`audioconfigs_1365190732.ab` 的键名集合与这两者不重叠（其键名格式也不同）。这些结果支持它们是音频配置资产集合，但由于没有 AudioClip 对象，不能把这些 Bundle 直接当作语音音频二进制包。

## 3. MP3 资源盘点

共发现 14 个 MP3：7 个 `res/Sound/Man|Woman/chat_*.mp3` 聊天语音文件，以及 7 个登录音乐/小游戏音效文件。所有 MP3 已导出大小、SHA-256、MD5、时长、码率、采样率和声道信息。

聊天语音覆盖情况：
- Woman：chat_81、chat_82、chat_86、chat_88。
- Man：chat_82、chat_86、chat_88；`Man/chat_81.mp3` 本次采集包中未出现。
- `chat_82`、`chat_86`、`chat_88` 的男女目录文件分别具有相同 SHA-256；这是文件内容一致的证据，不等于角色语义或播放分支已被证明相同。

## 4. Stage178 采集缺口定位

`Targeted_File_Inventory.csv` 共 9,127 条路径，其中：
- `appbrand_commLib`：3 个 `.wxapkg`；
- `appbrand_firstParty`：67 个 `.wxapkg`；
- `appbrand_pagesidx`：116 个 `.idx`。

以上 186 个目标路径均未出现在本次 ZIP 的实际文件目录中。ZIP 中实际采集的 194 个文件全部位于 `legacy_wxanewfiles`，没有任何 commLib、firstParty 或 pagesidx 文件。

对 Stage178 v2.1 脚本的静态复核发现：目录枚举使用 `adb shell su -c find`，但文件复制使用普通 `adb pull`，并且 `Pull-File` 没有在每次拉取后检查 `$LASTEXITCODE`、目标文件是否存在或文件大小是否大于零。因此，私有目录文件可能因 ADB sync 进程没有 root 权限而拉取失败，同时旧脚本可能没有把失败明确暴露出来。这是脚本层面的高概率缺陷，但本轮没有设备端逐文件日志，故不能把它写成已经证实的唯一故障原因。

新增 `Retry_Missing_AppBrand_Pulls.ps1`，仅读取既有 inventory 中的 186 个 commLib / firstParty / pagesidx 路径，使用 `adb exec-out su -c cat` 以 root 流式读取二进制，并逐文件校验远端 stat 大小、进程退出码和本地文件长度。它不枚举、不读取、不哈希 `appbrand/pkg/general`，也不处理 `legacy_wxanewfiles`。该脚本尚未在用户设备上实机执行，必须以其生成的 `Stage179_AppBrand_Pull_Result.csv` 验证真实成功率。

## 5. 产物

- `parse_stage179_device_cache.py`：Stage179 本地解析器（依赖 `lz4`；MP3 元数据依赖可选的 `mutagen`）。
- `DDZ_Stage179_QuickChat_Categories.csv`
- `DDZ_Stage179_QuickChat_Entries.csv`
- `DDZ_Stage179_QuickChat_VoiceGroups.csv`
- `DDZ_Stage179_QuickChat_OtherRecords.csv`
- `DDZ_Stage179_UnityFS_Bundle_Summary.csv`
- `DDZ_Stage179_UnityFS_Object_Manifest.csv`
- `DDZ_Stage179_UnityFS_Type_Manifest.csv`
- `DDZ_Stage179_UnityFS_Container_Manifest.csv`
- `DDZ_Stage179_UnityFS_Container_Comparison.csv`
- `DDZ_Stage179_MP3_Inventory.csv`
- `DDZ_Stage179_Missing_AppBrand_Pull_Manifest.csv`
- `DDZ_Stage179_Machine_Summary.json`
- `Retry_Missing_AppBrand_Pulls.ps1` / `Run_Retry_Missing_AppBrand_Pulls.bat`

## 6. 进度

| 子任务 | 进度 | 说明 |
|---|---:|---|
| QuickChat Protobuf wire 结构提取 | 100% | 顶层记录与 4 类数据表均已导出 |
| QuickChat 字段业务语义与语音资源映射 | 55% | 字段结构已知，仍缺少配置间的真实映射链 |
| 4 个 UnityFS / SerializedFile v22 解析 | 100% | 对象表和 Container 引用均通过校验 |
| 音频配置对象到真实音频文件映射 | 35% | 已有配置键与外部引用基础，尚未解出完整 AudioClip 链 |
| 14 个 MP3 文件盘点与完整性信息 | 100% | 哈希和媒体参数已导出 |
| 186 个 AppBrand 包/索引文件补采 | 0% | 修复脚本已提交，等待设备执行结果 |
| Stage179 本阶段工程产物 | 100% | 解析脚本、CSV、报告和定向补采脚本已生成 |

**当前总体进度仍估算为 96%**（工程范围加权估算，不是运行时等价率，也不是最终交付完成率）。本阶段新增了配置结构和设备 Bundle 对象级证据，但还没有闭合 QuickChat 到实际语音文件的运行时映射，也没有完成 AppBrand 包/索引补采，因此不提高总体估算。

## 7. 未完成事项

1. 运行定向补采脚本，取得 3 个 commLib wxapkg、67 个 firstParty wxapkg、116 个 pagesidx idx 的逐文件结果；失败项按具体错误再定位。
2. 解析 51 个 `ddz.zip` 中的 wxapkg，识别目标斗地主小游戏 AppID、版本及主包/分包关系。
3. 解码 127 个语音事件组的 ID 列表，追踪其引用的资源配置与 Bundle 外部文件。
4. 解析 MonoBehaviour 音频配置对象中的 PPtr / AudioClip 资源引用，建立配置键 → 外部 CAB/资源文件 → 音频二进制的链路。
5. 将 QuickChat field 4 的 330 个取值与其它配置表、MP3/OGG 清单及既有 Stage164/166/169/176 产物交叉验证。
6. 补采缺失的 Man/chat_81.mp3，或从已有资源清单确认其实际来源与是否仍有效。

## 8. 下一阶段

Stage180：先执行并核验 186 个 AppBrand 包/索引的定向补采；并行解析已归档 `ddz.zip` 的 51 个 wxapkg，定位目标 AppID 和主分包。随后围绕 127 个语音事件组与音频配置 MonoBehaviour 的 PPtr 引用继续建立真实资源映射。