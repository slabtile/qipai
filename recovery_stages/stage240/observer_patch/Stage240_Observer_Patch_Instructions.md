# Stage240 observer patch

This is a read-only, pass-through extension of the verified Stage222 P3 LSPosed/V8 prelude.

## Captured fields
- OtherInfoNum, OtherInfo array length, each Type, and each Value object's property names.
- OnRoomNotify result code and encoded payload byte length only.
- Parsed OtherInfo summaries are observed at OnGameStart and OnGameSvrMsg.

## Excluded
No Value property values, player/user IDs, room/table IDs, seat IDs, chat text, tickets, or raw message bytes are recorded.

## Bounds
100 retained records; 64 OtherInfo items per record; 32 key names per Value; 80 characters per key.

## Build
Copy the generated P3Prelude.java over recovery_stages/stage222/analysis/stage222/runtime_p3/observer_module_src/src/ddz/stage222/observer/P3Prelude.java in your working clone. Set ANDROID_SDK_ROOT (or ANDROID_HOME) to your installed Android SDK directory, then run build.sh from Git Bash in observer_module_src. Review the diff and APK before installing. The Stage222 build.sh now reads the SDK path from the environment instead of a fixed developer-machine path. Export DDZ_Stage240_OtherInfo_Protocol_Capture.json from the mini-program user data directory and validate it before making protocol claims.

This patch is not installed on the device. Stage222 files are not modified. Device validation remains pending.
