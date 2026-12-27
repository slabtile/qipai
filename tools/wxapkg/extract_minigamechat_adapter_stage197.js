#!/usr/bin/env node
// Stage197: extract the DDZ-owned MiniGameChat adapter and Unity/WASM bridge.
// Usage: node extract_minigamechat_adapter_stage197.js <mini_game/game.js> <mini_game/framework/game.js> <output_dir>
// Requires TypeScript compiler API.
const fs=require('fs'),path=require('path'),ts=require('typescript');
const [mainPath,frameworkPath,out]=process.argv.slice(2);
if(!mainPath||!frameworkPath||!out)throw Error('usage: node extract_minigamechat_adapter_stage197.js <game.js> <framework/game.js> <output_dir>');
const main=fs.readFileSync(mainPath,'utf8'),framework=fs.readFileSync(frameworkPath,'utf8');
const ms=ts.createSourceFile(mainPath,main,ts.ScriptTarget.Latest,true,ts.ScriptKind.JS);
const fsf=ts.createSourceFile(frameworkPath,framework,ts.ScriptTarget.Latest,true,ts.ScriptKind.JS);
if(ms.parseDiagnostics.length||fsf.parseDiagnostics.length)throw Error('AST parse errors in input JS');
function walk(root,cb){function v(n){cb(n);ts.forEachChild(n,v)}v(root)}
function findDefine(sf,name){let found=null;walk(sf,n=>{if(ts.isCallExpression(n)&&ts.isIdentifier(n.expression)&&n.expression.text==='define'&&ts.isStringLiteral(n.arguments[0])&&n.arguments[0].text===name)found=n});return found}
const chat=findDefine(ms,'unity-sdk/chat.js');if(!chat||!ts.isFunctionExpression(chat.arguments[1]))throw Error('chat adapter module missing');
const moduleFn=chat.arguments[1],deps=[];let defaultObject=null,createFunction=null;
walk(moduleFn.body,n=>{
 if(ts.isCallExpression(n)&&ts.isIdentifier(n.expression)&&n.expression.text==='require'&&ts.isStringLiteral(n.arguments[0]))deps.push(n.arguments[0].text);
 if(ts.isVariableDeclaration(n)&&ts.isIdentifier(n.name)&&n.name.text==='_default'&&n.initializer&&ts.isObjectLiteralExpression(n.initializer))defaultObject=n.initializer;
 if(ts.isFunctionDeclaration(n)&&n.name?.text==='createMiniGameChat')createFunction=n;
});
if(!defaultObject||!createFunction)throw Error('adapter export object or createMiniGameChat missing');
const adapter=[];
for(const p of defaultObject.properties){if(!ts.isPropertyAssignment(p)||!p.name)continue;const name=p.name.getText(ms).replace(/^['"]|['"]$/g,'');const init=p.initializer;if(ts.isFunctionExpression(init)||ts.isArrowFunction(init))adapter.push({source:'mini_game/game.js',module:'unity-sdk/chat.js',method:name,offset:init.getStart(ms),bytes:init.getText(ms).length,parameters:init.parameters.map(x=>x.name.getText(ms)),body:init.getText(ms)});}
if(adapter.length!==9)throw Error('expected nine adapter methods, got '+adapter.length);
const wanted=new Set(['_WXChatCreate','_WXChatHide','_WXChatShow','_WXChatClose','_WXChatOpen','_WXChatSetTabs','_WXChatOff','_WXChatOn','_WXChatSetSignature']);
const bridge=[];
walk(fsf,n=>{if(ts.isBinaryExpression(n)&&n.operatorToken.kind===ts.SyntaxKind.EqualsToken&&ts.isIdentifier(n.left)&&wanted.has(n.left.text)&&(ts.isFunctionExpression(n.right)||ts.isArrowFunction(n.right)))bridge.push({source:'mini_game/framework/game.js',method:n.left.text,offset:n.right.getStart(fsf),bytes:n.right.getText(fsf).length,parameters:n.right.parameters.map(p=>p.name.getText(fsf)),body:n.right.getText(fsf)});});
if(bridge.length!==9)throw Error('expected nine framework bridges, got '+bridge.length);
const helperNames=['unity-sdk/module-helper.js','unity-sdk/conf.js','unity-sdk/utils.js'],helpers=[];
for(const name of helperNames){const d=findDefine(ms,name);if(d)helpers.push({module:name,offset:d.getStart(ms),bytes:d.getText(ms).length,source:d.getText(ms)});}
let pluginMap=null,pluginFallback=null;
walk(ms,n=>{
 if(ts.isVariableDeclaration(n)&&ts.isIdentifier(n.name)&&n.name.text==='pluginInfoMap')pluginMap={offset:n.getStart(ms),source:n.getText(ms)};
 if(ts.isBinaryExpression(n)&&n.operatorToken.kind===ts.SyntaxKind.EqualsToken&&ts.isPropertyAccessExpression(n.left)&&n.left.expression.getText(ms)==='global'&&n.left.name.text==='requirePlugin')pluginFallback={offset:n.getStart(ms),source:n.getText(ms)};
});
fs.mkdirSync(out,{recursive:true});
const esc=v=>{v=String(v??'');return /[",\r\n]/.test(v)?'"'+v.replace(/"/g,'""')+'"':v};
function csv(name,rows,cols){fs.writeFileSync(path.join(out,name),cols.join(',')+'\n'+rows.map(r=>cols.map(c=>esc(Array.isArray(r[c])?r[c].join(';'):r[c])).join(',')).join('\n')+'\n');}
csv('DDZ_Stage197_MiniGameChat_Adapter_Methods.csv',adapter,['source','module','method','offset','bytes','parameters']);
csv('DDZ_Stage197_MiniGameChat_Framework_Bridge_Methods.csv',bridge,['source','method','offset','bytes','parameters']);
fs.writeFileSync(path.join(out,'DDZ_Stage197_MiniGameChat_Adapter_Method_Bodies.json'),JSON.stringify(adapter,null,2)+'\n');
fs.writeFileSync(path.join(out,'DDZ_Stage197_MiniGameChat_Framework_Bridge_Bodies.json'),JSON.stringify(bridge,null,2)+'\n');
fs.writeFileSync(path.join(out,'DDZ_Stage197_MiniGameChat_Dependencies.json'),JSON.stringify(helpers,null,2)+'\n');
fs.writeFileSync(path.join(out,'DDZ_Stage197_createMiniGameChat.js'),createFunction.getText(ms)+'\n');
if(pluginMap)fs.writeFileSync(path.join(out,'DDZ_Stage197_pluginInfoMap_Fallback.js'),pluginMap.source+'\n'+(pluginFallback?.source||'')+'\n');
const summary={main_js_parse_errors:ms.parseDiagnostics.length,framework_js_parse_errors:fsf.parseDiagnostics.length,chat_define_offset:chat.getStart(ms),chat_define_bytes:chat.getText(ms).length,adapter_method_count:adapter.length,framework_bridge_method_count:bridge.length,adapter_methods:adapter.map(x=>({method:x.method,parameters:x.parameters,offset:x.offset,bytes:x.bytes})),framework_bridge_methods:bridge.map(x=>({method:x.method,parameters:x.parameters,offset:x.offset,bytes:x.bytes})),module_dependencies:[...new Set(deps)],helper_modules:helpers.map(x=>({module:x.module,offset:x.offset,bytes:x.bytes})),plugin_fallback:{pluginInfoMap:pluginMap,global_requirePlugin_fallback_found:!!pluginFallback,does_not_override_host_requirePlugin:pluginFallback?.source.includes('global.requirePlugin || function')||false},callback_transport:{module_name:'WXSDKManagerHandler',method_name:'OnWXChatCallback',source_of_module_name:'unity-sdk/conf.js',send_function:'GameGlobal.Module.SendMessage'},lifecycle:{singleton_variable:'instance',provider_variable:'MiniGameChat',global_instance:'GameGlobal.miniGameChat',ready_event:'ready',error_event:'error',queued_callbacks:'onList'},note:'Static AST extraction of the game-owned adapter and Unity/WASM bridge only; it does not identify the host provider AppID or plugin.js.'};
fs.writeFileSync(path.join(out,'DDZ_Stage197_MiniGameChat_Adapter_Summary.json'),JSON.stringify(summary,null,2)+'\n');
console.log(JSON.stringify(summary,null,2));
