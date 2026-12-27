#!/usr/bin/env node
// Resolve algorithm facade exports to implementation classes and collect member names.
// Requires: npm install --global typescript
const fs=require('fs'),path=require('path'),ts=require('typescript');
const [root,out]=process.argv.slice(2);
if(!root||!out)throw Error('usage: node resolve_card_algorithm_symbols.js <recovered_modules_root> <output_dir>');
const defs={
 algorithm:['_-1081621921_481.wxapkg','src/Unity/ModuleCardAlgorithm/game.js','26701'],
 algorithmImpl:['_-1081621921_481.wxapkg','src/Unity/ModuleCardAlgorithm/game.js','39650'],
 cardBaseFacade:['_1481313678_481.wxapkg','src/Unity/ModuleCardAlgorithmBase/game.js','12432'],
 cardBaseImpl:['_1481313678_481.wxapkg','src/Unity/ModuleCardAlgorithmBase/game.js','87074']
};
const file=(d)=>path.join(root,d[0],d[1].replace(/\.js$/,''),'webpack_modules',d[2]+'.function.js');
const src=Object.fromEntries(Object.entries(defs).map(([k,d])=>[k,fs.readFileSync(file(d),'utf8')]));
function parse(s,name){return ts.createSourceFile(name,'const __fn=(\n'+s+'\n);',ts.ScriptTarget.Latest,true,ts.ScriptKind.JS)}
function fn(sf){let n=sf.statements[0].declarationList.declarations[0].initializer;while(ts.isParenthesizedExpression(n))n=n.expression;return n}
const ast=Object.fromEntries(Object.entries(src).map(([k,v])=>[k,parse(v,k)])),fns=Object.fromEntries(Object.entries(ast).map(([k,v])=>[k,fn(v)]));
function exports(n,sf){const p=n.parameters.map(x=>x.name.text),out=new Map;function walk(x){if(ts.isCallExpression(x)&&ts.isPropertyAccessExpression(x.expression)&&x.expression.name.text==='d'&&x.arguments[0]?.getText(sf)===p[1]&&ts.isObjectLiteralExpression(x.arguments[1]))for(const q of x.arguments[1].properties){const k=q.name?.text;if(k){let v=q.initializer;if(ts.isArrowFunction(v))v=v.body;out.set(k,v.getText(sf))}}ts.forEachChild(x,walk)}walk(n.body);return out}
function imports(n,sf){const rq=n.parameters[2].name.text,out=[];function walk(x){if(ts.isVariableDeclaration(x)&&x.initializer&&ts.isCallExpression(x.initializer)&&x.initializer.expression.getText(sf)===rq&&ts.isNumericLiteral(x.initializer.arguments[0]))out.push({local:x.name.getText(sf),id:x.initializer.arguments[0].text});ts.forEachChild(x,walk)}walk(n.body);return out}
const maps=Object.fromEntries(Object.entries(fns).map(([k,v])=>[k,exports(v,ast[k])]));
function members(code,name){const sf=parse(code,name),n=fn(sf),rows=[];function walk(x){if(ts.isVariableDeclaration(x)&&x.name.getText(sf)===name&&x.initializer&&ts.isClassExpression(x.initializer))for(const m of x.initializer.members)if(m.name)rows.push(m.name.getText(sf));ts.forEachChild(x,walk)}walk(n.body);return rows}
function resolve(map,facade,impl,implCode,kind){const req=imports(fns[facade],ast[facade]),rows=[];for(const [name,v] of map){const m=/^([A-Za-z_$][\w$]*)\.([A-Za-z_$][\w$]*)$/.exec(v);if(!m)continue;const r=req.find(x=>x.local===m[1]);if(!r)continue;const implExpr=impl.get(m[2])||'',local=/^([A-Za-z_$][\w$]*)$/.exec(implExpr)?.[1]||'';rows.push({kind,public_symbol:name,implementation_module_id:r.id,implementation_export:m[2],local_binding:local,members:local?members(implCode,local):[]})}return rows}
const rows=[...resolve(maps.algorithm, 'algorithm','algorithmImpl',src.algorithmImpl,'ModuleCardAlgorithm'),...resolve(maps.cardBaseFacade,'cardBaseFacade','cardBaseImpl',src.cardBaseImpl,'ModuleCardAlgorithmBase')];
if(rows.length!==91||rows.some(x=>!x.local_binding))throw Error('Unexpected unresolved public symbol set: '+rows.length);
fs.mkdirSync(out,{recursive:true});
const q=x=>{x=String(x??'');return /[",\r\n]/.test(x)?'"'+x.replace(/"/g,'""')+'"':x};
function csv(p,rs,cols){fs.writeFileSync(path.join(out,p),cols.join(',')+'\n'+rs.map(r=>cols.map(c=>q(Array.isArray(r[c])?r[c].join(';'):r[c])).join(',')).join('\n')+'\n')}
csv('DDZ_Stage188_Card_Algorithm_Public_Class_Map.csv',rows,['kind','public_symbol','implementation_module_id','implementation_export','local_binding','members']);
const flat=rows.flatMap(r=>r.members.map(m=>({kind:r.kind,public_symbol:r.public_symbol,module_id:r.implementation_module_id,local_binding:r.local_binding,member:m})));
csv('DDZ_Stage188_Card_Algorithm_Class_Members.csv',flat,['kind','public_symbol','module_id','local_binding','member']);
const result={public_symbols:rows.length,algorithm:rows.filter(x=>x.kind==='ModuleCardAlgorithm').length,card_base:rows.filter(x=>x.kind==='ModuleCardAlgorithmBase').length,member_evidence_rows:flat.length,unresolved:rows.filter(x=>!x.local_binding).length};
fs.writeFileSync(path.join(out,'DDZ_Stage188_Machine_Metrics.json'),JSON.stringify(result,null,2)+'\n');console.log(JSON.stringify(result));
