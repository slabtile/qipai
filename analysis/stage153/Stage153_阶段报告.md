# Stage153 阶段报告：QuickChat 显示配置映射导入与设备缓存文件定位

## 本阶段完成

1. 从资料库读取 DDZ_QuickChatDisplay_Mapping.csv，清理表格导出包装行后导入 GitHub，保留原始 126 条显示配置记录。
2. 从资料库的 输出.txt 精确定位设备缓存中的 QuickChatVoiceCfg 和 UIGameDecorationCfg3D 两个真实文件路径。
3. 核对资料库当前已有内容：有显示映射 CSV 和设备文件列表，但没有找到两个 pbbin 二进制本体。

## 显示映射统计

- 显示配置记录：126。
- 不同 situation_id：123。
- items 字段 ID 总数：184。
- quick_chat_ids 出现次数：1977。
- quick_chat_ids 去重后：1376。
- play_card_voice_file_names 不同名称：17（Order, NoOrder, Rob2, chaojijiabei, buyao2, dani2, baojing1, shunzi, zhadan, wangzha, NoRob, Rob3, buyao3, dani3, jiabei, Share, baojing2）。

## 设备缓存中已确认的配置位置

- QuickChatVoiceCfg：MicroMsg/wxanewfiles/.../cfg_mina/cfgs/QuickChatVoiceCfg.pbbin.mina。
- UIGameDecorationCfg3D：MicroMsg/wxanewfiles/.../cfg3d/UIGameDecorationCfg3D.pbbin.app3d。
- 同目录还列有 UIGameDecorationCfg3D.pbbin.app3d.md5。

注意：设备文件清单证明这些文件在用户设备缓存目录中存在过/被列出，但并未提供文件内容；当前不能将显示映射 CSV 当作 pbbin 原始配置。

## 新增文件

- DDZ_QuickChatDisplay_Mapping.csv：资料库已有 126 条显示配置记录的清理副本。
- DDZ_QuickChat_Config_Source_Availability.csv：两个配置文件及 MD5 sidecar 的设备路径和上传状态。
- Stage153_阶段报告.md。

## 进度估算

- QuickChat 显示映射整理子任务：**100%**（针对已上传的 126 条显示映射记录）。
- QuickChatVoiceCfg 原始配置解码子任务：**55%**（Schema/显示映射已恢复，原始 pbbin 尚缺）。
- 项目总体工程范围加权估算：**95%**（不是运行时等价率或交付完成率）。

## 未完成事项

1. 获取 QuickChatVoiceCfg.pbbin.mina 原始二进制，验证 126 条显示映射与 Protobuf 记录之间的字段关系。
2. 获取 UIGameDecorationCfg3D.pbbin.app3d 和对应 md5 文件，解码 UI 语音/装饰关联配置。
3. 将 QuickChat ID、Item ID、soundID 与 Catalog Chat_N 路径和 split-chat Bundle Container key 建立精确关系。
4. 取得四个 split-chat Bundle 二进制，完成 Container/AudioClip 映射。
5. 获取 native launcher/ServiceDownload/DDZPath 实现或运行时请求日志，恢复真实 CDN URL。

## 下一阶段（Stage154）

继续基于显示映射与 Stage152 Chat_N 路径索引做 ID 集合分析，找出 quick_chat_ids、items、Chat_N 编号之间可验证的重合关系；同时把实际 pbbin 的设备缓存路径整理成明确的待采集清单，不将派生表误作原始配置。
