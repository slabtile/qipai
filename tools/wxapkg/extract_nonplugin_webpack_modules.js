#!/usr/bin/env node
/*
 * Recover numeric Webpack module functions from ordinary DDZ Unity game bundles.
 * Requires Node.js and the TypeScript compiler API (`npm install -g typescript`).
 * Plugin packages are intentionally excluded: their modules are already covered by Stage182/183.
 */
const fs = require('fs');
const path = require('path');
const ts = require('typescript');

const [inputRoot, outerManifest, outputRoot, reportRoot] = process.argv.slice(2);
if (!inputRoot || !outerManifest || !outputRoot || !reportRoot) {
  console.error('Usage: node extract_nonplugin_webpack_modules.js <outer-modules-root> <outer-manifest.csv> <output-root> <report-root>');
  process.exit(2);
}
const PLUGIN_PACKAGES = new Set([
  '_-619296386_9.wxapkg', '_658309929_301.wxapkg',
  '_706558719_27.wxapkg', '_953756674_67.wxapkg'
]);
function parseCsvLine(line) {
  const out=[]; let cur='', quoted=false;
  for(let i=0;i<line.length;i++) {
    const c=line[i];
    if(c==='"' && quoted && line[i+1]==='"'){cur+='"';i++;}
    else if(c==='"') quoted=!quoted;
    else if(c===',' && !quoted){out.push(cur);cur='';}
    else cur+=c;
  }
  out.push(cur); return out;
}
function loadOuterManifest(file) {
  const lines=fs.readFileSync(file,'utf8').replace(/^\uFEFF/,'').split(/\r?\n/).filter(Boolean);
  const head=parseCsvLine(lines.shift());
  return lines.map(l=>Object.fromEntries(parseCsvLine(l).map((v,i)=>[head[i],v])));
}
function isNumericFunctionProperty(p) {
  return ts.isPropertyAssignment(p) && p.name && ts.isNumericLiteral(p.name) &&
    (ts.isFunctionExpression(p.initializer) || ts.isArrowFunction(p.initializer));
}
function findWebpackTables(sf) {
  const found=[];
  function walk(n) {
    if(ts.isObjectLiteralExpression(n) && ts.isBinaryExpression(n.parent) &&
       n.parent.right===n && n.parent.operatorToken.kind===ts.SyntaxKind.EqualsToken) {
      const left=n.parent.left;
      if(ts.isPropertyAccessExpression(left) && left.name.text==='modules') {
        const props=n.properties.filter(isNumericFunctionProperty);
        if(props.length) found.push({node:n,props});
      }
    }
    ts.forEachChild(n,walk);
  }
  walk(sf);
  return found;
}
function safeRel(moduleId) {
  const normal=moduleId.replace(/\\/g,'/');
  if(normal.startsWith('/') || normal.split('/').some(x=>x==='..' || x==='.' || x==='')) throw new Error('unsafe source module id: '+moduleId);
  return normal;
}
function parseFunction(fn, sf) {
  const params=fn.parameters.map(p=>p.name && ts.isIdentifier(p.name) ? p.name.text : p.name.getText(sf));
  const alias=params.length>=3 ? params[2] : null;
  const numericCalls=[], dynamicCalls=[];
  function visit(n) {
    if(alias && ts.isCallExpression(n) && ts.isIdentifier(n.expression) && n.expression.text===alias) {
      const a=n.arguments[0];
      if(a && ts.isNumericLiteral(a)) numericCalls.push(a.text);
      else if(a) dynamicCalls.push(a.getText(sf).slice(0,160));
    }
    ts.forEachChild(n,visit);
  }
  if(fn.body) visit(fn.body);
  return {params,alias,numericCalls,dynamicCalls,code:fn.getText(sf)};
}
function writeCsv(file, rows, cols) {
  fs.mkdirSync(path.dirname(file),{recursive:true});
  const esc=v=>{const s=String(v??'');return /[",\r\n]/.test(s)?'"'+s.replace(/"/g,'""')+'"':s;};
  fs.writeFileSync(file,cols.join(',')+'\n'+rows.map(r=>cols.map(c=>esc(r[c])).join(',')).join('\n')+'\n');
}
const outer=loadOuterManifest(outerManifest);
const sourceRows=outer.filter(r=>!PLUGIN_PACKAGES.has(r.package));
const sourceRowByPath=new Map(sourceRows.map(r=>[r.output_relative_path,r]));
const sources=[...new Set(sourceRows.map(r=>path.join(inputRoot,r.output_relative_path)))];
const packageTables=[],modules=[],edges=[],errors=[];
for(const file of sources) {
  if(!fs.existsSync(file)){errors.push({file,error:'outer module file missing'});continue;}
  const rel=path.relative(inputRoot,file).split(path.sep);
  const pkg=rel[0]; if(PLUGIN_PACKAGES.has(pkg))continue;
  const sourceRel=rel.slice(1).join('/');
  const code=fs.readFileSync(file,'utf8');
  // Avoid parsing ordinary wrapper-only files; only bundle entries with an explicit .modules assignment hold Webpack tables.
  if(!/\.modules\s*=\s*\{/.test(code)) continue;
  const sf=ts.createSourceFile(file,code,ts.ScriptTarget.Latest,true,ts.ScriptKind.JS);
  const tables=findWebpackTables(sf);
  for(let ti=0;ti<tables.length;ti++) {
    const table=tables[ti], local=[];
    for(const prop of table.props) {
      const id=prop.name.text, fn=prop.initializer, rec=parseFunction(fn,sf);
      const moduleId=sourceRowByPath.get(rel.join('/'))?.module_id || '';
      const sourceStem=sourceRel.replace(/\.js$/,'');
      const targetDir=path.join(outputRoot,pkg,...sourceStem.split('/'),'webpack_modules');
      fs.mkdirSync(targetDir,{recursive:true});
      const target=path.join(targetDir,id+'.function.js');
      if(!fs.existsSync(target)) fs.writeFileSync(target,rec.code+'\n');
      const row={package:pkg,source_bundle:sourceRel,outer_module_id:moduleId,table_index:ti,webpack_module_id:id,
        parameter_list:rec.params.join(','),require_alias:rec.alias||'',numeric_require_count:rec.numericCalls.length,
        numeric_require_ids:[...new Set(rec.numericCalls)].join(';'),dynamic_require_count:rec.dynamicCalls.length,
        dynamic_require_samples:rec.dynamicCalls.slice(0,10).join(' | '),function_bytes:Buffer.byteLength(rec.code),
        function_sha256:require('crypto').createHash('sha256').update(rec.code).digest('hex'),
        output_relative_path:path.relative(outputRoot,target).split(path.sep).join('/')};
      local.push(row); modules.push(row);
    }
    const ids=new Set(local.map(m=>m.webpack_module_id));
    for(const m of local) for(const to of [...new Set(m.numeric_require_ids?m.numeric_require_ids.split(';'):[])])
      edges.push({package:pkg,source_bundle:sourceRel,from_module_id:m.webpack_module_id,to_module_id:to,resolved:ids.has(to)});
    packageTables.push({package:pkg,source_bundle:sourceRel,outer_module_id:local[0]?.outer_module_id||'',table_index:ti,module_count:local.length,
      unique_module_id_count:ids.size,duplicate_module_ids:local.length-ids.size,source_bytes:Buffer.byteLength(code)});
  }
  if(sf.parseDiagnostics?.length) errors.push({file,error:'outer wrapper parse diagnostics: '+sf.parseDiagnostics.length});
}
const moduleOwners=new Map();
for(const m of modules){if(!moduleOwners.has(m.webpack_module_id))moduleOwners.set(m.webpack_module_id,[]);moduleOwners.get(m.webpack_module_id).push(m)}
for(const e of edges){
  const owners=moduleOwners.get(e.to_module_id)||[];
  e.target_owner_count=owners.length;
  e.target_source_bundle=owners.length===1?owners[0].source_bundle:'';
  e.target_outer_module_id=owners.length===1?owners[0].outer_module_id:'';
  e.resolution_scope=owners.length===0?'unresolved':owners.length>1?'ambiguous':
    (owners[0].package===e.package && owners[0].source_bundle===e.source_bundle?'same_bundle':'cross_bundle');
  e.resolved_global=owners.length===1;
}
const resolved=edges.filter(e=>e.resolved_global).length;
const sameBundle=edges.filter(e=>e.resolution_scope==='same_bundle').length;
const crossBundle=edges.filter(e=>e.resolution_scope==='cross_bundle').length;
const summary={outer_module_records:outer.length,plugin_outer_module_records:outer.length-sourceRows.length,
  ordinary_outer_module_records:sourceRows.length,ordinary_source_files:sources.length,
  webpack_tables:packageTables.length,webpack_module_functions:modules.length,
  unique_package_module_ids:[...new Set(modules.map(m=>m.package+'|'+m.source_bundle+'|'+m.webpack_module_id))].length,
  module_id_collisions:[...moduleOwners.entries()].filter(([,v])=>v.length>1).map(([id,v])=>({module_id:id,owners:v.map(x=>({package:x.package,source_bundle:x.source_bundle}))})),
  numeric_require_edges:edges.length,numeric_require_uniquely_resolved:resolved,
  numeric_require_not_uniquely_resolved:edges.length-resolved,
  numeric_require_ambiguous:edges.filter(e=>e.resolution_scope==='ambiguous').length,
  numeric_require_missing:edges.filter(e=>e.resolution_scope==='unresolved').length,
  same_bundle_edges:sameBundle,cross_bundle_edges:crossBundle,ambiguous_edges:edges.filter(e=>e.resolution_scope==='ambiguous').length,
  numeric_require_resolution_percent:edges.length?Number((resolved/edges.length*100).toFixed(2)):100,
  modules_with_dynamic_numeric_alias_calls:modules.filter(m=>Number(m.dynamic_require_count)>0).length,
  extraction_errors:errors,note:'Webpack function extracts preserve bundled function expressions; they are not original authoring source files. Plugin module tables are excluded because Stage182/183 already cover them.'};
fs.mkdirSync(reportRoot,{recursive:true});
writeCsv(path.join(reportRoot,'DDZ_Stage186_NonPlugin_Webpack_Module_Inventory.csv'),modules,
 ['package','source_bundle','outer_module_id','table_index','webpack_module_id','parameter_list','require_alias','numeric_require_count','numeric_require_ids','dynamic_require_count','dynamic_require_samples','function_bytes','function_sha256','output_relative_path']);
writeCsv(path.join(reportRoot,'DDZ_Stage186_NonPlugin_Webpack_Table_Summary.csv'),packageTables,
 ['package','source_bundle','outer_module_id','table_index','module_count','unique_module_id_count','duplicate_module_ids','source_bytes']);
writeCsv(path.join(reportRoot,'DDZ_Stage186_NonPlugin_Webpack_Require_Graph.csv'),edges,
 ['package','source_bundle','from_module_id','to_module_id','resolved','target_owner_count','target_source_bundle','target_outer_module_id','resolution_scope','resolved_global']);
fs.writeFileSync(path.join(reportRoot,'DDZ_Stage186_Machine_Summary.json'),JSON.stringify(summary,null,2)+'\n');
console.log(JSON.stringify(summary,null,2));
if(errors.length)process.exitCode=1;
