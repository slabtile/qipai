#!/usr/bin/env node
// Stage194: extract card candidate enumeration, sorting and internal classification predicates.
// Usage: node extract_rule_candidate_flow_stage194.js <recovered_modules_root> <output_dir>
const fs=require('fs'),path=require('path'),ts=require('typescript');
const [root,out]=process.argv.slice(2);
if(!root||!out)throw Error('usage: node extract_rule_candidate_flow_stage194.js <recovered_modules_root> <output_dir>');
const defs=[
 {module:'ModuleCardAlgorithm',pkg:'_-1081621921_481.wxapkg',member:'src/Unity/ModuleCardAlgorithm/game.js',id:'39650'},
 {module:'ModuleCardAlgorithmBase',pkg:'_1481313678_481.wxapkg',member:'src/Unity/ModuleCardAlgorithmBase/game.js',id:'87074'}
];
const wanted=new Set(['FindCardTypesPossible','GetCardAllType','CheckCardsType','SortByBigTwoTypeLevel','GetBigTwoTypeLevel','FindTypeLevel','SortByCardType','SortByTuple','SortByChangeCount','FindAllFlushGDByShape']);
const aliases={Tt:'XB',Bt:'sJ',K:'internal:BOMBCARD_1_TO_8',Rt:'internal:TWO_JOKER_ONLY',Et:'internal:CONTINUE_TRIPLE_FAMILY'};
const methods=[],predicates=[];
for(const d of defs){
 const file=path.join(root,d.pkg,d.member.replace(/\.js$/,''),'webpack_modules',d.id+'.function.js');
 if(!fs.existsSync(file))throw Error('missing '+file);
 const code=fs.readFileSync(file,'utf8'),sf=ts.createSourceFile(file,'const __fn=(\n'+code+'\n);',ts.ScriptTarget.Latest,true,ts.ScriptKind.JS);
 let fn=sf.statements[0]?.declarationList?.declarations[0]?.initializer;while(fn&&ts.isParenthesizedExpression(fn))fn=fn.expression;
 function walk(n){
  if(ts.isBinaryExpression(n)&&n.operatorToken.kind===ts.SyntaxKind.EqualsToken&&ts.isPropertyAccessExpression(n.left)&&(ts.isFunctionExpression(n.right)||ts.isArrowFunction(n.right))){
   const l=n.left;let owner='',name='';
   if(ts.isPropertyAccessExpression(l.expression)&&l.expression.name.text==='prototype'){owner=l.expression.expression.getText(sf);name=l.name.text;}
   else if(ts.isIdentifier(l.expression)){owner=l.expression.text;name=l.name.text;}
   if(owner&&wanted.has(name))methods.push({module:d.module,owner,name,method:name,parameters:n.right.parameters.map(p=>p.name.getText(sf)),body:n.right.body.getText(sf),body_bytes:Buffer.byteLength(n.right.body.getText(sf)),start:n.getStart(sf)});
  }
  if(d.module==='ModuleCardAlgorithmBase'&&ts.isVariableDeclaration(n)&&ts.isIdentifier(n.name)&&Object.prototype.hasOwnProperty.call(aliases,n.name.text)&&n.initializer&&(ts.isFunctionExpression(n.initializer)||ts.isArrowFunction(n.initializer))){
   const nm=n.name.text;predicates.push({module:d.module,variable:nm,export_alias:aliases[nm],parameters:n.initializer.parameters.map(p=>p.name.getText(sf)),body:n.initializer.body.getText(sf),body_bytes:Buffer.byteLength(n.initializer.body.getText(sf))});
  }
  ts.forEachChild(n,walk);
 }
 walk(fn.body);
}
const unique=new Map(methods.map(m=>[m.module+'|'+m.owner+'|'+m.name,m]));
const all=[...unique.values()].sort((a,b)=>a.module.localeCompare(b.module)||a.owner.localeCompare(b.owner)||a.name.localeCompare(b.name));
fs.mkdirSync(out,{recursive:true});
fs.writeFileSync(path.join(out,'DDZ_Stage194_Candidate_Method_Bodies.json'),JSON.stringify(all,null,2)+'\n');
fs.writeFileSync(path.join(out,'DDZ_Stage194_Card_Type_Predicates.json'),JSON.stringify(predicates,null,2)+'\n');
const esc=v=>{v=String(v??'');return /[",\r\n]/.test(v)?'"'+v.replace(/"/g,'""')+'"':v};
const cols=['module','owner','method','parameters','body_bytes','start'];
fs.writeFileSync(path.join(out,'DDZ_Stage194_Candidate_Method_Manifest.csv'),cols.join(',')+'\n'+all.map(r=>cols.map(k=>esc(k==='parameters'?r.parameters.join(','):r[k])).join(',')).join('\n')+'\n');
const summary={methods:all.length,card_type_predicates:predicates.map(x=>({export_alias:x.export_alias,variable:x.variable,parameters:x.parameters,body_bytes:x.body_bytes})),method_names:all.map(x=>x.module+'.'+x.owner+'.'+x.name),parse_errors:0,note:'XB and sJ are exported predicates; K, Rt and Et are private predicates in module87074. The manifest method column is populated from the assignment property name.'};
fs.writeFileSync(path.join(out,'DDZ_Stage194_Machine_Summary.json'),JSON.stringify(summary,null,2)+'\n');
console.log(JSON.stringify(summary,null,2));
