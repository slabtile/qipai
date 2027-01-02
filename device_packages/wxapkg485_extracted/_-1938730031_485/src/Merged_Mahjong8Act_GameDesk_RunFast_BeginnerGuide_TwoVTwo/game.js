
	var global = (function () { return this })();	if (!global && typeof GameGlobal !== 'undefined') global = GameGlobal;	var pluginInfoMap = {};	;	global.requirePlugin = global.requirePlugin || function(path) {		    var position = path.indexOf('/');    		var alias = '';    		var pagePath = '';    		if (position !== -1) {    		    alias = path.substr(0, position);    		    pagePath = path.substr(position + 1, path.length);    		}    		else {    		    alias = path;    		}    		if (pluginInfoMap.hasOwnProperty(alias)) {    		    var realPath = '';    		    if (pagePath.length === 0) {    		        realPath =  '__plugin__/' + pluginInfoMap[alias].appid;    		        return require(realPath);    		    } else {    		        realPath = '__plugin__/' + pluginInfoMap[alias].appid + '/' + pagePath;    		        return require(realPath);    		    }    		}    		else {    		    console.error('not found alias: ', alias);    		    throw new Error('Plugin ' + alias + ' is not defined.')    		}	};	define("src/Merged_Mahjong8Act_GameDesk_RunFast_BeginnerGuide_TwoVTwo/game.js", function(require, module, exports){ 			
globalThis.ddz_modules_ctor_map = globalThis.ddz_modules_ctor_map || {};
globalThis.ddz_modules_ctor_map["Mahjong8Act"] = function () {
// === Mahjong8Act ===
(function(g){g.uj[105]=g.D3c;})(GameGlobal.txHappy=GameGlobal.txHappy||{});

};
globalThis.ddz_modules_ctor_map["GameDesk"] = function () {
// === GameDesk ===
(function(g){var pCf=g.mN({init:()=>oCf}),oCf=()=>!0;g.uj[123]=pCf;})(GameGlobal.txHappy=GameGlobal.txHappy||{});

};
globalThis.ddz_modules_ctor_map["RunFast"] = function () {
// === RunFast ===
(function(g){var a9g=g.mN({init:()=>$8g}),$8g=()=>!0;g.uj[116]=a9g;})(GameGlobal.txHappy=GameGlobal.txHappy||{});

};
globalThis.ddz_modules_ctor_map["BeginnerGuide"] = function () {
// === BeginnerGuide ===
(function(g){var Rkd=g.mN({Lml:()=>g.yob,init:()=>Qkd}),Qkd=()=>!0;g.uj[122]=Rkd;})(GameGlobal.txHappy=GameGlobal.txHappy||{});

};
globalThis.ddz_modules_ctor_map["TwoVTwo"] = function () {
// === TwoVTwo ===
(function(g){var zwh=g.mN({Bml:()=>g.PCc,hed:()=>wwh,init:()=>xwh,GUk:()=>ywh}),wwh=g.aJ(),ywh=g.$I(),xwh=()=>!0;g.ks("TeamMatch2v2",new class{ea(a){g.aJ().Cyg=a;return g.aJ().Efc()}jx(a){return g.aJ().jx(a)}});g.uj[117]=zwh;})(GameGlobal.txHappy=GameGlobal.txHappy||{});

}; 
 			}); 	require("src/Merged_Mahjong8Act_GameDesk_RunFast_BeginnerGuide_TwoVTwo/game.js");
 	