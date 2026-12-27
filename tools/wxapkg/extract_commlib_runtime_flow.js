#!/usr/bin/env node
// Extract AppBrand CodeManager plugin/subpackage methods and loader modules.
// Usage: node extract_commlib_runtime_flow.js <commLib_extracted_dir> <output_dir>
const fs=require('fs'),path=require('path'),ts=require('typescript');
const [root,out]=process.argv.slice(2);
if(!root||!out)throw Error('usage: node extract_commlib_runtime_flow.js <commLib_extracted_dir> <output_dir>');
fs.mkdirSync(out,{recursive:true});
const wanted=new Set(['getEntryFiles','batchLoadSubPackages','setSubPackageLoaded','wrapSubPackagesInjection','batchInjectSubPackages','setSubPackageInjected','setInitialSubPackage','parseProtocol','normalizeUrl','protoToSpacePath','getPluginRoutePrefix','getPluginId','addSubPackagePlugin','initSubPackagePlugin','getPluginPageGenerics','getPluginSubPackage','matchSubPackageName','isInIndependentSubPackage','isIndependentSubPackage','prepareSubPackagesStyle']);
const source='WAAgentAppMainContext.js',file=path.join(root,source),code=fs.readFileSync(file,'utf8');
const sf=ts.createSourceFile(source,code,ts.ScriptTarget.Latest,true,ts.ScriptKind.JS);
if(sf.parseDiagnostics?.length)throw Error('AST parse errors: '+sf.parseDiagnostics.length);
const rows=[];
function walk(n){
 if(ts.isClassDeclaration(n)||ts.isClassExpression(n)){
  const owner=n.name?.text||'<anonymous>';
  for(const m of n.members){if(!m.name)continue;const name=m.name.getText(sf).replace(/^['"]|['"]$/g,'');if(!wanted.has(name))continue;
   rows.push({source_file:source,class_owner:owner,method:name,source_offset:m.getStart(sf),source_bytes:m.getText(sf).length,method_source:m.getText(sf)});
  }
 }
 ts.forEachChild(n,walk);
}
walk(sf);if(rows.length<18)throw Error('too few runtime methods: '+rows.length);
rows.sort((a,b)=>a.source_offset-b.source_offset);
const esc=v=>{v=String(v??'');return /[",\r\n]/.test(v)?'"'+v.replace(/"/g,'""')+'"':v};
const cols=['source_file','class_owner','method','source_offset','source_bytes'];
fs.writeFileSync(path.join(out,'DDZ_commLib_Runtime_Method_Index.csv'),cols.join(',')+'\n'+rows.map(r=>cols.map(k=>esc(r[k])).join(',')).join('\n')+'\n');
fs.writeFileSync(path.join(out,'DDZ_commLib_Runtime_Plugin_Methods.json'),JSON.stringify(rows,null,2)+'\n');
let joined='/* Verbatim extracted methods from WAAgentAppMainContext.js. */\n';
for(const r of rows)joined+='\n/* '+r.method+' @ byte '+r.source_offset+' */\n'+r.method_source+'\n';
fs.writeFileSync(path.join(out,'WAAgentAppMainContext_CodeManager_PluginMethods.js'),joined);
const webpack=[];
for(const name of ['WAServiceMainContext.js','WAGame.js']){
 const p=path.join(root,name),s=fs.readFileSync(p,'utf8'),ast=ts.createSourceFile(name,s,ts.ScriptTarget.Latest,true,ts.ScriptKind.JS);
 if(ast.parseDiagnostics?.length)throw Error(name+' parse errors: '+ast.parseDiagnostics.length);
 function visit(n){if(ts.isPropertyAssignment(n)&&n.name&&ts.isNumericLiteral(n.name)&&['106','619'].includes(n.name.text)&&(ts.isArrowFunction(n.initializer)||ts.isFunctionExpression(n.initializer))){
  const id=n.name.text,entry={source_file:name,module_id:id,source_offset:n.getStart(ast),source_bytes:n.initializer.getText(ast).length,source:n.initializer.getText(ast)};
  webpack.push(entry);fs.writeFileSync(path.join(out,name.replace('.js','')+'_module_'+id+'.js'),id+':'+entry.source+'\n');
 }ts.forEachChild(n,visit)}visit(ast);
}
const summary={source_file:source,source_bytes:Buffer.byteLength(code),source_sha256:require('crypto').createHash('sha256').update(code).digest('hex'),ast_parse_errors:0,plugin_flow_method_records:rows.length,unique_method_names:new Set(rows.map(x=>x.method)).size,methods:rows.map(x=>({owner:x.class_owner,name:x.method,offset:x.source_offset,bytes:x.source_bytes})),webpack_runtime_modules:webpack.map(x=>({source_file:x.source_file,module_id:x.module_id,source_offset:x.source_offset,source_bytes:x.source_bytes})),note:'Static AppBrand runtime code; extracted methods do not identify the MiniGameChat provider by themselves.'};
fs.writeFileSync(path.join(out,'DDZ_commLib_Runtime_Extraction_Summary.json'),JSON.stringify(summary,null,2)+'\n');
console.log(JSON.stringify(summary,null,2));
