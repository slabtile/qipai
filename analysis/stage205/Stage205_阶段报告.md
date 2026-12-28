# Stage205：Stage204 动态配置采集包安全重打包与验证

## 本阶段完成

Stage204 已恢复 GameDecorationNewCfg_H5.json（配置 ID 810）的服务端动态加载链，并生成只拦截 ID 810 的原始响应采集钩子。本阶段新增 WXAPKG 安全重打包器，生成独立测试专用 ddz ZIP 和单模块 WXAPKG，供设备侧触发配置 810 实际返回值采集。

## 1. 修改范围

原始 ddz.zip SHA-256：

`d21615a3624d20e254e40fc7647a2a8b3d3d6bded404c461c0387bfb7d1c2885`

仅修改一个包：
- 外层路径：`general/_1252569603_481.wxapkg`
- 包内成员：`src/GameBase/game.js`
- 原始 JS：1,066,445 bytes
- 测试 JS：1,067,601 bytes
- 其余 50 个 WXAPKG 内容保持字节完全一致。

原始 ddz.zip 和仓库现有源文件均未覆盖。

## 2. WXAPKG 验证

- 51/51 个 WXAPKG 输入包结构解析成功。
- 目标包不修改往返测试时，重建字节与原始包完全一致。
- 重打包保留成员原始路径字节（包括路径开头的虚拟根斜杠），避免索引长度偏差。
- 目标 WXAPKG 再解析后，成员数仍为 1，GameBase/game.js 与补丁输出一致。
- 外层 ZIP 成员顺序和名称不变，CRC 通过。
- 非目标包 50/50 逐字节一致。

## 3. 产物哈希

### 测试专用完整 ZIP
- 文件：`ddz_stage204_config810_capture_test.zip`
- 字节数：10,585,067
- SHA-256：`caa30fad0675255904bb73a7cc7e3b75c458ea1d296707d1b52c2dd941fd7f88`

### 单模块测试 WXAPKG
- 文件：`general__1252569603_481__config810_capture_test.wxapkg`
- 字节数：1,067,652
- SHA-256：`40d450d29ac5b987048b373c0eb6daff9d5e85e6ccc62c4fbe607ab419c936c0`

## 4. 采集钩子

成功收到配置 810 的原始响应后，在 g.Zk 的 eQd 回调、JSON parse 前导出：
- `wx.env.USER_DATA_PATH/GameDecorationNewCfg_H5_810.json`
- `wx.env.USER_DATA_PATH/GameDecorationNewCfg_H5_810.capture.json`

补丁兼容小游戏全局 wx 和 window.wx 两种访问方式。只在配置 ID 810、请求成功、正文是非空字符串时执行；写文件失败只记录日志，不中断游戏原有解析。

## 5. 运行状态与限制

**测试包尚未在微信客户端实际运行，也尚未取得服务器返回的配置 810 JSON。** 本阶段完成安全重打包和静态结构验证，不代表白泽专属包元数据或音频负载已经还原。

用户侧下一步是在保留原包备份的前提下，将单模块 WXAPKG 放入对应的 general 测试缓存位置，启动小游戏并进入正常游戏流程一次。配置 810 在进入玩法前由 FYb 自动请求。随后导出上述 JSON 和 capture manifest，再运行 `analyze_stage204_config810_capture.py` 获取 32014156 对应的 PackageFileName / DownloadUrl / EffectFiles。

不要把测试包当成正式游戏包，也不要覆盖唯一原始 ddz.zip 或原始 WXAPKG。

## 6. 总体进度

**96%**（工程范围加权估算；不是运行时等价率、源码原貌还原率或最终交付完成率）。Stage204 的配置通道和采集钩子已准备，Stage205 把钩子包装成可在设备测试的 WXAPKG；尚待设备执行和服务器返回内容。
