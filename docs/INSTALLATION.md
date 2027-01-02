# DDZ AI Enhance 安装与验证（v3，Stage 3–8）

## 目标环境

- Android 8.0 或更高。当前实测设备：Redmi 23049RAD8C（Android 13 / API 33，Magisk + LSPosed v2.2.1 (7912)），微信 8.0.81（versionCode 3240），小游戏 wxapkg 485。
- 微信包名 `com.tencent.mm`。
- Windows 11 + Git Bash、JDK（本机 JDK 21，`javac -source 8 -target 8`）、Android SDK Platform 35、Build Tools 36.0.0。
- `XPOSED_API_JAR` 指向可供 `javac` 使用的 LSPosed/Xposed API jar（官方 `de.robv.android.xposed:api:82`）。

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

成功后 APK 位于仓库根目录：

```text
build/DDZ_AI_Enhance.apk
```

（`android/build.sh` 内 `ROOT` 为仓库根目录，实际输出即 `build/DDZ_AI_Enhance.apk`；早期文档写的 `android/build/` 与脚本不一致。）

第一次构建会在 `build/` 下生成本地签名 keystore（`build/ddz-ai.keystore`）；不要把 keystore、密码或 APK 上传到 GitHub。

## 安装

```powershell
adb install -r .\build\DDZ_AI_Enhance.apk
```

然后在 LSPosed 管理器中启用 `DDZ AI Enhance`，作用域只选择微信。强制停止微信后重新启动小游戏。

## v3 工作方式（wxapkg 485）

微信 8.0.81 的小游戏 JS 运行在 appbrand1 进程内、由 Activity 的 `DelegateLastClassLoader` 加载的第二份 `com.eclipsesource.mmv8.V8` 类上；wxapkg 485 的四人斗地主与托管逻辑已迁到 Cocos 层（`GameGlobal.txHappy`）。

- Java 入口 `DDZAIEnhanceEntry`：在每个发现的微信类加载器（含 Activity/Instrumentation 发现的 `DelegateLastClassLoader`）中 Hook `V8.r(List, String, ExecuteDetails)`，每个 V8 实例在**首个脚本批次**通过 `V8.t(String,...,ExecuteDetails)` 注入一次 JS prelude（注入失败允许重试）。
- JS prelude（`src/bid_evaluator.js` + `src/play_evaluator.js` + `src/play_search.js` + `src/runtime_hook.js`）：
  - 挂接 `GameGlobal.txHappy`：包装 `g.S.Fh.WPh`（叫分请求）、`g.S.Fh.Ihg`（托管请求）、`g.S.Jb.CT`（托管状态变更）仅做记录；
  - 包装 `g.S.qa.Ja().order`（游戏逻辑的叫分入口）：当参数为 `false`/`0`（托管"不叫"）、`trustType` 为 1 或 9（本地 ClientTrust）、`g.pG().Jh === 7`（PlayingMethod 7）、4 人局时，按评分器决定是否改写为 **4（叫 1 分）**。
- 旧 Unity runtime 路径（module 58597 `ReqOrder(3)`）的叫分钩子保留。485 Cocos 出牌增强不改写旧 Unity 出牌模块。

### 叫分策略（2027-01-02 用户口径）

- **最高只叫 1 分**（`maxBidOrder: 4`），永不叫 2 分/3 分（5/6）。
- 只有炸弹牌力满足以下之一才叫 1 分：**持有 5 个炸弹**；或 **4 个炸弹且其中至少一个是多张炸（5/6/7/8 张同点）**。四王炸（两个小王+两个大王）计为 1 个炸弹。
- 若其他玩家已叫 1 分或更高（`currentMaxOrder >= 4`），直接放弃（保持原版托管的"不叫"）。
- 手动叫牌、非四人玩法、非托管（Trust 0/4 等）不受影响。
- 出牌阶段：只在 485 四人局本地 ClientTrust 的 `w_()` 中包装原生 `Otc.mIc`；原版先生成候选，新层评估修正后仍走原版 `fJ` 及网络发送。原生 `g.MH/g.Ltc` 生成候选，`g.sA/g.Jtc` 验证；异常时保留原版输出。

## 配置

首次运行后，模块在目标小游戏 `wx.env.USER_DATA_PATH`（实测位于
`/storage/emulated/0/Android/data/com.tencent.mm/MicroMsg/wxanewfiles/<hash>/`）中创建：

- `DDZ_AI_Enhance_Config.json`：可关闭模块或调整规则；
- `DDZ_AI_Enhance_Log.json`：最近最多 200 条决策记录；
- `DDZ_AI_Enhance_Status.json`：v3 阶段状态、Cocos 探针快照及出牌 Hook 状态（`cocos.mIcWrapped` / `cocos.wWrapped` / `cocos.playHooked` / `cocos.playDecisions` 等）。

默认配置（`src/bid_evaluator.js` 的 `DEFAULT_CONFIG`）：

```json
{
  "enabled": true,
  "targetPlayingMethod": 7,
  "minHandSize": 20,
  "maxHandSize": 30,
  "maxBidOrder": 4,
  "bombBidMinBombs": 5,
  "bombBidLongBombMinBombs": 4,
  "playAiEnabled": true,
  "playThreatSampling": true,
  "playMonteCarloSamples": 24,
  "playSearchEnabled": true,
  "playSearchDepth": 2,
  "playSearchWidth": 8,
  "playSearchNodeBudget": 120,
  "playSearchFirstMoves": 10,
  "logDecisions": true
}
```

## 验证步骤

1. 进入四人斗地主（PlayMode 53/105，底层 PlayingMethod 7）。
2. 开启客户端托管（ClientTrust），让托管进入叫地主/叫分阶段。
3. 手牌不满足炸弹门槛时仍应不叫；满足时改为叫 1 分；若已有人叫分则放弃。
4. 进入其他玩法或取消托管，模块不应改变原有叫牌。
5. 检查 `DDZ_AI_Enhance_Log.json` 的 `phase`/`reason`/`score`/`bombCount`/`longBombCount`/`totalBombCount`/`originalArg`/`finalOrder`。
6. 也可用 `adb logcat | grep DDZAI` 查看 `[DDZAI][BOOT|V8|BATCH|INJECT]` 阶段日志。

## 回滚

在 LSPosed 中关闭该模块并重启微信即可恢复原行为；无需替换或修改小游戏缓存包。

## 当前限制

- v2 注入链路、Cocos 叫分挂接及历史叫分样本已有真机证据；v3 Stage 3–8 出牌增强还需要在目标 Redmi / 微信 8.0.81 上确认 cocos.playHooked=true 并跑完整牌局。
- 搜索和牌型结构评分属于启发式，不是完整博弈求解器；不能把 24 次采样或 120 个搜索节点理解成胜率保证。
- GitHub Actions 的单测及 Java stub 编译不等于 Android APK 真机构建/安装。必须以当前分支最新 CI 结果和手机实测为准。
- 若日志没有 prelude_injected，说明微信版本/小游戏包结构的 V8 入口与当前适配不同，需要重新诊断。
