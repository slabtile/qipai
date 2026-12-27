#!/usr/bin/env node
/* Stage189 static call-flow extractor for the DDZ recovered Webpack modules.
 * Requires TypeScript compiler API: npm install --global typescript.
 * Usage: node trace_card_flow.js <recovered_modules_root> <output_dir>
 */
const fs=require('fs'),path=require('path'),ts=require('typescript');
const [root,out]=process.argv.slice(2);
if(!root||!out)throw Error('usage: node trace_card_flow.js <recovered_modules_root> <output_dir>');
const cases=[
['ModuleInGameBase','_-1565087784_481.wxapkg','src/Unity/ModuleInGameBase/game.js',['63654','27115','88126','61339','31526','46781']],
['ModuleCardAlgorithm','_-1081621921_481.wxapkg','src/Unity/ModuleCardAlgorithm/game.js',['26701','39650']],
['ModuleCardAlgorithmBase','_1481313678_481.wxapkg','src/Unity/ModuleCardAlgorithmBase/game.js',['12432','87074']]
];
function getFile(pkg,member,id){return path.join(root,pkg,member.replace(/\.js$/,''),'webpack_modules',id+'.function.js')}
function textOf(n,sf){return n?n.getText(sf):''}
function calleeName(n){if(ts.isIdentifier(n))return n.text;if(ts.isPropertyAccessExpression(n))return calleeName(n.expression)+'.'+n.name.text;if(ts.isElementAccessExpression(n))return calleeName(n.expression)+'['+textOf(n.argumentExpression)+']';return n.kind===ts.SyntaxKind.SuperKeyword?'super':textOf(n).slice(0,140)}
function getFunc(sf){let n=sf.statements[0].declarationList.declarations[0].initializer;while(n&&ts.isParenthesizedExpression(n))n=n.expression;return n}
let summary=[],methods=[],edges=[],snippets=[];
for(const [role,pkg,member,ids] of cases){for(const id of ids){const file=getFile(pkg,member,id);if(!fs.existsSync(file)){summary.push({role,id,error:'missing'});continue;}const code=fs.readFileSync(file,'utf8').trimEnd(),sf=ts.createSourceFile(id+'.js','const __f=(\n'+code+'\n);',ts.ScriptTarget.Latest,true,ts.ScriptKind.JS),fn=getFunc(sf),vars=new Map(),imports=[];
function collect(n){if(ts.isVariableDeclaration(n)&&ts.isIdentifier(n.name)){if(n.initializer&&ts.isCallExpression(n.initializer)&&ts.isIdentifier(n.initializer.expression)&&fn.parameters[2]&&ts.isIdentifier(fn.parameters[2].name)&&n.initializer.expression.text===fn.parameters[2].name.text&&ts.isNumericLiteral(n.initializer.arguments[0]))imports.push({local:n.name.text,target:n.initializer.arguments[0].text})}if(ts.isClassDeclaration(n)&&n.name)vars.set(n.name.text,n);if(ts.isVariableDeclaration(n)&&ts.isIdentifier(n.name)&&n.initializer&&ts.isClassExpression(n.initializer))vars.set(n.name.text,n.initializer);ts.forEachChild(n,collect)}collect(fn.body);
summary.push({role,module_id:id,classes:[...vars.keys()],imports});
for(const [cn,cl] of vars){for(const m of cl.members||[]){if(!(ts.isMethodDeclaration(m)||ts.isConstructorDeclaration(m)||ts.isGetAccessor(m)||ts.isSetAccessor(m))||!m.body)continue;const mn=ts.isConstructorDeclaration(m)?'constructor':textOf(m.name,sf).replace(/^['"]|['"]$/g,''),calls=[],thisCalls=[],ifTests=[],switchTests=[],numericLiterals=new Set();let callsTotal=0;
function walk(n){if(ts.isCallExpression(n)){callsTotal++;const cal=calleeName(n.expression),args=n.arguments.map(a=>textOf(a,sf).slice(0,160));calls.push({role,module_id:id,class_name:cn,method:mn,callee:cal,args,position:n.getStart(sf)});if(cal.startsWith('this.'))thisCalls.push(cal.slice(5))}if(ts.isIfStatement(n))ifTests.push(textOf(n.expression,sf).slice(0,250));if(ts.isSwitchStatement(n))switchTests.push(textOf(n.expression,sf).slice(0,180));if(ts.isNumericLiteral(n))numericLiterals.add(n.text);ts.forEachChild(n,walk)}walk(m.body);
const body=textOf(m.body,sf);methods.push({role,module_id:id,class_name:cn,method:mn,static:!!m.modifiers?.some(x=>x.kind===ts.SyntaxKind.StaticKeyword),params:m.parameters.map(p=>textOf(p.name,sf)),body_bytes:Buffer.byteLength(body),call_count:callsTotal,if_count:ifTests.length,switch_count:switchTests.length,this_calls:[...new Set(thisCalls)],if_conditions:ifTests,switch_discriminants:switchTests,numeric_literals:[...numericLiterals],start:m.getStart(sf),end:m.end});edges.push(...calls);
if(['GetGiveCardSetHint','GetTrustGiveCardSet','GetTrustGiveCardsOld','GetTrustGiveCardsNew','OnEventNotifyWildCard','SetPlayingMethod','SelectHint','DoTrust','DoTrustRunFast','IntelligenceGive','FindCardTypesPossible'].includes(mn))snippets.push({role,module_id:id,class_name:cn,method:mn,body})}}}}
fs.mkdirSync(out,{recursive:true});
function csv(file,rows,cols){const esc=v=>{let s=Array.isArray(v)?v.join(';'):typeof v==='object'&&v!==null?JSON.stringify(v):String(v??'');return /[",\r\n]/.test(s)?'"'+s.replace(/"/g,'""')+'"':s};fs.writeFileSync(path.join(out,file),cols.join(',')+'\n'+rows.map(r=>cols.map(c=>esc(r[c])).join(',')).join('\n')+'\n')}
csv('DDZ_Stage189_Key_Class_Method_Manifest.csv',methods,['role','module_id','class_name','method','static','params','body_bytes','call_count','if_count','switch_count','this_calls','if_conditions','switch_discriminants','numeric_literals','start','end']);
csv('DDZ_Stage189_Key_Call_Evidence.csv',edges,['role','module_id','class_name','method','callee','args','position']);
fs.writeFileSync(path.join(out,'DDZ_Stage189_Module_Import_Inventory.json'),JSON.stringify(summary,null,2)+'\n');
fs.writeFileSync(path.join(out,'DDZ_Stage189_Key_Method_Bodies.json'),JSON.stringify(snippets,null,2)+'\n');
console.log(JSON.stringify({modules:summary.map(x=>({role:x.role,id:x.module_id,classes:x.classes,imports:x.imports})),methods:methods.length,callEdges:edges.length,snippets:snippets.length},null,2));
