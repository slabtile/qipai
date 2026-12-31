# Stage239：OtherInfo.Value 消息协议静态契约整合

## 阶段目标

连接 Stage230 的 104 个 OtherInfo 顶层字段、Stage237 normalizer/decoder/default-ctor 结果，以及 Stage229 房间通知处理器中的 discriminator → Value 子字段消费关系。

## 结果

- 104/104 顶层字段完成 crosswalk，顺序与 Stage230 tag map 一致。
- 104/104 字段满足 protobuf length-delimited tag 公式：wire_tag = field_number * 8 + 2。
- 104/104 字段的 normalizer/decoder 交叉校验通过。
- 5 个静态消费关系明确：10006 → PlayerMoneyChangeInfo；10013 → ExitPlayerInfo；10031 → PlayerAvatarChangeInfo；10058 → PlayerMoneyChangeInfoForGold；10067 → NextSceneInfo。
- 每条关系均链接到 Stage229 静态处理器证据；protobuf field number、OtherInfo discriminator 与 TLV Type 分开记录。

## 重要边界

Stage222 真实设备采集仅覆盖 AsyncLoadEventHook.SetLoadDefs，未捕获服务端 OtherInfo 消息。本阶段是静态处理器证据，不是运行时抓包或线上字段值验证。

## 下一步

扩展运行时观察器，在 OnGameSvrMsg / OnRoomNotify 入口记录脱敏的 OtherInfoNum、Type、Value 键集合和消息上下文；禁止记录用户标识、聊天文本、票据或原始敏感载荷。
