# Stage161 阶段报告：方言包文件夹别名与版本后缀归一化

## 本阶段完成

对 Stage160 未命中的方言包候选目录名进行规范化：统一大小写、补齐 Dialect_Package 分隔符、剥离版本数字后缀，并与 Catalog VoicePath 的第一层目录名重新匹配。

## 匹配结果

- 方言包任务：172。
- 规范化后命中 Catalog 文件夹：6。
- 仍未命中：166。
- 规范化后匹配的 Catalog voice path：96。
- 规范化后匹配的 Chat_N OGG path：96。

## 未命中包名

- BJ_Dialect_Package.zip → bj_dialect_package
- DB_Dialect_Package.zip → db_dialect_package
- GD_Dialect_Package.zip → gd_dialect_package
- HENANDialect_Package.zip → henan_dialect_package
- HUNAN_Dialect_Package.zip → hunan_dialect_package
- MN_Dialect_Package0523.zip → mn_dialect_package
- SC_Dialect_Package.zip → sc_dialect_package
- SH_Dialect_Package.zip → sh_dialect_package
- SX_Dialect_Package.zip → sx_dialect_package
- TJ_Dialect_Package.zip → tj_dialect_package
- TVB_Dialect_Package3.zip → tvb_dialect_package
- TW_Dialect_Package.zip → tw_dialect_package
- Uzi_Dialect_Package1215.zip → uzi_dialect_package
- WH_Dialect_Package.zip → wh_dialect_package
- XXBB_Dialect_Package1215.zip → xxbb_dialect_package
- agentF_Dialect_Package.zip → agentf_dialect_package
- agentM_Dialect_Package.zip → agentm_dialect_package
- yyb-baibai06141.zip → yyb_baibai06141
- baize_Dialect_Package2.zip → baize_dialect_package
- bajieYYBDXB020815.zip → bajieyybdxb020815
- benboba_Dialect_Package1.zip → benboba_dialect_package
- binghuogongzhu_Dialect_Package.zip → binghuogongzhu_dialect_package
- binghuoyouxia_Dialect_Package.zip → binghuoyouxia_dialect_package
- caiming_Dialect_Package260717.zip → caiming_dialect_package
- chahuishaonv_Dialect_Package.zip → chahuishaonv_dialect_package
- chahuishenshi_dialect_package2.zip → chahuishenshi_dialect_package
- daji_Dialect_Package.zip → daji_dialect_package
- damowang_Dialect_Package260522.zip → damowang_dialect_package
- damowangcj20220420.zip → damowangcj20220420
- dazhangwei_Dialect_Package260717.zip → dazhangwei_dialect_package
- DetectiveF_yyb_new.zip → detectivef_yyb_new
- DetectiveM_yyb_new.zip → detectivem_yyb_new
- diaochan_5yue20220420.zip → diaochan_5yue20220420
- diaochan20220420.zip → diaochan20220420
- diaochan_Dialect_Package0710.zip → diaochan_dialect_package
- fanersai_Dialect_Package.zip → fanersai_dialect_package
- feicui_Dialect_Package260520.zip → feicui_dialect_package
- fuermowang_Dialect_Package0710.zip → fuermowang_dialect_package
- fuxi_Dialect_Package.zip → fuxi_dialect_package
- gaojianli_Dialect_Package.zip → gaojianli_dialect_package
- ziweigege0726.zip → ziweigege0726
- gongting_Dialect_Package2.zip → gongting_dialect_package
- guangxi_Dialect_Package.zip → guangxi_dialect_package
- guofengmowang20220420.zip → guofengmowang20220420
- guoqilinYYB1215.zip → guoqilinyyb1215
- hahaboshi_Dialect_Package.zip → hahaboshi_dialect_package
- haidao_Dialect_Package.zip → haidao_dialect_package
- heihua_Dialect_Package3.zip → heihua_dialect_package
- heilong_Dialect_Package.zip → heilong_dialect_package
- heronvwa_Dialect_Package.zip → heronvwa_dialect_package
- Hongguangshaonv_Dialect_Package.zip → hongguangshaonv_dialect_package
- huanmengjianshinan_Dialect_Package.zip → huanmengjianshinan_dialect_package
- huanmengxianjinv_Dialect_Package.zip → huanmengxianjinv_dialect_package
- huaxiaF_Dialect_Package.zip → huaxiaf_dialect_package
- huaxiaM_Dialect_Package.zip → huaxiam_dialect_package
- huyifei_Dialect_Package260729.zip → huyifei_dialect_package
- jinlinnan_Dialect_Package.zip → jinlinnan_dialect_package
- jinlinnv_Dialect_Package.zip → jinlinnv_dialect_package
- jintongYYBDXB010814.zip → jintongyybdxb010814
- jiuqueliguangnan_Dialect_Package.zip → jiuqueliguangnan_dialect_package

## 解释边界

- 归一化只用于定位可能的目录别名，不能证明 ZIP 内部文件内容与 Catalog 路径完全一致。
- 对未命中包，可能是自定义/人物语音包、路径前缀不同、目录名与下载文件名不同，或 Catalog 当前索引未包含该目录。
- 后续应优先以 ZIP 内部真实 entry name 和 SHA256 为准，而不是继续猜测包名。

## 新增文件

- DDZ_DialectPackage_CatalogFolder_Alias_Crosswalk.csv：172 个包的规范化目录匹配结果。
- DDZ_DialectPackage_CatalogFolder_Alias_Summary.csv：规范化匹配统计。
- Stage161_阶段报告.md。

## 进度估算

- 方言包目录别名/版本号归一化子任务：**100%**（当前规则下的精确匹配已完成）。
- 172 个包实际内容哈希入库：**当前四包完成**。
- 项目总体工程范围加权估算：**96%**（不是运行时等价率或交付完成率）。

## 未完成事项

1. 获取其余 cached ZIP 文件，按 ZIP entry path 和 SHA256 建立真实内容索引。
2. 获取 QuickChatVoiceCfg.pbbin.mina 与 UIGameDecorationCfg3D.pbbin.app3d。
3. 获取四个 split-chat Bundle 二进制并恢复其 Container/AudioClip 映射。
4. 恢复 native launcher/WX Provider 的真实 URL 组合。

## 下一阶段（Stage162）

对当前已上传的四个 ZIP 做内部 entry name 级别的跨包比对，确定哪些 OGG 路径是同名不同内容、哪些文件夹结构可直接映射到 Catalog，并为后续 172 包合并准备稳定的路径归一化规则。
