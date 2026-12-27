# Stage180 源码证据

- OutGameUI/game.js 的 Protobuf decoder 与 Stage135 schema 对照：field 1 CQuickChatTag；2 CQuickChatDetail；3 CQuickChatDisplay；4–9 依次为 CShopQuickChat、CAvatarGameActionQuickChat、CSpecialSceneQuickChatDisplay、CPartyQuickChatDisplay、CClassicQuickChatDisplay、CFarmQuickChat。
- CQuickChatDetail：xc=ID、Text、Q_d=TextPc、Qgd=SoundID、Zib=TagName、wa/nU=versionRanges/versionRangesPc、pZd=SceneLimited、gwd=isAudition、iTd=CDNDownloadPath。
- CQuickChatDisplay：a_d=SituationID、GAc=Items（Dialect Item ID 列表）、iK=QuickChatIDs；已导出 3,009 个候选关联。
- GameBase 的 s0a/Q1a 是 UI/预览路径：SoundID -> Chat_N -> G8a 的 BundleGameCommon MP3 URI。
- 真实局内播放另见 Stage134：ModuleInGameBase.PlayChatVoiceByChatID -> ResolveDialectItemIDByPlayer -> FindVoicePackByTalkID -> ResolveSoundID -> DownloadDialect / PlayEffectWithItemID。
- Stage134 确认 OGG ZIP 方言路径和 Mina/MP3 engine-cache 分支并存；播放前检查 loose path、FullPackages 和 Addressables。
- 静态源码证据；未声称所有 CDN 音频已下载或运行时执行验证。
