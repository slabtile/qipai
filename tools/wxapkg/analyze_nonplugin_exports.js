#!/usr/bin/env node
/* Stage187: recover Webpack export names and imported-symbol usage. */
const fs=require('fs'),path=require('path'),ts=require('typescript'),crypto=require('crypto');
const [root,outRoot]=process.argv.slice(2);
if(!root||!outRoot){console.error('Usage: node analyze_nonplugin_exports.js <recovered_modules_root> <output_root>');process.exit(2)}
function walk(d,a=[]){for(const x of fs.readdirSync(d,{withFileTypes:true})){const p=path.join(d,x.name);if(x.isDirectory())walk(p,a);else if(x.isFile()&&p.endsWith('.function.js'))a.push(p)}return a}
function propName(n,sf){if(ts.isIdentifier(n)||ts.isStringLiteral(n)||ts.isNumericLiteral(n))return n.text;return n?.getText(sf)||''}
function memberName(n){if(ts.isPropertyAccessExpression(n))return n.name.text;if(ts.isElementAccessExpression(n)&&n.argumentExpression&&(ts.isStringLiteral(n.argumentExpression)||ts.isNumericLiteral(n.argumentExpression)))return n.argumentExpression.text;return ''}
function writeCsv(file,rows,cols){fs.mkdirSync(path.dirname(file),{recursive:true});const esc=v=>{const s=String(v??'');return /[",\r\n]/.test(s)?'"'+s.replace(/"/g,'""')+'"':s};fs.writeFileSync(file,cols.join(',')+'\n'+rows.map(r=>cols.map(c=>esc(Array.isArray(r[c])?r[c].join(';'):r[c])).join(',')).join('\n')+'\n')}
const files=walk(root).sort(),modules=[],imports=[],exportBindings=[],parseErrors=[];
for(let index=0;index<files.length;index++){
 const file=files[index],rel=path.relative(root,file).split(path.sep),pkg=rel[0],moduleId=path.basename(file,'.function.js');
 const sourceBundle=rel.slice(1,-2).join('/')+'.js',code=fs.readFileSync(file,'utf8').trimEnd();
 const wrapped='const __ddz_function = (\n'+code+'\n);',sf=ts.createSourceFile(file,wrapped,ts.ScriptTarget.Latest,true,ts.ScriptKind.JS);
 if(sf.parseDiagnostics?.length){parseErrors.push({file,diagnostics:sf.parseDiagnostics.length});continue;}
 const decl=sf.statements.find(s=>ts.isVariableStatement(s))?.declarationList.declarations[0];let fn=decl?.initializer;
 while(fn&&ts.isParenthesizedExpression(fn))fn=fn.expression;
 if(!fn||(!ts.isFunctionExpression(fn)&&!ts.isArrowFunction(fn))){parseErrors.push({file,diagnostics:1,reason:'function expression missing'});continue;}
 const params=fn.parameters.map(p=>ts.isIdentifier(p.name)?p.name.text:''),exportsName=params[1]||'',requireName=params[2]||'',exports=new Map(),importCalls=[],refsByLocal=new Map();
 function visit(n){
  if(ts.isCallExpression(n)&&ts.isPropertyAccessExpression(n.expression)&&n.expression.name.text==='d'&&ts.isIdentifier(n.expression.expression)&&n.expression.expression.text===requireName&&n.arguments.length>=2&&ts.isIdentifier(n.arguments[0])&&n.arguments[0].text===exportsName&&ts.isObjectLiteralExpression(n.arguments[1])){
   for(const p of n.arguments[1].properties){const k=propName(p.name,sf);if(k){const init=p.initializer;let expr=init?.getText(sf)||'';if(init&&ts.isArrowFunction(init))expr=init.body.getText(sf);else if(init&&ts.isFunctionExpression(init))expr=init.body.getText(sf);exports.set(k,expr);exportBindings.push({package:pkg,source_bundle:sourceBundle,module_id:moduleId,export_name:k,binding_expression:expr})}}
  }
  if(ts.isBinaryExpression(n)&&n.operatorToken.kind===ts.SyntaxKind.EqualsToken){const l=n.left;
   if(ts.isPropertyAccessExpression(l)&&ts.isIdentifier(l.expression)&&l.expression.text===exportsName){exports.set(l.name.text,n.right.getText(sf));exportBindings.push({package:pkg,source_bundle:sourceBundle,module_id:moduleId,export_name:l.name.text,binding_expression:n.right.getText(sf)});}
   if(ts.isElementAccessExpression(l)&&ts.isIdentifier(l.expression)&&l.expression.text===exportsName&&l.argumentExpression&&(ts.isStringLiteral(l.argumentExpression)||ts.isNumericLiteral(l.argumentExpression))){exports.set(l.argumentExpression.text,n.right.getText(sf));exportBindings.push({package:pkg,source_bundle:sourceBundle,module_id:moduleId,export_name:l.argumentExpression.text,binding_expression:n.right.getText(sf)});}
  }
  if(requireName&&ts.isCallExpression(n)&&ts.isIdentifier(n.expression)&&n.expression.text===requireName&&n.arguments.length&&ts.isNumericLiteral(n.arguments[0])){
   const a=n.arguments[0],par=n.parent;let local='',destructured=[];
   if(ts.isVariableDeclaration(par)&&par.initializer===n){if(ts.isIdentifier(par.name))local=par.name.text;else if(ts.isObjectBindingPattern(par.name))destructured=par.name.elements.map(e=>propName(e.propertyName||e.name,sf));}
   else if(ts.isBinaryExpression(par)&&par.right===n&&ts.isIdentifier(par.left))local=par.left.text;
   importCalls.push({target_module_id:a.text,local_binding:local,destructured_exports:destructured,property_references:[],property_reference_count:0});
   if(local&&!refsByLocal.has(local))refsByLocal.set(local,{props:new Set(),count:0});
  }
  if(ts.isPropertyAccessExpression(n)&&ts.isIdentifier(n.expression)&&refsByLocal.has(n.expression.text)){const r=refsByLocal.get(n.expression.text);r.props.add(n.name.text);r.count++;}
  else if(ts.isElementAccessExpression(n)&&ts.isIdentifier(n.expression)&&refsByLocal.has(n.expression.text)){const r=refsByLocal.get(n.expression.text),m=memberName(n);if(m)r.props.add(m);r.count++;}
  ts.forEachChild(n,visit);
 }
 if(fn.body)visit(fn.body);
 for(const im of importCalls){if(im.local_binding){const r=refsByLocal.get(im.local_binding);if(r){im.property_references=[...r.props].sort();im.property_reference_count=r.count;}}}
 const rec={package:pkg,source_bundle:sourceBundle,module_id:moduleId,parameter_list:params.join(','),exports_parameter:exportsName,require_parameter:requireName,export_count:exports.size,export_names:[...exports.keys()].sort(),import_call_count:importCalls.length,direct_numeric_import_ids:[...new Set(importCalls.map(x=>x.target_module_id))].sort(),function_bytes:Buffer.byteLength(code),function_sha256:crypto.createHash('sha256').update(code).digest('hex'),output_relative_path:path.relative(path.dirname(root),file).split(path.sep).join('/')};
 modules.push(rec);for(const x of importCalls)imports.push({package:pkg,source_bundle:sourceBundle,from_module_id:moduleId,...x});
 if((index+1)%250===0)process.stderr.write('parsed '+(index+1)+'/'+files.length+'\n');
}
const owners=new Map();for(const m of modules){if(!owners.has(m.module_id))owners.set(m.module_id,[]);owners.get(m.module_id).push(m)}
for(const e of imports){const dest=owners.get(e.target_module_id)||[];e.target_owner_count=dest.length;e.target_resolution=dest.length===0?'missing':dest.length===1?'unique':'ambiguous';e.target_exports=dest.length===1?dest[0].export_names.join(';'):'';e.intersecting_exports=dest.length===1?e.property_references.filter(p=>dest[0].export_names.includes(p)).join(';'):'';}
fs.mkdirSync(outRoot,{recursive:true});
writeCsv(path.join(outRoot,'DDZ_Stage187_NonPlugin_Webpack_Export_Inventory.csv'),modules,['package','source_bundle','module_id','parameter_list','exports_parameter','require_parameter','export_count','export_names','import_call_count','direct_numeric_import_ids','function_bytes','function_sha256','output_relative_path']);
writeCsv(path.join(outRoot,'DDZ_Stage187_NonPlugin_Webpack_Import_Symbol_Crosswalk.csv'),imports,['package','source_bundle','from_module_id','target_module_id','local_binding','destructured_exports','property_references','property_reference_count','target_owner_count','target_resolution','target_exports','intersecting_exports']);
writeCsv(path.join(outRoot,'DDZ_Stage187_NonPlugin_Webpack_Export_Bindings.csv'),exportBindings,['package','source_bundle','module_id','export_name','binding_expression']);
const summary={functions_seen:files.length,functions_parsed:modules.length,parse_errors:parseErrors.length,modules_with_exports:modules.filter(x=>x.export_count>0).length,total_export_names:modules.reduce((n,x)=>n+x.export_count,0),export_binding_rows:exportBindings.length,import_calls:imports.length,unique_import_ids:[...new Set(imports.map(x=>x.target_module_id))].length,unique_import_targets:imports.filter(x=>x.target_resolution==='unique').length,ambiguous_import_targets:imports.filter(x=>x.target_resolution==='ambiguous').length,missing_import_targets:imports.filter(x=>x.target_resolution==='missing').length,modules_with_property_reads:imports.filter(x=>x.property_reference_count>0).length,imports_with_export_name_intersections:imports.filter(x=>x.intersecting_exports).length,duplicate_module_ids:[...owners.entries()].filter(([,v])=>v.length>1).map(([id,v])=>({module_id:id,owners:v.map(x=>({package:x.package,source_bundle:x.source_bundle,exports:x.export_names}))})),parse_errors_detail:parseErrors,note:'Export identifiers are bundled/minified Webpack export keys, not original source-level symbol names. Property references are collected from direct local binding reads; same-name nested-scope shadowing, re-export chains, destructured aliases, and dynamic property access require separate analysis.'};
fs.writeFileSync(path.join(outRoot,'DDZ_Stage187_Machine_Summary.json'),JSON.stringify(summary,null,2)+'\n');console.log(JSON.stringify(summary,null,2));if(parseErrors.length)process.exitCode=1;
