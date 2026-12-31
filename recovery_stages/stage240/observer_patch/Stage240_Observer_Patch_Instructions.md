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
Copy the generated P3Prelude.java over the same package file in the existing Stage222 observer module source tree, rebuild, review the diff, and install only after confirming the target environment. Export DDZ_Stage240_OtherInfo_Protocol_Capture.json from the mini-program user data directory and validate it before making protocol claims.

This patch is not installed on the device. Stage222 files are not modified. Device validation remains pending.
