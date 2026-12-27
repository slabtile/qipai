#!/usr/bin/env node
// Stage198: extract WeChat WAGame host requirePlugin/provider-proxy modules.
// Usage: node extract_wagame_plugin_require_stage198.js <commLib_extracted_dir> <output_dir>
const fs=require('fs'),path=require('path'),crypto=require('crypto');
const [root,out]=process.argv.slice(2);
if(!root||!out)throw Error('usage: node extract_wagame_plugin_require_stage198.js <commLib_extracted_dir> <output_dir>');
const file=path.join(root,'WAGame.js'),code=fs.readFileSync(file,'utf8');
function sliceModule(id){
 const marker='},'+id+'(e,t,r){',start=code.indexOf(marker);
 if(start<0)throw Error('module not found: '+id);
 const next=/\},\d+\(e,t,r\)\{/.exec(code.slice(start+marker.length));
 if(!next)throw Error('next Webpack boundary missing for '+id);
 const end=start+marker.length+next.index;
 return {module_id:id,start,end:end+1,bytes:end+1-start,source:code.slice(start,end+1)};
}
const modules=[18870,87033,82074].map(sliceModule);
const byId=Object.fromEntries(modules.map(x=>[x.module_id,x]));
if(!byId[87033].source.includes('i.Ay.plugins||i.Ay.gamePlugins')||
   !byId[87033].source.includes('has not registered'))throw Error('requirePlugin provider lookup signature mismatch');
if(!byId[82074].source.includes('enableRequireHostModule')||
   !byId[82074].source.includes('contextGlobal.__require'))throw Error('host require injection signature mismatch');
if(!byId[18870].source.includes('(0,o.u)()'))throw Error('provider prewarm call missing');
fs.mkdirSync(out,{recursive:true});
for(const m of modules)fs.writeFileSync(path.join(out,'WAGame_module_'+m.module_id+'.js'),m.source+'\n');
const summary={
 source:{file:'WAGame.js',bytes:Buffer.byteLength(code),sha256:crypto.createHash('sha256').update(code).digest('hex')},
 modules:modules.map(({module_id,start,end,bytes})=>({module_id,start,end,bytes})),
 requirePlugin:{module_id:87033,alias_lookup:'i.Ay.plugins || i.Ay.gamePlugins',missing_alias_behavior:'throws Plugin "<alias>" has not registered',provider_field:'map[alias].provider',contexts_field:'map[alias].contexts',plugin_entry:'__plugin__/{provider}/{optional path}',isolated_context:'calls module82074._(provider,{...options,subContext}) and createIsolatedGamePlugin',game_context:'calls getGameContext().contextGlobal.__require',open_data_context:'calls getGameOpenDataContext().contextGlobal.__require',final_action:'selected context __require(pluginEntryPath)'},
 providerProxy:{module_id:82074,exported_create_proxy:'_',exported_prewarm:'u',custom_env:'assigned to proxy.customEnv',host_api_wrappers:['openChannelsLive','insertWebRTCRendererView','updateWebRTCRendererView','removeWebRTCRendererview','isOpenSR','isSupportSR','requestSRFile','operateWebRTCVoiceRecord'],host_require:'when enableRequireHostModule is truthy, proxy.requireHostModule is the selected context contextGlobal.__require',prewarm:'Ke iterates appConfig.plugins||gamePlugins and calls ze(provider)'},
 prewarm:{module_id:18870,call:'(0,o.u)()',trigger:'inside runtime onReady callback when (0,n.Zl()) is true'},
 implications:{missing_alias:'if MiniGameChat is absent from the runtime appConfig.plugins/gamePlugins map, requirePlugin throws before loading plugin.js',adapter_failure_mode:'game-owned createMiniGameChat catches errors and returns empty string',enableRequireHostModule:'only becomes a plugin env property through module82074 when the isolatedContext branch calls it; the plugin config context is not present in current static app-config'},
 evidence:{enableRequireHostModule_hits_in_commLib:1,requireHostModule_hits_in_commLib:1,MiniGameChat_hits_in_commLib:0,WXChatCreate_hits_in_commLib:0},
 note:'Static runtime loader implementation. It reveals the lookup contract and host require injection, but not the value of the live appConfig.plugins map or the MiniGameChat provider ID.'
};
fs.writeFileSync(path.join(out,'DDZ_Stage198_Host_RequirePlugin_Summary.json'),JSON.stringify(summary,null,2)+'\n');
const rows=[
 {module_id:87033,role:'requirePlugin alias resolver',input:'alias/path, options, subContext',config_lookup:'appConfig.plugins || appConfig.gamePlugins',alias_key:'alias',provider_value:'plugins[alias].provider',contexts:'plugins[alias].contexts',entry:'__plugin__/{provider}/{path}',missing:'throws Plugin "<alias>" has not registered'},
 {module_id:82074,role:'provider-scoped host proxy',input:'provider, enableRequireHostModule, customEnv, subContext',config_lookup:'provider permission map and SDK API table',alias_key:'none; provider already resolved',provider_value:'resolved provider',contexts:'subContext chooses game/openData host require',entry:'proxy.requireHostModule = contextGlobal.__require when enabled',missing:''},
 {module_id:18870,role:'provider proxy prewarmer',input:'runtime onReady',config_lookup:'appConfig.plugins || appConfig.gamePlugins',alias_key:'all configured aliases',provider_value:'each config entry.provider',contexts:'not used by prewarm',entry:'calls module82074.u() / Ke()',missing:''}
];
const cols=['module_id','role','input','config_lookup','alias_key','provider_value','contexts','entry','missing'];
const esc=v=>{v=String(v??'');return /[",\r\n]/.test(v)?'"'+v.replace(/"/g,'""')+'"':v};
fs.writeFileSync(path.join(out,'DDZ_Stage198_Host_Plugin_Loading_Crosswalk.csv'),cols.join(',')+'\n'+rows.map(r=>cols.map(c=>esc(r[c])).join(',')).join('\n')+'\n');
console.log(JSON.stringify(summary,null,2));
