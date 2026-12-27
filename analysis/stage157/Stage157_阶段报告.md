# Stage157 阶段报告：男女方言 OGG Master Manifest 与 SHA256 内容去重

## 本阶段完成

对语音.zip 内嵌的 HumanMale/HumanFemale 两个 ZIP，以及仓库单独上传的 manhuangyouxinan/manhuangyouxinv 两个 95-OGG ZIP，统一解压所有 OGG，逐文件计算 CRC32 和 SHA256，并与 Catalog VoicePath Inventory 精确路径交叉。

## 总量与校验

- OGG 文件总数：218。
- CRC32 重新计算通过：218/218。
- 与 Catalog VoicePath 完整路径精确匹配：28/218。
- 不同 SHA256 内容：218。
- 完全相同内容重复组：0。
- 同名但内容不同的 basename 组：102。

## 重要去重结论

- 所有 OGG 均以 SHA256 为内容身份；路径相同或文件名相同不能替代内容校验。
- 语音.zip 嵌套包中的 Chat_1/2/6/7/8/9/10 与单独上传的同名文件 CRC/SHA 不同，应作为不同版本保留。
- Chat_401–407 在嵌套包中存在，而单独 95-OGG 方言包中没有对应 basename。
- 如果存在相同 SHA256 的资源，才可认定内容完全相同并建立跨包去重关系。

## 新增文件

- DDZ_Dialect_OGG_Content_Hash_Master.csv：全部 OGG 的来源、路径、大小、CRC32、SHA256、Catalog 匹配状态。
- DDZ_Dialect_OGG_Duplicate_Analysis.csv：完全相同内容重复组与同名不同内容组。
- Stage157_阶段报告.md。

## 进度估算

- 当前四个方言 ZIP 的 OGG 内容哈希清单：**100%**。
- 当前四个方言 ZIP 的内容去重与同名差异审计：**100%**。
- 项目总体工程范围加权估算：**96%**（不是运行时等价率或交付完成率）。

## 未完成事项

1. 将更多 172 个 dialect_package 下载任务的所有 ZIP 资源纳入同一 Master Manifest。
2. 获取 QuickChatVoiceCfg.pbbin.mina 和 UIGameDecorationCfg3D.pbbin.app3d 原始配置，完成 SoundID/ItemID 绑定。
3. 获取四个 split-chat Bundle 二进制并完成 Container/AudioClip 对象映射。
4. 恢复 native launcher/ServiceDownload/WX Provider 的真实下载 URL。
5. 将 BGM MP3、方言 OGG、split-chat Bundle 资源统一关联到最终资源主清单。
