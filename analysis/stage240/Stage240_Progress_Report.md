# Stage240：OtherInfo 运行时观察器扩展

## 阶段目标

在不修改 Stage222 原始观察器文件的前提下，基于已验证的 P3 V8 prelude 生成独立补丁，尝试从 OnRoomNotify、OnGameStart、OnGameSvrMsg 路径采集脱敏后的 OtherInfo 结构元数据。

## 已完成

- 新增 Stage240 prelude 和可替换的 Java P3Prelude.java。
- 观察点覆盖 OnRoomNotify、OnGameStart、OnGameSvrMsg。
- 只记录 OtherInfoNum、OtherInfo 数组长度、Type、Value 属性名；OnRoomNotify 仅记录结果码和编码字节长度。
- 明确排除 Value 字段值、用户/玩家标识、房间/桌子/座位标识、聊天文本、票据和原始消息字节。
- 限制最多保留100条记录、每条最多64个 OtherInfo 项、每个 Value 最多32个属性名。
- Node mock harness 验证三个入口的观察器可触发、返回值透传且测试敏感值未进入输出。
- GitHub Actions 完成 JavaScript 语法检查、Java 编译、隐私契约校验和 mock 测试。

## 尚未完成

- 补丁尚未在用户设备安装；真实微信 V8 / LSPosed 环境尚未验证。
- 尚无 Stage240 真实 OtherInfo 运行时样本；静态 Type → Value 映射仍未获得线上消息确认。
- 需要用户在目标设备重建并安装观察器，进入普通房间并触发正常通知后导出捕获文件，再运行 capture validator。

## 进度估算

当前总体工程范围加权估算：**68%**。这是源码恢复、协议结构、资源与运行时证据等工作范围的工程估算，不代表运行时等价率、功能完成率或最终交付完成率。

## 下一步

取得真实 Stage240 捕获后，逐条比对 Stage239 的五个静态映射，并继续识别其他实际出现的 Type 与 Value 子字段。没有设备捕获前，不把静态映射标记为运行时已验证。
