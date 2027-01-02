# 微信小游戏分包（wxapkg 485 / 483）— device_packages

来源：微信 8.0.81（versionCode 3240，Android 13）设备
`/data/user/0/com.tencent.mm/MicroMsg/appbrand/pkg/general/`，经本机 adb 拉取（2027-01-01/02）。
只包含游戏分包本体与解包结果，不含账号、聊天或设备信息。

## 目录

| 路径 | 说明 |
|---|---|
| `wxapkg485/` | 41 个 wxapkg 原始分包（共 20,995,990 字节），wxapkg 版本 485 |
| `wxapkg485_extracted/` | 41 个分包解包结果（221 个成员，20.01 MB，其中 45 个 `.js` 共 14.81 MB） |
| `wxapkg485_manifest.json` | 解包清单：每个成员的 `package/member/offset/size/sha256/output`（路径已相对化） |
| `wxapkg485_sha256.csv` | 41 个原始 wxapkg 的 `path,size,sha256` |
| `wxapkg483_module_ingamebase/` | 483 版 `_-1565087784_483.wxapkg`（4,431,155 字节）及其解包 `extracted/game.js`（`/src/Unity/ModuleInGameBase/game.js`，旧 Unity 四人斗地主模块，含 `ReqOrder`；485 未加载此分包）+ `manifest.json` |

## 485 分包入门（与模块最相关）

- `_468376753_485` / `_-2091833040_485`：主包（`game.js` + `app-config.json` + 资源；`src/Unity/runtime.js`、`Bootstrap.js`、`ModuleJSAppRoot.js` 定义在主包 `game.js` 里）。
- `_400978107_485`：`/src/Common/game.js`（2.5 MB）——**485 四人斗地主与托管逻辑都在这里**：
  叫分 `g.e3c.order()`、托管控制器 `g.S2c`（`local req trust`/trustType）、定时与默认操作 `g.T2c`（`trustGive()` → `w_()`）、
  叫分 UI（`tCk/Nsf/ACk/BCk/CCk/DCk` → `le.order(1/0/3/4/5/6)`）、手牌与牌集类 `g.Wo`。
- `_-620758693_485`：`/src/InGameUI/game.js`——网络请求封装：`WPh(a)`（叫分，`CGa`）、`Ihg(a)`（托管，`Jc`）、`l5e` 等；`g.S.Fh` 绑定。
- `_1252569603_485`：`/src/GameBase/game.js`——基础引擎/状态机（`g.Hy` 逻辑实例、`g.S.qa` 代理、`g.S.Jb` 玩家状态、`g.S.Xb` 出牌/叫分状态、`NumberToLevel` 等）。
- `_-1621635973_485`：`/src/GameSvr/game.js`——服务端消息处理。
- `_53256342_485`：`/src/MainCocos/game.js`、`_-885060785_485`：`/framework/game.js`、`_63611552_485`：`/wasmcode/*`（Unity WebGL wasm 块）。
- 其余 32 个为各玩法/活动分包（InGameUI、Friend、GuanDan、XunBao、Merged_* 等），清单见 `wxapkg485_manifest.json`。

## 解包方式

`tools/wxapkg/extract_wxapkg.py`（仓库已有工具）在 485 上可直接解包（`index_len/body_len` 校验通过，0 错误）：

```bash
python tools/wxapkg/extract_wxapkg.py <wxapkg目录> <输出目录> --manifest manifest.json
```

## 校验

- `wxapkg485_sha256.csv`：41 个 wxapkg 的 sha256
- `wxapkg485_manifest.json`：221 个成员逐一的 sha256
- 483：`wxapkg483_module_ingamebase/manifest.json`（`wxapkg_sha256=c6182cb0…`，`game.js sha256=a7bcc564…`）
