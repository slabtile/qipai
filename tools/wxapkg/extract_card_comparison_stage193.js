#!/usr/bin/env node
// Stage193: extract card-set selection, deletion and comparison helpers.
// Usage: node extract_card_comparison_stage193.js <recovered_modules_root> <output_dir>
const fs=require('fs'),path=require('path'),ts=require('typescript');
const [root,out]=process.argv.slice(2);
if(!root||!out)throw Error('usage: node extract_card_comparison_stage193.js <recovered_modules_root> <output_dir>');
const defs=[
 {label:'ModuleCardAlgorithm',pkg:'_-1081621921_481.wxapkg',member:'src/Unity/ModuleCardAlgorithm/game.js',id:'39650'},
 {label:'ModuleCardAlgorithmBase',pkg:'_1481313678_481.wxapkg',member:'src/Unity/ModuleCardAlgorithmBase/game.js',id:'87074'}
];
const rows=[];
for(const d of defs){
 const file=path.join(root,d.pkg,d.member.replace(/\.js$/,''),'webpack_modules',d.id+'.function.js');
 if(!fs.existsSync(file))throw Error('missing module '+file);
 const code=fs.readFileSync(file,'utf8'),sf=ts.createSourceFile(file,'const __fn=(\n'+code+'\n);',ts.ScriptTarget.Latest,true,ts.ScriptKind.JS);
 let fn=sf.statements[0]?.declarationList?.declarations[0]?.initializer;while(fn&&ts.isParenthesizedExpression(fn))fn=fn.expression;
 function walk(n){
  if(ts.isBinaryExpression(n)&&n.operatorToken.kind===ts.SyntaxKind.EqualsToken&&ts.isPropertyAccessExpression(n.left)&&(ts.isFunctionExpression(n.right)||ts.isArrowFunction(n.right))){
   const left=n.left;let owner='',method='',isStatic=false;
   if(ts.isPropertyAccessExpression(left.expression)&&left.expression.name.text==='prototype'){owner=left.expression.expression.getText(sf);method=left.name.text;}
   else if(ts.isIdentifier(left.expression)){owner=left.expression.text;method=left.name.text;isStatic=true;}
   const wanted=d.label==='ModuleCardAlgorithm'?
    (/^IsFirstCardsBig/.test(method)||/^FindTypeLevel/.test(method)||['CheckCardsType','GetBigTwoTypeLevel','CompareShapeByMaxLevel','GetCardAllType','CheckCardsBombCardPossible'].includes(method)):
    ['GetCards','GetCardsByNumber','GetCard_const','GetCard_index_const','GetCardReadOnly','GetCard_1_params','GetCard_2_params','GetCard_char','GetCardIndex','AddCard_1_params','AddCard_2_params','AddCard_char','AddCard_char_char','DelCard_1_params','DelCard_2_params','DelCard_3_params','DelCard_char','DelCard_Pos','DelCards','DelCardsByClient','DelCardByClient','DelCardByClientChar','AddCards','AddCard','DelCard','GetCard','IsIncludeCard','SetCards'].includes(method);
   if(owner&&method&&wanted)rows.push({module:d.label,package:d.pkg,source_bundle:d.member,owner,method,static:isStatic?'true':'false',parameters:n.right.parameters.map(p=>p.name.getText(sf)),body:n.right.body.getText(sf),body_bytes:Buffer.byteLength(n.right.body.getText(sf)),start:n.getStart(sf)});
  }
  ts.forEachChild(n,walk);
 }
 walk(fn.body);
}
const unique=new Map(rows.map(r=>[r.module+'|'+r.owner+'|'+r.method,r]));
const all=[...unique.values()].sort((a,b)=>a.module.localeCompare(b.module)||a.owner.localeCompare(b.owner)||a.method.localeCompare(b.method));
fs.mkdirSync(out,{recursive:true});
const esc=v=>{v=String(v??'');return /[",\r\n]/.test(v)?'"'+v.replace(/"/g,'""')+'"':v;};
const cols=['module','package','source_bundle','owner','method','static','parameters','body_bytes','start'];
fs.writeFileSync(path.join(out,'DDZ_Stage193_Selected_Method_Manifest.csv'),cols.join(',')+'\n'+all.map(r=>cols.map(k=>esc(k==='parameters'?r.parameters.join(','):r[k])).join(',')).join('\n')+'\n');
fs.writeFileSync(path.join(out,'DDZ_Stage193_Selected_Method_Bodies.json'),JSON.stringify(all,null,2)+'\n');
const summary={selected_methods:all.length,by_module:Object.fromEntries(defs.map(d=>[d.label,all.filter(x=>x.module===d.label).length])),type_rank_methods:all.filter(x=>x.method.startsWith('FindTypeLevel')).length,first_cards_big_methods:all.filter(x=>x.method.startsWith('IsFirstCardsBig')).length,cardset_methods:all.filter(x=>x.module==='ModuleCardAlgorithmBase').map(x=>x.method),parse_errors:0};
fs.writeFileSync(path.join(out,'DDZ_Stage193_Machine_Summary.json'),JSON.stringify(summary,null,2)+'\n');
console.log(JSON.stringify(summary,null,2));
