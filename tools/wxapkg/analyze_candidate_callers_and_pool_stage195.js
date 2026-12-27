#!/usr/bin/env node
// Stage195: AST inventory for card-pool implementations and candidate API callers.
// Usage: node analyze_candidate_callers_and_pool_stage195.js <recovered_modules_root> <output_dir>
const fs=require('fs'),path=require('path'),ts=require('typescript');
const [root,out]=process.argv.slice(2);
if(!root||!out)throw Error('usage: node analyze_candidate_callers_and_pool_stage195.js <recovered_modules_root> <output_dir>');
const defs=[
 {module:'ModuleCardAlgorithmBase',pkg:'_1481313678_481.wxapkg',member:'src/Unity/ModuleCardAlgorithmBase/game.js',id:'87074',kind:'pool'},
 {module:'ModuleInGameBase',pkg:'_-1565087784_481.wxapkg',member:'src/Unity/ModuleInGameBase/game.js',id:'23656',kind:'gameplay_pool'},
 ...['46781','25384','70327','88126','63654'].map(id=>({module:'ModuleInGameBase',pkg:'_-1565087784_481.wxapkg',member:'src/Unity/ModuleInGameBase/game.js',id,kind:'caller'}))
];
const rows=[];
function callee(n,sf){
 if(ts.isIdentifier(n))return n.text;
 if(ts.isPropertyAccessExpression(n))return callee(n.expression,sf)+'.'+n.name.text;
 if(ts.isCallExpression(n))return callee(n.expression,sf)+'()';
 return n.getText(sf);
}
for(const d of defs){
 const file=path.join(root,d.pkg,d.member.replace(/\.js$/,''),'webpack_modules',d.id+'.function.js');
 if(!fs.existsSync(file))throw Error('missing source '+file);
 const code=fs.readFileSync(file,'utf8'),sf=ts.createSourceFile(file,'const __fn=(\n'+code+'\n);',ts.ScriptTarget.Latest,true,ts.ScriptKind.JS);
 if(sf.parseDiagnostics?.length)throw Error('parse error in '+file);
 let fn=sf.statements[0]?.declarationList?.declarations[0]?.initializer;
 while(fn&&ts.isParenthesizedExpression(fn))fn=fn.expression;
 function record(owner,name,node){
  const body=node.body||node,calls=[],conditions=[];
  function visit(n){
   if(ts.isCallExpression(n)){
    const c=callee(n.expression,sf);
    if(/GetCardAllType|FindCardTypesPossible|GetCardSet|ReturnCardSet|GetCard|ReturnCard/.test(c))
      calls.push({callee:c,args:n.arguments.map(a=>a.getText(sf))});
   }
   if(ts.isIfStatement(n))conditions.push(n.expression.getText(sf).slice(0,180));
   ts.forEachChild(n,visit);
  }
  visit(body);
  const bodyText=body.getText(sf);
  const pool=d.kind==='pool'||d.kind==='gameplay_pool';
  const relevant=pool?(owner==='u'||owner==='C'||/GetCardSet|ReturnCardSet|GetCard\(|ReturnCard\(/.test(bodyText)):
    calls.some(x=>/GetCardAllType|FindCardTypesPossible/.test(x.callee));
  if(!relevant)return;
  rows.push({module:d.module,module_id:d.id,kind:d.kind,owner,name,parameters:node.parameters?.map(p=>p.name.getText(sf))||[],
   body_bytes:Buffer.byteLength(bodyText),
   pool_get_cardset:calls.filter(x=>x.callee.includes('GetInstancePtr()')&&x.callee.endsWith('GetCardSet')).length,
   pool_return_cardset:calls.filter(x=>x.callee.includes('GetInstancePtr()')&&x.callee.endsWith('ReturnCardSet')).length,
   pool_get_card:calls.filter(x=>x.callee.includes('GetInstancePtr()')&&x.callee.endsWith('GetCard')).length,
   pool_return_card:calls.filter(x=>x.callee.includes('GetInstancePtr()')&&x.callee.endsWith('ReturnCard')).length,
   call_names:[...new Set(calls.map(x=>x.callee))],if_conditions:conditions,body:bodyText,calls});
 }
 function visit(n){
  if(ts.isBinaryExpression(n)&&n.operatorToken.kind===ts.SyntaxKind.EqualsToken&&ts.isPropertyAccessExpression(n.left)&&(ts.isFunctionExpression(n.right)||ts.isArrowFunction(n.right))){
   const l=n.left;let owner='',name='';
   if(ts.isPropertyAccessExpression(l.expression)&&l.expression.name.text==='prototype'){owner=l.expression.expression.getText(sf);name=l.name.text;}
   else if(ts.isIdentifier(l.expression)){owner=l.expression.text;name=l.name.text;}
   if(owner&&name)record(owner,name,n.right);
  }
  if(ts.isClassDeclaration(n)||ts.isClassExpression(n)){
   const owner=n.name?.text||'anonymous';
   for(const m of n.members)if(m.name&&m.body)record(owner,m.name.getText(sf).replace(/^['"]|['"]$/g,''),m);
  }
  ts.forEachChild(n,visit);
 }
 visit(fn.body);
}
const unique=new Map(rows.map(x=>[x.module_id+'|'+x.owner+'|'+x.name,x]));
const selected=[...unique.values()].sort((a,b)=>a.module_id.localeCompare(b.module_id)||a.owner.localeCompare(b.owner)||a.name.localeCompare(b.name));
fs.mkdirSync(out,{recursive:true});
const esc=v=>{v=String(v??'');return /[",\r\n]/.test(v)?'"'+v.replace(/"/g,'""')+'"':v;};
const cols=['module','module_id','kind','owner','name','parameters','body_bytes','pool_get_cardset','pool_return_cardset','pool_get_card','pool_return_card','call_names','if_conditions'];
fs.writeFileSync(path.join(out,'DDZ_Stage195_Pool_and_Caller_Method_Manifest.csv'),cols.join(',')+'\n'+selected.map(r=>cols.map(k=>esc(Array.isArray(r[k])?r[k].join(';'):r[k])).join(',')).join('\n')+'\n');
fs.writeFileSync(path.join(out,'DDZ_Stage195_Selected_Method_Bodies.json'),JSON.stringify(selected,null,2)+'\n');
const summary={selected_methods:selected.length,by_module:Object.fromEntries([...new Set(selected.map(x=>x.module_id))].map(id=>[id,selected.filter(x=>x.module_id===id).length])),parse_errors:0,
 note:'Static TypeScript AST inventory. Pool borrow counts require fully-qualified GetInstancePtr().GetCard/GetCardSet; CNewCardSet.GetCard is not a CardPool borrow.'};
fs.writeFileSync(path.join(out,'DDZ_Stage195_Machine_Summary.json'),JSON.stringify(summary,null,2)+'\n');
console.log(JSON.stringify(summary,null,2));
