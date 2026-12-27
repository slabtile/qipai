#!/usr/bin/env node
// Stage199: extract provider metadata population, backend verification and separated-plugin updates.
// Usage: node extract_runtime_provider_metadata_stage199.js <commLib_extracted_dir> <output_dir>
// Requires TypeScript compiler API.
const fs=require('fs'),path=require('path'),ts=require('typescript'),crypto=require('crypto');
const [root,out]=process.argv.slice(2);
if(!root||!out)throw Error('usage: node extract_runtime_provider_metadata_stage199.js <commLib_extracted_dir> <output_dir>');
fs.mkdirSync(out,{recursive:true});
function parse(file){const p=path.join(root,file),code=fs.readFileSync(p,'utf8'),sf=ts.createSourceFile(file,code,ts.ScriptTarget.Latest,true,ts.ScriptKind.JS);if(sf.parseDiagnostics.length)throw Error(file+' AST diagnostics '+sf.parseDiagnostics.length);return{file,code,sf,sha256:crypto.createHash('sha256').update(code).digest('hex')}}
const svc=parse('WAServiceMainContext.js'),game=parse('WAGame.js');
function walk(sf,cb){function v(n){cb(n);ts.forEachChild(n,v)}v(sf)}
function namedVar(parsed,name,predicate=()=>true){
 const hits=[];walk(parsed.sf,n=>{if(ts.isVariableDeclaration(n)&&ts.isIdentifier(n.name)&&n.name.text===name&&n.initializer&&predicate(n.initializer.getText(parsed.sf),n))hits.push(n)});
 if(hits.length!==1)throw Error(parsed.file+': expected one '+name+', found '+hits.length);
 return hits[0];
}
function funcDecl(parsed,name,predicate=()=>true){
 const hits=[];walk(parsed.sf,n=>{if(ts.isFunctionDeclaration(n)&&n.name?.text===name&&predicate(n.getText(parsed.sf),n))hits.push(n)});
 if(hits.length!==1)throw Error(parsed.file+': expected one function '+name+', found '+hits.length);
 return hits[0];
}
function callbackContaining(parsed,needle){
 const hits=[];walk(parsed.sf,n=>{if((ts.isArrowFunction(n)||ts.isFunctionExpression(n))&&n.getText(parsed.sf).includes(needle))hits.push(n)});
 hits.sort((a,b)=>(a.end-a.getStart(parsed.sf))-(b.end-b.getStart(parsed.sf)));
 if(!hits.length)throw Error(parsed.file+': callback not found '+needle);
 return hits[0];
}
const svcNodes=[
 {key:'plugin_inner_version_lookup',node:funcDecl(svc,'Be',x=>x.includes('call_plugin_info'))},
 {key:'plugin_metadata_bootstrap',node:callbackContaining(svc,'start to invokeGetPluginList')},
 {key:'invoke_verify_plugin',node:namedVar(svc,'nK',x=>x.includes('verifyPlugin'))},
 {key:'separated_plugin_queue',node:namedVar(svc,'oK',x=>x.includes('separatedPlugins'))},
 {key:'separated_plugin_version_update',node:namedVar(svc,'sK',x=>x.includes('custom_version')&&x.includes('plugin_id'))},
 {key:'plugin_context_preload',node:namedVar(svc,'b',x=>x.includes('gamePlugins||o.plugins||{}'))}
];
const gameNodes=[
 {key:'provider_metadata_list',node:namedVar(game,'m_',x=>x.includes('call_plugin_info'))},
 {key:'provider_contact_domains',node:namedVar(game,'v_',x=>x.includes('batchGetContact'))},
 {key:'plugin_inner_version_lookup',node:funcDecl(game,'Fe',x=>x.includes('call_plugin_info'))}
];
function saveNodes(parsed,nodes,prefix){
 const rows=[];
 for(const x of nodes){
  const text=x.node.getText(parsed.sf);
  const row={key:x.key,source_file:parsed.file,source_sha256:parsed.sha256,
    start:x.node.getStart(parsed.sf),end:x.node.end,bytes:Buffer.byteLength(text),
    syntax_kind:ts.SyntaxKind[x.node.kind],source:text};
  rows.push(row);
  fs.writeFileSync(path.join(out,prefix+'_'+x.key+'.js'),text+'\n');
 }
 return rows;
}
const a=saveNodes(svc,svcNodes,'WAServiceMainContext');
const b=saveNodes(game,gameNodes,'WAGame');
const all=[...a,...b];
const esc=v=>{v=String(v??'');return /[",\r\n]/.test(v)?'"'+v.replace(/"/g,'""')+'"':v};
const cols=['key','source_file','source_sha256','start','end','bytes','syntax_kind'];
fs.writeFileSync(path.join(out,'DDZ_Stage199_Provider_Metadata_Method_Index.csv'),cols.join(',')+'\n'+all.map(r=>cols.map(k=>esc(r[k])).join(',')).join('\n')+'\n');
const crosswalk=[
 {layer:'runtime_alias_to_provider',source:'WAGame module87033',input:'requirePlugin(alias/path)',lookup:'WXConfig.plugins || WXConfig.gamePlugins (runtime i.Ay)',output:'provider=entry.provider; contexts=entry.contexts',relation:'alias map key determines requested alias',value_available:'not in source files'},
 {layer:'provider_metadata',source:'WAServiceMainContext plugin_metadata_bootstrap',input:'appContactInfo.call_plugin_info[]',fields:'plugin_id,inner_version,plugin_version,glass_easel_compatible',output:'jH[plugin_id] provider record',relation:'provider IDs keyed independently of alias',value_available:'field contract only; values not present in commLib archive'},
 {layer:'provider_metadata_fallback',source:'WAServiceMainContext plugin_metadata_bootstrap',input:'WXConfig.plugins values',fields:'provider,version',output:'jH[provider]',relation:'fallback used only if call_plugin_info is not an array',value_available:'runtime values absent'},
 {layer:'backend_verification',source:'WAServiceMainContext invoke_verify_plugin',input:'[{provider,inner_version}]',fields:'provider,inner_version',output:'runningFlag,banning,hostSign,request/upload/download/wsrequest domains',relation:'verifyPlugin response indexed by plugin_id',value_available:'backend values not present in archive'},
 {layer:'separated_plugin_metadata',source:'WAServiceMainContext oK/sK',input:'WXConfig.separatedPlugins[]',fields:'plugin_id,custom_version,inner_version,prefix_path',output:'jH[plugin_id].separated=true and version updated',relation:'plugin_id is provider ID, not alias',value_available:'mechanism available; actual runtime list absent'},
 {layer:'plugin_entry_and_subpackage',source:'WAAgentAppMainContext CodeManager.getEntryFiles/initSubPackagePlugin',input:'separatedPlugins + subpackages[].plugins',fields:'plugin_id,prefix_path,provider,subPackage root',output:'__plugin__/{provider}/plugin.js or __extended__/{provider}/',relation:'provider mapped to app/subpackage entry',value_available:'mechanism available; actual runtime config absent'},
 {layer:'plugin_runtime_load',source:'WAGame module87033 / Stage196 modules106/619',input:'provider + contexts',fields:'isolatedContext/gameContext/openDataContext',output:'context __require("__plugin__/{provider}/plugin.js")',relation:'loads provider plugin entry in selected context',value_available:'mechanism available; provider not resolved'}
];
fs.writeFileSync(path.join(out,'DDZ_Stage199_Provider_Metadata_Crosswalk.csv'),
 ['layer','source','input','fields','output','relation','value_available'].join(',')+'\n'+crosswalk.map(r=>['layer','source','input','fields','output','relation','value_available'].map(k=>esc(r[k])).join(',')).join('\n')+'\n');
const summary={
 stage:199,
 source_files:[{file:svc.file,bytes:Buffer.byteLength(svc.code),sha256:svc.sha256,ast_parse_errors:svc.sf.parseDiagnostics.length},{file:game.file,bytes:Buffer.byteLength(game.code),sha256:game.sha256,ast_parse_errors:game.sf.parseDiagnostics.length}],
 extracted_source_nodes:all.map(({key,source_file,start,end,bytes})=>({key,source_file,start,end,bytes})),
 provider_metadata:{
  primary_source:'WAServiceMainContext WXConfig.appContactInfo.call_plugin_info',
  call_plugin_info_record_fields:['plugin_id','inner_version','plugin_version','glass_easel_compatible'],
  provider_map:'jH[plugin_id]',
  specified_version:'found from Object.values(WXConfig.plugins) by matching entry.provider===plugin_id, else "unknown"',
  fallback:'when call_plugin_info is not an array, enumerate Object.values(WXConfig.plugins||{}) and use provider/version',
  distinct_from_alias:true
 },
 verification:{
  api:'verifyPlugin',
  request_shape:'{plugins:[{provider,inner_version}]}',
  separated_flags:'provider -> Boolean(jH[provider].separated)',
  response_fields:['plugin_id','banning','running_flag_info','noncestr','timestamp','host_sign','request_domain','upload_domain','download_domain','wsrequest_domain'],
  response_effect:'update runningFlag, banning, hostSign and per-provider request/upload/download/connectSocket domains'
 },
 separated_plugin:{
  input_fields:['plugin_id','custom_version','inner_version','prefix_path'],
  update:'set customVersion, version, separated=true',
  relation:'plugin_id is provider ID; it is not the requested alias'
 },
 WAGame_contact:{
  provider_source:'same appContactInfo.call_plugin_info array; fallback to WXConfig.plugins values',
  followup:'batchGetContact(appIds=provider IDs) enriches request/upload/download/connectSocket/tcp domains'
 },
 config_precedence:{
  WAGame_requirePlugin:'WXConfig.plugins || WXConfig.gamePlugins',
  WAService_metadata_fallback:'WXConfig.plugins || {}',
  WAService_plugin_context_preload:'WXConfig.gamePlugins || WXConfig.plugins || {}',
  note:'These are three distinct code paths; preserve their different precedence rather than merging maps.'
 },
 miniGameChat_status:{
  alias:'MiniGameChat',
  app_config_static_match:false,
  commLib_provider_alias_match:false,
  provider_id:null,
  call_plugin_info_runtime_values_available:false,
  separatedPlugins_runtime_values_available:false,
  verified_provider:false
 },
 limitations:['No runtime value of appContactInfo.call_plugin_info or WXConfig.plugins/gamePlugins was present in the commLib file.','The backend verifyPlugin response is dynamic and not recoverable from the static runtime archive.','The two missing commLib WXAPKGs and 67 firstParty packages remain unprovided.'],
 validation:{ast_parse_errors:0,source_nodes_extracted:all.length},
 note:'This stage reconstructs the provider-metadata data flow and lookup contracts, not the actual MiniGameChat provider ID.'
};
fs.writeFileSync(path.join(out,'DDZ_Stage199_Machine_Summary.json'),JSON.stringify(summary,null,2)+'\n');
console.log(JSON.stringify(summary,null,2));
