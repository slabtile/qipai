# 四人斗地主：谁是地主 —— wxapkg 485 源码考证（DDZ AI Enhance）

> 结论（先看这里）：**`g.S.Xb.Dw`（lord view chair，视角座位，0=自己）是游戏内部唯一权威的地主座位字段。**
> 读它（或 getter `g.S.Xb.ghd()`），`0..3` 即地主座位，`-1` 表示尚未确定/已清局。
> `kxa`/`YQh()`（叫分分值）只在叫分阶段有效，全员不叫/系统自动分配地主时为 0，**不能作为稳态判据**。

来源：仓库内 `device_packages/wxapkg485_extracted/`（微信 8.0.81 / wxapkg 485，见 `2027-01-02_stage10_11_session` 同一真题环境）。

## 1. 权威字段：`g.S.Xb.Dw`

### 1.1 定义（GameBase `ProxyRound` 状态类，`_1252569603_485/src/GameBase/game.js`）

```js
// ~偏移 931416
H5b(a) {
  g.S.L.info("setLordViewChair viewChair:%d this.m_viewChairOfLord : %d", a, this.Dw===void 0?-1:this.Dw);
  a != this.Dw && (this.Dw = a, a >= 0 && (this.uTc = a), this.emit(2863, a));
}
```

- 日志前缀 **`setLordViewChair viewChair:%d`** —— setter 就是 `H5b`。
- 同步写 `this.uTc = a`（`a>=0` 时），并 `emit(2863, a)`。
- `g.S.Xb.ghd()` 为 Dw 的 getter（Common `_400978107_485/src/Common/game.js` ~1220217：`g.aa.ghd=g.ua(319,function(){return this.Dw})`）。
- `g.S.Xb.spa()`（~1220217）＝ `this.uTc === 0` —— **“自己是不是地主”**（原生提示 `g.Ltc` 的 `spa` 参数也来自它）。
- 每局清数据 `ProxyRound.Cj()`（GameBase ~930059）：`this.H5b(-1)` → **每局开始 Dw 先被清为 -1**。

### 1.2 谁调用 setter（写入时机 = 叫分结果/分配结果）

| 触发 | 位置（Common `game.js`） | 代码 |
|---|---|---|
| **叫分结果 HandlerOrderResult** | ~1769692 | `FVc(a){ ... a=this.Dc.sf(a.Pf); g.S.Xb.H5b(a); g.M.emit(2866,a) }` |
| 回放 `CmdPlayerReplay4p` | ~1757738 | `g.S.Xb.H5b(g.S.Jb.sf(a.Pf))` |
| 回放 `onNotifyPlayerReplay` | ~1753154 | `this.qc.H5b(this.Dc.sf(a.Pf))` |

- `a.Pf` 是服务端座位号；`Dc.sf(seat)` / `Jb.sf(seat)` 把**服务端座位 → 视角座位**（0=自己，1..3 依次）。
- 全员不叫、由系统自动分配地主时，服务端同样下发叫分结果（`HandlerOrderResult`）→ `H5b` 一样会写入正确地主座位，
  **不依赖 `kxa` 是否有值**。
- 因此：**一局进入出牌阶段后，`Dw` 必为 0..3 的有效值**（在 `Cj()` 之后、第一次叫分结果之前为 -1）。

### 1.3 游戏自己也用它

- 原生 `mIc`（Common ~1533914 `mIc(a,b)`）：`n = g.S.Xb.Dw` 充当敌方（地主）座位参与“上家是谁/是否队友”判断。
- UI 地主帽徽：`g.tn(N, g.S.Xb.Dw === h)`（`Img_lord`）、`updateLandlord ... getLordViewChair = ${g.S.Xb.Dw}`（~2134994）。
- 好友推荐工具：`lordViewChair` 日志与 `n===0`（“self-is-lord”）判断同样取自 `Dw`。

## 2. 辅助/相关信号

| 信号 | 含义 | 可靠性 |
|---|---|---|
| `g.S.Xb.Dw` / `g.S.Xb.ghd()` | 地主视角座位（0..3；-1=未知/已清） | **权威** |
| `g.S.Xb.uTc` / `g.S.Xb.spa()` | `uTc` 随 H5b 同步；`spa()`=`uTc===0` = 自己是否地主 | 可用（H5b 派生） |
| 事件 `g.M.on(2863, fn)` | setLordViewChair 变化时 emit，参数=新 Dw | 可用于监听捕捉 |
| 事件 `g.M.on(2866, fn)` | 叫分/分配结果处理完 emit，参数=地主视角座位 | 可用于监听 |
| `g.S.Jb.Zb(i).kxa`、`g.S.Jb.YQh()` | 叫分分值（4/5/6）及其最大值 | **仅叫分阶段**可靠；全员不叫→全 0（返回 max<4）；不可作为稳态判据 |
| `Dc.sf(seat)` | 服务端座位 → 视角座位换算 | 读协议消息时用 |

“serverside” 的所有座标（`Jb.Zb(i)`、`Xb.xg(i)`、`Xb.zx(i)`、`h6e()` 最后出牌者）都是**视角座位**，与 `Dw` 同一坐标系，可直接比较。

## 3. 推荐的识别实现（与当前模块一致）

```js
function readLandlordSeat(g) {
  // 1) 权威字段：lord view chair
  var dw = Number(g.S && g.S.Xb && g.S.Xb.Dw);
  if (Number.isInteger(dw) && dw >= 0 && dw < 4) return dw;
  // 2) recovered getter of the same authoritative field
  if ((!Number.isInteger(dw) || dw < 0 || dw > 3) && xb && typeof xb.ghd === 'function') dw = Number(xb.ghd());
  return Number.isInteger(dw) && dw >= 0 && dw < 4 ? dw : -1;
}
```

- `-1` 时必须关闭一切依赖敌方座位的推断：`enemyRemaining=-1`、`urgent=false`、`pressure=false`、不按敌方座位做威胁采样、
  不要“把其他三个座位里余牌最少的人当敌人”。
- **不要**因为 `kxa`/`YQh()` 有值就认定地主：它们可能残留上一局或全员不叫时为 0（真机 session 6 曾因只用 kxa 导致整局
  `landlordSeat=-1` → `sameSide` 把所有人当队友 → 13 手全过牌）。当前实现只读 `Dw` 或 getter `ghd()`；两者均无有效值时保持未知，绝不回退叫分分值。

## 4. 真机日志印证

- Stage 9 三局（`analysis/ai_enhance_4p/device_logs/2027-01-02_stage9_session/DDZ_AI_Enhance_Status.json`）：
  40 条 `cocos_play` 决策中 `landlordSeat` = 3（20 条）/ 2（20 条），从不为 -1；
  `landlordRemaining` 读到过 32/31（地主 25+8 底牌，或 33 上限）→ `Dw` 读取有效。
- 原生 `mIc` 的 `n = g.S.Xb.Dw` 及 UI 帽徽逻辑与上述字段同源，可交叉印证。
