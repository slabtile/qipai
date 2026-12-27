#!/usr/bin/env node
// Stage192: recover shared card-algorithm helper methods and their algorithm usage.
// Usage: node extract_shared_card_helpers_stage192.js <recovered_modules_root> <stage191_dir> <output_dir>
const fs=require('fs'),path=require('path'),ts=require('typescript');
const [root,stage191,out]=process.argv.slice(2);
if(!root||!stage191||!out)throw Error('usage: node extract_shared_card_helpers_stage192.js <recovered_modules_root> <stage191_dir> <output_dir>');
const inputs=[
 {label:'ModuleCardAlgorithm',pkg:'_-1081621921_481.wxapkg',member:'src/Unity/ModuleCardAlgorithm/game.js',id:'39650'},
 {label:'ModuleCardAlgorithmBase',pkg:'_1481313678_481.wxapkg',member:'src/Unity/ModuleCardAlgorithmBase/game.js',id:'87074'}
];
const targets=new Set([
 'CheckCardsJokerPossible','GetCardsMaxNumberCount','CheckCardsTuplePossible','CheckContinue3Tuple','CheckContinueBomb','GetANumberWithoutChangeCard','AddChangedCard3Tuple','Add4TuplePlus2Single',
 'HaveKingBoom','RemoveKingAnd2','RemoveKingAndLevelCard','RemoveKingAndWildCard','RemoveBoom','RemoveBombCard','FindBooms','FindBoomsBase','FindBoomsDuoJin','CompareShapeByMaxLevel','IsFirstCardsBig','IsFirstCardsBigBigTwo',
 'GetAllBombCardType','GetPlayingMethod','SetPlayingMethod','SetCardRuleType','RegCardAlgorithm','ExecuteCardTypeCheck',
 'NumberToLevel','LevelToNumber','LevelToPoint','WildCheck','BombCardCheck','IsWild','IsBombCard','IsWildChanged','bigger',
 'SetCardTypeAndMaxLevel','GetLevelTuple','GetLevelTuple4CSharp','GetLevelTuple4Mahjong','IsFlush','GetWildCardCount','GetBombCardCount','SortByLevel','MaxLevel','CardType','ResetWildChange','ResetBombCardLevel','UpdateLevel','GetCards','GetCardsByNumber','AddCard','DelCards','GetCardsMaxNumberCount'
]);
function parseModule(input){
 const file=path.join(root,input.pkg,input.member.replace(/\.js$/,''),'webpack_modules',input.id+'.function.js');
 const code=fs.readFileSync(file,'utf8'),sf=ts.createSourceFile(input.id+'.js','const __fn=(\n'+code+'\n);',ts.ScriptTarget.Latest,true,ts.ScriptKind.JS);
 let fn=sf.statements[0]?.declarationList?.declarations[0]?.initializer;while(fn&&ts.isParenthesizedExpression(fn))fn=fn.expression;
 const methods=new Map(),classes=new Map();
 function walk(n){
  if(ts.isVariableDeclaration(n)&&ts.isIdentifier(n.name)&&n.initializer&&ts.isClassExpression(n.initializer)){
   const owner=n.name.text,heritage=n.initializer.heritageClauses?.flatMap(h=>h.types.map(t=>t.expression.getText(sf)))||[];
   classes.set(owner,{owner,base_class:heritage[0]||'',start:n.getStart(sf),bytes:n.initializer.getText(sf).length});
   for(const m of n.initializer.members)if(m.name){const name=m.name.getText(sf).replace(/^['"]|['"]$/g,'');methods.set(owner+'.'+name,{module:input.label,owner,name,static:false,params:m.parameters?.map(p=>p.name.getText(sf))||[],body:m.body?.getText(sf)||'',bytes:m.getText(sf).length,start:m.getStart(sf),kind:'class-method'});}
  }
  if(ts.isBinaryExpression(n)&&n.operatorToken.kind===ts.SyntaxKind.EqualsToken&&ts.isPropertyAccessExpression(n.left)&&(ts.isFunctionExpression(n.right)||ts.isArrowFunction(n.right))){
   const left=n.left;let owner='',name='',staticMethod=false;
   if(ts.isPropertyAccessExpression(left.expression)&&left.expression.name.text==='prototype'){owner=left.expression.expression.getText(sf);name=left.name.text;}
   else if(ts.isIdentifier(left.expression)){owner=left.expression.text;name=left.name.text;staticMethod=true;}
   if(owner&&targets.has(name))methods.set(owner+'.'+name,{module:input.label,owner,name,static:staticMethod,params:n.right.parameters.map(p=>p.name.getText(sf)),body:n.right.body.getText(sf),bytes:n.right.getText(sf).length,start:n.getStart(sf),kind:'assignment'});
  }
  ts.forEachChild(n,walk);
 }
 walk(fn.body);
 return {input,code,sf,methods,classes};
}
const modules=inputs.map(parseModule);
const selected=[];for(const m of modules)for(const x of m.methods.values())if(targets.has(x.name))selected.push(x);
const uniq=new Map(selected.map(x=>[x.module+'|'+x.owner+'|'+x.name,x]));
const all=[...uniq.values()].sort((a,b)=>a.module.localeCompare(b.module)||a.owner.localeCompare(b.owner)||a.name.localeCompare(b.name));
const stageBody=JSON.parse(fs.readFileSync(path.join(stage191,'DDZ_Stage191_CheckCardType_Bodies.json'),'utf8'));
const usageTerms=['GetLevelTuple','CheckCardsJokerPossible','CheckCardsTuplePossible','CheckContinue3Tuple','CheckContinueBomb','GetCardsMaxNumberCount','SetCardTypeAndMaxLevel','GetWildCardCount','GetBombCardCount','IsFlush','NumberToLevel','SortByLevel','GetAllBombCardType','HaveKingBoom','RemoveKingAndWildCard','RemoveBoom','FindBooms'];
const usage=[];
for(const a of stageBody){const body=a.check_method?.body||'';for(const term of usageTerms){const n=body.split(term).length-1;if(n)usage.push({algorithm_enum:a.algorithm_enum,algorithm_value:a.algorithm_value,helper:term,occurrences:n});}}
function callIndex(body){const s=ts.createSourceFile('helper.js','function __probe(){'+body+'}',ts.ScriptTarget.Latest,true,ts.ScriptKind.JS),rows=[];function callee(n){if(ts.isIdentifier(n))return n.text;if(ts.isPropertyAccessExpression(n))return callee(n.expression)+'.'+n.name.text;if(ts.isElementAccessExpression(n))return callee(n.expression)+'[]';return n.getText(s)}function walk(n){if(ts.isCallExpression(n))rows.push({callee:callee(n.expression),arg_count:n.arguments.length,args:n.arguments.map(x=>x.getText(s).slice(0,120))});ts.forEachChild(n,walk)}walk(s);return rows;}
for(const m of all)m.calls=callIndex(m.body);
const byName={};for(const name of targets){const xs=all.filter(x=>x.name===name);if(xs.length)byName[name]=xs.map(x=>({module:x.module,owner:x.owner,static:x.static,params:x.params,bytes:x.bytes,body:x.body,calls:x.calls}));}
function csv(file,rows,cols){const esc=v=>{const s=Array.isArray(v)?v.join(';'):String(v??'');return /[",\r\n]/.test(s)?'"'+s.replace(/"/g,'""')+'"':s};fs.writeFileSync(path.join(out,file),cols.join(',')+'\n'+rows.map(r=>cols.map(c=>esc(r[c])).join(',')).join('\n')+'\n');}
fs.mkdirSync(out,{recursive:true});
const manifest=all.map(x=>({module:x.module,owner:x.owner,method:x.name,static:x.static?'true':'false',parameters:x.params.join(','),bytes:x.bytes,call_count:x.calls.length,called_methods:[...new Set(x.calls.map(c=>c.callee))].join(';')}));
csv('DDZ_Stage192_Shared_Helper_Manifest.csv',manifest,['module','owner','method','static','parameters','bytes','call_count','called_methods']);
csv('DDZ_Stage192_Algorithm_Helper_Usage.csv',usage,['algorithm_enum','algorithm_value','helper','occurrences']);
fs.writeFileSync(path.join(out,'DDZ_Stage192_Shared_Helper_Bodies.json'),JSON.stringify(all.map(({calls,...x})=>x),null,2)+'\n');
const summary={modules:inputs.map(x=>({name:x.label,source_bundle:x.member,webpack_module_id:x.id})),unique_helper_methods:all.length,methods_by_module:modules.map(m=>({module:m.input.label,method_count:[...m.methods.values()].length,selected_helpers:all.filter(x=>x.module===m.input.label).length})),algorithm_helper_usage_rows:usage.length,helper_usage_counts:Object.fromEntries(usageTerms.map(t=>[t,usage.filter(x=>x.helper===t).reduce((n,x)=>n+x.occurrences,0)])),methods:manifest.map(x=>({module:x.module,owner:x.owner,method:x.method,static:x.static,parameters:x.parameters,bytes:x.bytes,call_count:x.call_count})),limitations:['Static analysis of bundled JS only; does not execute the game.','Some helper calls are methods on Emscripten wrapper objects and resolve to module87074 bindings.','Card-level names for internal numeric fields require further enum/field-offset crosswalk.']};
fs.writeFileSync(path.join(out,'DDZ_Stage192_Machine_Summary.json'),JSON.stringify(summary,null,2)+'\n');
console.log(JSON.stringify({unique_helper_methods:all.length,algorithm_helper_usage_rows:usage.length,helper_usage_counts:summary.helper_usage_counts,methods:manifest.map(x=>[x.module,x.owner,x.method,x.parameters])},null,2));
