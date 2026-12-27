#!/usr/bin/env node
// Stage191: extract effective CheckCardType and CardCountValidy implementations for all registered algorithms.
// Requires TypeScript Compiler API. Usage:
// node extract_algorithm_checks_stage191.js <recovered_modules_root> <stage190_dir> <output_dir>
const fs=require('fs'),path=require('path'),ts=require('typescript');
const [root,stage190,out]=process.argv.slice(2);
if(!root||!stage190||!out)throw Error('usage: node extract_algorithm_checks_stage191.js <recovered_modules_root> <stage190_dir> <output_dir>');
const pkg='_-1081621921_481.wxapkg',member='src/Unity/ModuleCardAlgorithm/game.js',basePkg='_1481313678_481.wxapkg',baseMember='src/Unity/ModuleCardAlgorithmBase/game.js';
const file=(p,m,id)=>path.join(root,p,m.replace(/\.js$/,''),'webpack_modules',id+'.function.js');
const code=fs.readFileSync(file(pkg,member,'39650'),'utf8'),baseCode=fs.readFileSync(file(basePkg,baseMember,'87074'),'utf8');
const sf=ts.createSourceFile('39650.js','const __fn=(\n'+code+'\n);',ts.ScriptTarget.Latest,true,ts.ScriptKind.JS);
let fn=sf.statements[0].declarationList.declarations[0].initializer;while(ts.isParenthesizedExpression(fn))fn=fn.expression;
function readCsv(p){const ls=fs.readFileSync(p,'utf8').replace(/^\uFEFF/,'').trim().split(/\r?\n/),h=ls.shift().split(',');return ls.map(l=>{const a=[];let s='',q=false;for(let i=0;i<l.length;i++){const c=l[i];if(c==='"'&&q&&l[i+1]==='"'){s+='"';i++}else if(c==='"')q=!q;else if(c===','&&!q){a.push(s);s=''}else s+=c}a.push(s);return Object.fromEntries(h.map((k,i)=>[k,a[i]||'']))})}
const registrations=readCsv(path.join(stage190,'DDZ_Stage190_Registered_Algorithm_Inventory.csv'));
const methods=new Map(),classes=new Map(),tx=n=>n?n.getText(sf):'';
function walk(n){
 if(ts.isVariableDeclaration(n)&&ts.isIdentifier(n.name)&&n.initializer&&ts.isClassExpression(n.initializer)){
  const name=n.name.text,heritage=n.initializer.heritageClauses?.flatMap(h=>h.types.map(t=>tx(t.expression)))||[];
  classes.set(name,{class_name:name,base_class:heritage[0]||''});
  for(const m of n.initializer.members)if(m.name){const mn=tx(m.name).replace(/^['"]|['"]$/g,'');methods.set(name+'.'+mn,{owner:name,name:mn,params:m.parameters?.map(x=>tx(x.name))||[],body:m.body?tx(m.body):'',bytes:m.getText(sf).length,kind:'class-method'})}
 }
 if(ts.isBinaryExpression(n)&&n.operatorToken.kind===ts.SyntaxKind.EqualsToken&&ts.isPropertyAccessExpression(n.left)&&ts.isPropertyAccessExpression(n.left.expression)&&n.left.expression.name.text==='prototype'&&(ts.isFunctionExpression(n.right)||ts.isArrowFunction(n.right))){
  const owner=n.left.expression.expression.getText(sf),name=n.left.name.text;
  if(!methods.has(owner+'.'+name))methods.set(owner+'.'+name,{owner,name,params:n.right.parameters.map(x=>tx(x.name)),body:tx(n.right.body),bytes:n.right.getText(sf).length,kind:'prototype-assignment'});
 }
 ts.forEachChild(n,walk)
}
walk(fn.body);
function resolve(cls,name){const chain=[],seen=new Set();let cur=cls;while(cur&&!seen.has(cur)){seen.add(cur);chain.push(cur);const m=methods.get(cur+'.'+name);if(m)return{method:m,chain,owner:cur};cur=classes.get(cur)?.base_class||''}return{method:null,chain,owner:''}}
const cardEnumMatch=/h=\{([^}]+)\},jt=h/.exec(baseCode);if(!cardEnumMatch)throw Error('CardType enum not found');
const cardTypeEnum={};for(const p of cardEnumMatch[1].split(',')){const m=/^([A-Z0-9_]+):(-?\d+)$/.exec(p);if(m)cardTypeEnum[m[1]]=+m[2]}
const cardNameByValue=new Map(Object.entries(cardTypeEnum).map(([k,v])=>[String(v),k]));
const bodies=[],rows=[],counts=[],modeCross=[];
function inspectCalls(body){
 const wrap='function __probe(e,t){'+body+'}',s=ts.createSourceFile('probe.js',wrap,ts.ScriptTarget.Latest,true,ts.ScriptKind.JS),tx2=n=>n?n.getText(s):'',calls=[],conditions=[],types=[];
 function callee(n){if(ts.isIdentifier(n))return n.text;if(ts.isPropertyAccessExpression(n))return callee(n.expression)+'.'+n.name.text;return tx2(n)}
 function w(n){if(ts.isCallExpression(n)){const c=callee(n.expression),args=n.arguments.map(a=>tx2(a).slice(0,180));calls.push({callee:c,args});if(c.endsWith('.SetCardTypeAndMaxLevel')||c==='SetCardTypeAndMaxLevel')types.push({callee:c,card_type_expression:args[0]||'',max_level_expression:args[1]||''})}if(ts.isIfStatement(n))conditions.push({kind:'if',expression:tx2(n.expression).slice(0,420)});if(ts.isSwitchStatement(n))conditions.push({kind:'switch',expression:tx2(n.expression).slice(0,240)});ts.forEachChild(n,w)}
 w(s);return{calls,conditions,types,parse_errors:s.parseDiagnostics?.length||0}
}
for(const r of registrations){
 const cls=r.algorithm_class,cc=resolve(cls,'CheckCardType'),cv=resolve(cls,'CardCountValidy'),check=cc.method,count=cv.method;
 if(!check||!count)throw Error('Missing effective method for '+r.algorithm_enum);
 const analysis=inspectCalls(check.body),cardExpr=[...new Set(analysis.types.map(x=>x.card_type_expression).filter(Boolean))];
 const cardNames=[...new Set(cardExpr.map(x=>{if(/^-?\d+$/.test(x))return cardNameByValue.get(x)||'';const m=/CARD_TYPE_[A-Z0-9_]+/.exec(x);return m?.[0]||''}).filter(Boolean))];
 const clsCtor=methods.get(cls+'.ctor')?.body||'',mark=cls+'.prototype.',end=clsCtor.indexOf('_0_params.apply'),pos=end>=0?clsCtor.lastIndexOf(mark,end):-1,helperName=pos>=0?clsCtor.slice(pos+mark.length,end+'_0_params'.length):'';
 const initMethod=helperName?methods.get(cls+'.'+helperName):null;
 const helperMatch=helperName?new RegExp(cls.replace(/\$/g,'\\$')+'\\.prototype\\.'+helperName+'=function\\([^)]*\\)\\{([^}]*)\\}').exec(code):null;
 const initBody=helperMatch?'{'+helperMatch[1]+'}':(initMethod?.body||'');
 const initBaseCall=/([A-Za-z_$][\w$]*)\.prototype\.([A-Za-z0-9_$]+)\.call\(this,([^)]*)\)/.exec(initBody);
 const row={algorithm_enum:r.algorithm_enum,algorithm_value:r.algorithm_value,algorithm_class:cls,extends_class:classes.get(cls)?.base_class||'',check_owner:cc.owner,check_status:cc.owner===cls?'own':'inherited',check_inheritance:cc.chain.join('>'),card_count_owner:cv.owner,card_count_status:cv.owner===cls?'own':'inherited',card_count_inheritance:cv.chain.join('>'),card_count_expression:count.body,constructor_helper:helperName,parent_init_owner:initBaseCall?.[1]||'',parent_init_method:initBaseCall?.[2]||'',parent_init_argument:initBaseCall?.[3]||'',check_params:check.params.join(','),check_bytes:check.bytes,if_count:analysis.conditions.filter(x=>x.kind==='if').length,switch_count:analysis.conditions.filter(x=>x.kind==='switch').length,call_count:analysis.calls.length,card_type_expressions:cardExpr.join(';'),card_type_names:cardNames.join(';'),parse_errors:analysis.parse_errors};
 rows.push(row);
 counts.push({algorithm_enum:r.algorithm_enum,algorithm_value:r.algorithm_value,algorithm_class:cls,card_count_expression:row.card_count_expression,constructor_helper:helperName,parent_init_owner:row.parent_init_owner,parent_init_method:row.parent_init_method,parent_init_argument:row.parent_init_argument});
 bodies.push({algorithm_enum:r.algorithm_enum,algorithm_value:r.algorithm_value,algorithm_class:cls,extends_class:row.extends_class,check_owner:cc.owner,check_inheritance:cc.chain,check_method:check,card_count_owner:cv.owner,card_count_inheritance:cv.chain,card_count_method:count,constructor_helper:initBody,check_analysis:analysis});
}
const enumRows=Object.entries(cardTypeEnum).map(([name,value])=>({card_type_name:name,card_type_value:value})).sort((a,b)=>a.card_type_value-b.card_type_value);
const modeRows=readCsv(path.join(stage190,'DDZ_Stage190_PlayMethod_Algorithm_Registry.csv'));
for(const m of modeRows){const playValues=(m.playing_method||'').split(';').filter(Boolean),algoValues=(m.algorithm_values||'').split(';').filter(Boolean);for(const play of playValues)for(const v of algoValues){const r=registrations.find(x=>x.algorithm_value===v);if(r){const a=rows.find(x=>x.algorithm_enum===r.algorithm_enum);modeCross.push({playing_method:play,rule_name:m.rule_name,algorithm_value:v,algorithm_enum:r.algorithm_enum,algorithm_class:r.algorithm_class,check_status:a.check_status,card_type_names:a.card_type_names})}}}
const helpers=[];function helperWalk(n){if(ts.isBinaryExpression(n)&&ts.isPropertyAccessExpression(n.left)&&n.left.name.text==='CheckCardsBombCardPossible'&&(ts.isFunctionExpression(n.right)||ts.isArrowFunction(n.right)))helpers.push({name:'CheckCardsBombCardPossible',body:tx(n.right.body),params:n.right.parameters.map(p=>tx(p.name))});ts.forEachChild(n,helperWalk)}helperWalk(fn.body);
fs.mkdirSync(out,{recursive:true});const esc=v=>{v=String(v??'');return /[",\r\n]/.test(v)?'"'+v.replace(/"/g,'""')+'"':v};function csv(name,rs,cols){fs.writeFileSync(path.join(out,name),cols.join(',')+'\n'+rs.map(r=>cols.map(c=>esc(r[c])).join(',')).join('\n')+'\n')}
csv('DDZ_Stage191_Algorithm_CheckCardType_Index.csv',rows,['algorithm_enum','algorithm_value','algorithm_class','extends_class','check_owner','check_status','check_inheritance','card_count_owner','card_count_status','card_count_inheritance','card_count_expression','constructor_helper','parent_init_owner','parent_init_method','parent_init_argument','check_params','check_bytes','if_count','switch_count','call_count','card_type_expressions','card_type_names','parse_errors']);
csv('DDZ_Stage191_Algorithm_CardCount_Rules.csv',counts,['algorithm_enum','algorithm_value','algorithm_class','card_count_expression','constructor_helper','parent_init_owner','parent_init_method','parent_init_argument']);
csv('DDZ_Stage191_CardType_Enum.csv',enumRows,['card_type_value','card_type_name']);
csv('DDZ_Stage191_Algorithm_Mode_Check_Crosswalk.csv',modeCross,['playing_method','rule_name','algorithm_value','algorithm_enum','algorithm_class','check_status','card_type_names']);
fs.writeFileSync(path.join(out,'DDZ_Stage191_CheckCardType_Bodies.json'),JSON.stringify(bodies,null,2)+'\n');
fs.writeFileSync(path.join(out,'DDZ_Stage191_Algorithm_Helpers.json'),JSON.stringify(helpers,null,2)+'\n');
const summary={registered_algorithms:registrations.length,algorithms_with_effective_check:rows.length,own_check_implementations:rows.filter(x=>x.check_status==='own').length,inherited_check_implementations:rows.filter(x=>x.check_status==='inherited').length,total_if_conditions:rows.reduce((n,x)=>n+x.if_count,0),total_check_calls:rows.reduce((n,x)=>n+x.call_count,0),total_mode_algorithm_assignments:modeCross.length,card_type_enum_count:enumRows.length,helpers:helpers.map(x=>({name:x.name,params:x.params,bytes:x.body.length})),method_body_json_bytes:Buffer.byteLength(JSON.stringify(bodies)),note:'AST extraction of effective CheckCardType, CardCountValidy and inherited constructor parameters. Mode crosswalk reads the Stage190 committed schema (playing_method/algorithm_values).'};
fs.writeFileSync(path.join(out,'DDZ_Stage191_Machine_Summary.json'),JSON.stringify(summary,null,2)+'\n');
console.log(JSON.stringify(summary,null,2));
