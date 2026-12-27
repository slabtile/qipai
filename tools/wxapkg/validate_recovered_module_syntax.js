#!/usr/bin/env node
// Validate extracted function expressions by composing one syntax-only JS program.
// Usage: node validate_recovered_module_syntax.js <recovered_modules_root> <probe.js>
const fs=require('fs'),path=require('path'),cp=require('child_process');
const [root,probe]=process.argv.slice(2);
if(!root||!probe){console.error('Usage: node validate_recovered_module_syntax.js <recovered_modules_root> <probe.js>');process.exit(2)}
const files=[];
function walk(d){for(const e of fs.readdirSync(d,{withFileTypes:true})){const p=path.join(d,e.name);if(e.isDirectory())walk(p);else if(e.isFile()&&p.endsWith('.function.js'))files.push(p)}}
walk(root);files.sort();fs.mkdirSync(path.dirname(probe),{recursive:true});
const fd=fs.openSync(probe,'w');fs.writeSync(fd,'// Generated syntax-only wrapper; do not execute.\n');
for(let i=0;i<files.length;i++){
 const code=fs.readFileSync(files[i],'utf8').trimEnd();
 fs.writeSync(fd,`const __ddz_module_${i} = (\n${code}\n);\n`);
}
fs.closeSync(fd);
const r=cp.spawnSync(process.execPath,['--check',probe],{encoding:'utf8'});
const result={function_count:files.length,probe_bytes:fs.statSync(probe).size,node_version:process.version,exit_code:r.status,syntax_errors:r.status===0?0:1,stderr:r.stderr||''};
console.log(JSON.stringify(result,null,2));if(r.status!==0)process.exit(r.status||1);
