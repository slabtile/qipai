# Stage164 阶段报告：Catalog VoicePath、BGM AudioClip 与方言 OGG 统一资源主索引

## 本阶段完成

把目前已验证的三类音频资源合并到同一套字段结构中，保留来源和匹配依据，不把 basename 匹配误写为内容等价。

## Master Index 规模

- Catalog VoicePath 路径引用：1238 条。
- BGM AssetBundle AudioClip：112 条。
- 方言 ZIP 解出的 OGG 二进制：218 条。
- 合计：1568 条资源/路径记录。
- 有内容 CRC32/SHA256 的二进制记录：218 条。
- OGG 与 Catalog 完整路径精确匹配：28 条。
- BGM AudioClip 与 Catalog VoicePath basename 匹配：96 条。

## 字段与边界

- CatalogVoicePath：只代表 Catalog 中存在该资源路径，尚未取得对应二进制时不填 SHA256。
- BGM_AssetBundle_AudioClip：有 Container key、PathID、resource offset/size/duration；其 MP3 与 OGG basename 匹配不等于内容相同。
- DialectZip_OGG：包含实际 ZIP entry path、大小、CRC32、SHA256；精确路径匹配与未匹配均明确标注。

## 新增文件

- DDZ_Audio_Resource_Master_Index.csv：1,568 条统一资源/路径记录。
- DDZ_Audio_Resource_Master_Index_Summary.csv：按资源类型统计。
- Stage164_阶段报告.md。

## 进度估算

- 已上传/已解析音频资源统一索引子任务：**100%**（当前可用三类资源）。
- 172 个缓存方言包完整内容入库子任务：**当前四个 ZIP 完成**。
- 项目总体工程范围加权估算：**96%**（不是运行时等价率或交付完成率）。

## 未完成事项

1. 将其余 cached dialect_package ZIP 纳入 SHA256 Master Manifest 和统一索引。
2. 获取 QuickChatVoiceCfg.pbbin.mina、UIGameDecorationCfg3D.pbbin.app3d 原始二进制。
3. 获取四个 split-chat Bundle 二进制并恢复其 Container/AudioClip 映射。
4. 恢复 native launcher/WX Provider 的真实 CDN URL。
5. 将 QuickChat ID → Detail.SoundID → Container key → AudioClip 的运行时链路闭环。
