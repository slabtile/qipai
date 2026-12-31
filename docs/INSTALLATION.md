# DDZ AI Enhance 安装与验证

## 目标环境

- Android 8.0 或更高；用户当前 MIUI 14 / Android 13 / LSPosed 22.1 API102。
- 微信包名 `com.tencent.mm`。
- Windows 11 + Git Bash、JDK 17、Android SDK Platform 35、Build Tools 36.0.0。
- `XPOSED_API_JAR` 指向可供 `javac` 使用的 LSPosed/Xposed API jar。也可以使用已有 `build/api_classes` 目录。

## 构建

在仓库根目录的 PowerShell 设置 SDK 路径：

```powershell
$env:ANDROID_SDK_ROOT = "C:\Android\Sdk"
$env:XPOSED_API_JAR = "C:\Android\xposed-api\api.jar"
```

在 Git Bash 中运行：

```bash
python tools/build_module.py
bash android/build.sh
```

成功后 APK 位于：

```text
android/build/DDZ_AI_Enhance.apk
```

第一次构建会在 `android/build/` 下生成本地签名 keystore；不要把 keystore 或签名密码上传到 GitHub。

## 安装

```powershell
adb install -r .\android\build\DDZ_AI_Enhance.apk
```

然后在 LSPosed 管理器中启用 `DDZ AI Enhance`，作用域只选择微信。强制停止微信后重新启动小游戏。

## 配置

首次运行后，模块会在目标小游戏 `wx.env.USER_DATA_PATH` 中创建：

- `DDZ_AI_Enhance_Config.json`：可关闭模块或调整三个叫牌阈值。
- `DDZ_AI_Enhance_Log.json`：最近最多200条决策记录。

默认配置：

```json
{
  "enabled": true,
  "targetPlayingMethod": 7,
  "minHandSize": 20,
  "maxHandSize": 30,
  "onePointThreshold": 18.5,
  "twoPointThreshold": 20.8,
  "threePointThreshold": 23.2,
  "logDecisions": true
}
```

## 验证步骤

1. 进入四人斗地主（玩法模式53或105，底层 PlayingMethod 7）。
2. 开启客户端托管（ClientTrust），让托管流程进入叫地主阶段。
3. 若手牌没有达到阈值，仍应自动不叫；若达到阈值，模块会在原 `ReqOrder(3)` 处提升为4、5或6。
4. 进入其他玩法或取消托管，模块不应改变原有叫牌。
5. 检查 `DDZ_AI_Enhance_Log.json` 的 `reason`、`score`、`order`、`currentMaxOrder`。

## 回滚

在 LSPosed 中关闭该模块并重启微信即可恢复原行为；无需替换或修改小游戏缓存包。

## 当前限制

本版本已通过 Node 模拟运行测试和 Java 源码编译测试，但尚未在真实微信/LSPosed 环境完成验证。第一次安装建议先在普通低风险房间观察日志，不建议直接使用高倍房间。若日志没有 `hook_installed`，说明当前微信版本的 V8/runtime 入口与静态基线不同，需要先补运行时适配。
