/* Exact source excerpts from WAGame.js Webpack module 82074.
 * Module-scope imports and surrounding declarations are intentionally omitted.
 * Recreate the complete module with tools/wxapkg/extract_wagame_plugin_require_stage198.js.
 */
We=["openChannelsLive","insertWebRTCRendererView","updateWebRTCRendererView","removeWebRTCRendererview","isOpenSR","isSupportSR","requestSRFile","operateWebRTCVoiceRecord"];

var ze=e=>{
  if($e[e])return $e[e];
  var t=(0,h.k6)(e),r={platform:o.Ay.platform},i=!1,
  a=function(a){
    var n,o=!1;
    if(He[a]&&He[a]()||!Ve.has(a)&&t[h.RT.SDKPlugin]?o=!0:(n=h.RT[a],o=t[n]),
      "wx20afc706a711eefc"===e||"wx4d5893418b75cb20"===e||o){
      if("createCanvas"===a&&(0,N.Z)(!0),"createScreenCanvas2"===a&&(a="createScreenCanvas"),
        a in je&&(Ge[a]=je[a](e)),a in Be&&((0,N.Z)(!0),i=!0),
        ["PIXI","wxGA","Kanata"].includes(a))
        return Object.defineProperty(r,a,{get:()=>({PIXI:PIXI,wxGA:wxGA,Kanata:_Kanata}[a])}),1;
      var s=Ge[a];
      if("envSupportMap"===a&&s&&"object"==typeof s){
        var c={};Object.keys(s).forEach((e=>{c[e]="function"==typeof s[e]?s[e]():s[e]})),r[a]=c
      }else r[a]=s
    }
  };
  for(var n in Ge)a(n);
  return r.clearCreateCanvas&&(delete r.clearCreateCanvas,delete r.createCanvas,!i&&(0,N.t)()&&(0,N.Z)(!1)),
    "wx2ea687f4258401a9"!==e&&"wxfc466bb0d1a16d17"!==e||(r.NativeGlobal=s.A,r.__wxConfig={...o.Ay}),
    "wxe5a48f1ed5f544b7"===e&&(r.setFileSpaceStatistics=Q,r.instanceId=o.Ay.instanceId,r.createBufferURLAsync=te.iy,r.getWxCommonFont=re),
    "wxc954aec3c98f03e5"===e&&(r.onMenuClick=ue,r.offMenueClick=he,r.getLiteGameCapsuleWidgetRectAsync=ce),
    $e[e]=r
};

qe=(e,{enableRequireHostModule:t,customEnv:r,subContext:i})=>{
  var a=ze(e);
  return We.forEach((t=>{a[t]=r=>(0,c.Vp)(e)(t,r)})),
    a.customEnv=r,
    t&&(a.requireHostModule=i?y.getGameOpenDataContext().contextGlobal.__require:y.getGameContext().contextGlobal.__require),
    a
};

Ke=()=>{
  var e=o.Ay.plugins||o.Ay.gamePlugins;
  e&&Object.keys(e).forEach((t=>{var r=e[t].provider;ze(r)}))
};
