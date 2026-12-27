#!/usr/bin/env node
// Extract CCardTypeFactory algorithm registrations and PlayingMethod configuration.
// Requires TypeScript compiler API. Usage:
// node extract_playmethod_algorithm_registry.js <recovered_modules_root> <output_dir>
const fs=require('fs'),path=require('path'),ts=require('typescript');
const [root,out]=process.argv.slice(2);
if(!root||!out)throw Error('usage: node extract_playmethod_algorithm_registry.js <recovered_modules_root> <output_dir>');
const cardPkg='_-1081621921_481.wxapkg',cardMember='src/Unity/ModuleCardAlgorithm/game.js';
const basePkg='_1481313678_481.wxapkg',baseMember='src/Unity/ModuleCardAlgorithmBase/game.js';
function file(pkg,member,id){return path.join(root,pkg,member.replace(/\\.js$/,''),'webpack_modules',id+'.function.js')}
function parse(id,p){const code=fs.readFileSync(p,'utf8'),sf=ts.createSourceFile(id+'.js','const __fn=(\n'+code+'\n);',ts.ScriptTarget.Latest,true,ts.ScriptKind.JS);let fn=sf.statements[0]?.declarationList?.declarations[0]?.initializer;while(fn&&ts.isParenthesizedExpression(fn))fn=fn.expression;if(!fn)throw Error('function missing '+p);return{code,sf,fn}}
const f=parse('factory',file(cardPkg,cardMember,'39650'));
const b=parse('card_base',file(basePkg,baseMember,'87074'));
const tx=n=>n?n.getText(f.sf):'';
function objFor(name){let found;function w(n){if(ts.isVariableDeclaration(n)&&ts.isIdentifier(n.name)&&n.name.text===name&&ts.isObjectLiteralExpression(n.initializer))found=n.initializer;ts.forEachChild(n,w)}w(f.fn.body);return found}
const enumObj=objFor('b'),algoEnum={};
for(const p of enumObj.properties)if(ts.isPropertyAssignment(p)&&p.name&&ts.isNumericLiteral(p.initializer))algoEnum[p.name.text]=Number(p.initializer.text);
let ctor=null,config=null;
function top(n){if(ts.isBinaryExpression(n)&&tx(n.left)==='j.prototype.CCardTypeFactory_0_params')ctor=n.right;if(ts.isBinaryExpression(n)&&tx(n.left)==='j.prototype.configPlayingMethod')config=n.right;ts.forEachChild(n,top)}top(f.fn.body);
const classes=[];function regs(n){if(ts.isCallExpression(n)&&tx(n.expression)==='this.RegCardAlgorithm'&&ts.isNewExpression(n.arguments[0]))classes.push(tx(n.arguments[0].expression));ts.forEachChild(n,regs)}regs(ctor);
const names=new Map();function getNames(n){if(ts.isBinaryExpression(n)&&ts.isPropertyAccessExpression(n.left)&&n.left.name.text==='GetAlgoName'&&ts.isPropertyAccessExpression(n.left.expression)&&ts.isFunctionExpression(n.right)){let ret='';function r(x){if(ts.isReturnStatement(x)&&x.expression)ret=tx(x.expression);ts.forEachChild(x,r)}r(n.right.body);names.set(n.left.expression.expression.text,ret)}ts.forEachChild(n,getNames)}getNames(f.fn.body);
const registration=classes.map((c,i)=>{const e=names.get(c)||'',key=e.startsWith('b.')?e.slice(2):e;return{registration_index:i,algorithm_class:c,algorithm_enum:key,algorithm_value:algoEnum[key]??''}});
if(registration.length!==58||registration.some(x=>x.algorithm_value==='')||new Set(registration.map(x=>x.algorithm_value)).size!==58)throw Error('registration resolution mismatch');
let sw;function findSwitch(n){if(ts.isSwitchStatement(n)&&!sw)sw=n;ts.forEachChild(n,findSwitch)}findSwitch(config.body);if(!sw)throw Error('config switch missing');
function pushes(n){const a=[];function w(x){if(ts.isCallExpression(x)&&ts.isPropertyAccessExpression(x.expression)&&x.expression.name.text==='push_back'&&x.arguments[0]){const v=tx(x.arguments[0]);if(v.startsWith('b.'))a.push(v.slice(2))}ts.forEachChild(x,w)}w(n);return [...new Set(a)]}
function clear(n){let y=false;function w(x){if(ts.isCallExpression(x)&&ts.isPropertyAccessExpression(x.expression)&&x.expression.name.text==='clear')y=true;ts.forEachChild(x,w)}w(n);return y}
function comma(n,a=[]){if(ts.isBinaryExpression(n)&&n.operatorToken.kind===ts.SyntaxKind.CommaToken){comma(n.left,a);comma(n.right,a)}else a.push(n);return a}
const pre=comma(sw.expression).slice(0,-1),conditionals=[];
for(const x of pre){const p=pushes(x);if(!p.length)continue;const excluded=[];function scan(n){if(ts.isBinaryExpression(n)&&n.operatorToken.kind===ts.SyntaxKind.ExclamationEqualsEqualsToken&&ts.isIdentifier(n.left)&&n.left.text==='e'&&ts.isNumericLiteral(n.right))excluded.push(+n.right.text);ts.forEachChild(n,scan)}scan(x);conditionals.push({algorithm:p[0],excluded:[...new Set(excluded)]})}
const groups=[];let labels=[];
for(const c of sw.caseBlock.clauses){if(ts.isCaseClause(c))labels.push(tx(c.expression));if(c.statements.length){groups.push({labels:labels.slice(),algorithms:[...new Set(c.statements.flatMap(pushes))],clear:c.statements.some(clear)});labels=[]}}
const eRule=/,G=\\{([^}]+)\\},Tt=/.exec(b.code);if(!eRule)throw Error('EPlayMethod enum missing');
const ruleEnum={};for(const p of eRule[1].split(',')){const m=/^([A-Za-z_$][\\w$]*):(\\d+)$/.exec(p);if(m)ruleEnum[m[1]]=+m[2]}
function resolveCase(s){if(/^\\d+$/.test(s))return +s;if(s==='r.Dq.eRule5P')return ruleEnum.eRule5P;throw Error('unresolved case '+s)}
const byName=new Map(registration.map(x=>[x.algorithm_enum,x])),seen=new Set(),audit=[],modes=[],shadow=[];
for(const g of groups)for(const label of g.labels){const value=resolveCase(label),reachable=!seen.has(value);seen.add(value);audit.push({playing_method:value,case_expression:label,branch_algorithm_count:g.algorithms.length,clear:g.clear,reachable_first_match:reachable});
if(!reachable){shadow.push({playing_method:value,shadowed_case_expression:label,earlier_case:audit.find(x=>x.playing_method===value&&x.reachable_first_match).case_expression,shadowed_algorithms:g.algorithms});continue}
let keys=[];for(const x of conditionals)if(!x.excluded.includes(value))keys.push(x.algorithm);keys.push(...g.algorithms);if(g.clear)keys=[];keys=[...new Set(keys)];const rows=keys.map(k=>byName.get(k));if(rows.some(x=>!x))throw Error('unregistered configured algorithm '+keys.filter(k=>!byName.has(k)));rows.sort((a,b)=>+a.algorithm_value-+b.algorithm_value);modes.push({playing_method:value,rule_name:Object.keys(ruleEnum).find(k=>ruleEnum[k]===value),case_expression:label,algorithm_count:rows.length,algorithms:rows.map(x=>x.algorithm_enum),algorithm_values:rows.map(x=>+x.algorithm_value),clear:g.clear,default_branch:false})}
for(const [name,value] of Object.entries(ruleEnum))if(!seen.has(value)){const rows=conditionals.filter(x=>!x.excluded.includes(value)).map(x=>byName.get(x.algorithm)).sort((a,b)=>+a.algorithm_value-+b.algorithm_value);modes.push({playing_method:value,rule_name:name,case_expression:'(no matching case; preloads only)',algorithm_count:rows.length,algorithms:rows.map(x=>x.algorithm_enum),algorithm_values:rows.map(x=>+x.algorithm_value),clear:false,default_branch:true})}
modes.sort((a,b)=>a.playing_method-b.playing_method);
const enumRows=Object.entries(algoEnum).map(([algorithm_enum,algorithm_value])=>({algorithm_enum,algorithm_value,registered:byName.has(algorithm_enum),algorithm_class:byName.get(algorithm_enum)?.algorithm_class||''})).sort((a,b)=>a.algorithm_value-b.algorithm_value);
const gaps=enumRows.filter(x=>!x.registered);
const detail=modes.flatMap(m=>m.algorithms.map((algorithm_enum,i)=>({playing_method:m.playing_method,rule_name:m.rule_name,sort_index:i,algorithm_enum,algorithm_value:m.algorithm_values[i],algorithm_class:byName.get(algorithm_enum).algorithm_class})));
const summary={algorithm_enum_count:enumRows.length,registered_algorithm_classes:registration.length,registered_algorithm_ids:registration.map(x=>+x.algorithm_value).sort((a,b)=>a-b),registration_gaps:gaps,playing_method_enum:ruleEnum,playing_methods:modes.map(({playing_method,rule_name,case_expression,algorithm_count,algorithm_values,clear,default_branch})=>({playing_method,rule_name,case_expression,algorithm_count,algorithm_values,clear,default_branch})),duplicate_numeric_case_audit:audit.filter(x=>!x.reachable_first_match),eRule5P_value:ruleEnum.eRule5P,eRuleAll_value:ruleEnum.eRuleAll,conditional_preloads:conditionals,cache:{map:'m_PlayMethodRuleMap',key:'PlayingMethod',create:'insert CPlayMethodRule; SetAllowAlgoritym(configPlayingMethod(mode)); SetPlayMethod(mode)',reuse:'reuse existing rule object',remove:'RemovePlayingRule(mode) erases that cache entry'},global_state:{SetPlayingMethod:'method13 sets IsUseGDLevel; method21 sets IsCopyLevel; all other methods clear these flags',SetCardRuleType:'assigns factory-level m_eRule',ExecuteCardTypeCheck:'when m_eRule===1 and optional bypass=false, skips TriplePlusTuple, ContinueTriplePlusTuple and FourPlusTwoTuple algorithm checks'},unregistered_guan_dan_algorithm_occurrences_in_module:(f.code.match(/eAlgorithmGuanDanStraightFlush/g)||[]).length,note:'The config vector is sorted by numeric algorithm ID before it is returned. JavaScript switch uses the first matching case; eRule5P is 24, shadowing the later literal case 24.'};
fs.mkdirSync(out,{recursive:true});
const esc=v=>{v=String(v??'');return /[",\\r\\n]/.test(v)?'"'+v.replace(/"/g,'""')+'"':v};
function csv(name,rows,cols){fs.writeFileSync(path.join(out,name),cols.join(',')+'\\n'+rows.map(r=>cols.map(c=>esc(Array.isArray(r[c])?r[c].join(';'):r[c])).join(',')).join('\\n')+'\\n')}
csv('DDZ_Stage190_Registered_Algorithm_Inventory.csv',registration,['registration_index','algorithm_class','algorithm_enum','algorithm_value']);
csv('DDZ_Stage190_Algorithm_Enum_Inventory.csv',enumRows,['algorithm_enum','algorithm_value','registered','algorithm_class']);
csv('DDZ_Stage190_Algorithm_Registration_Gaps.csv',gaps,['algorithm_enum','algorithm_value','registered','algorithm_class']);
csv('DDZ_Stage190_PlayMethod_Enum.csv',Object.entries(ruleEnum).map(([rule_name,playing_method])=>({playing_method,rule_name,has_explicit_case:seen.has(playing_method)})).sort((a,b)=>a.playing_method-b.playing_method),['playing_method','rule_name','has_explicit_case']);
csv('DDZ_Stage190_PlayMethod_Algorithm_Registry.csv',modes,['playing_method','rule_name','case_expression','algorithm_count','algorithm_values','algorithms','clear','default_branch']);
csv('DDZ_Stage190_PlayMethod_Algorithm_Detail.csv',detail,['playing_method','rule_name','sort_index','algorithm_enum','algorithm_value','algorithm_class']);
csv('DDZ_Stage190_Switch_Case_Audit.csv',audit,['playing_method','case_expression','branch_algorithm_count','clear','reachable_first_match']);
fs.writeFileSync(path.join(out,'DDZ_Stage190_Machine_Summary.json'),JSON.stringify(summary,null,2)+'\\n');
console.log(JSON.stringify({enum_count:enumRows.length,registered:registration.length,gaps:gaps.map(x=>x.algorithm_enum),modes:modes.map(x=>[x.playing_method,x.algorithm_count,x.default_branch]),shadow:shadow},null,2));
