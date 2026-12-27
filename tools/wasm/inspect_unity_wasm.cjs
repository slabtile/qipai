#!/usr/bin/env node
// Inspect Unity WASM imports, exports, name section and Brotli identity. Node.js only.
const fs=require('fs'),crypto=require('crypto'),path=require('path'),zlib=require('zlib');
const [wasmPath,outDir,brPath]=process.argv.slice(2);
if(!wasmPath||!outDir)throw Error('usage: node inspect_unity_wasm.cjs <wasm> <output_dir> [wasm.br]');
const bytes=fs.readFileSync(wasmPath),mod=new WebAssembly.Module(bytes),imports=WebAssembly.Module.imports(mod),exports=WebAssembly.Module.exports(mod);
function leb(b,s){let n=0,shift=0;while(true){if(s.p>=b.length)throw Error('LEB overrun');let x=b[s.p++];n|=(x&127)<<shift;if(x<128)return n;shift+=7;if(shift>35)throw Error('LEB too long')}}
function str(b,s){let n=leb(b,s);if(s.p+n>b.length)throw Error('string overrun');let x=b.subarray(s.p,s.p+n).toString('utf8');s.p+=n;return x}
const names=[];for(const section of WebAssembly.Module.customSections(mod,'name')){const b=Buffer.from(section),s={p:0};while(s.p<b.length){const id=b[s.p++],len=leb(b,s),end=s.p+len;if(end>b.length)throw Error('name section bound');if(id===1){const q={p:s.p},n=leb(b,q);for(let i=0;i<n;i++)names.push({function_index:leb(b,q),name:str(b,q)});if(q.p>end)throw Error('function name overrun')}s.p=end}}
const hash=b=>crypto.createHash('sha256').update(b).digest('hex'),mods={};for(const x of imports)mods[x.module]=(mods[x.module]||0)+1;
fs.mkdirSync(outDir,{recursive:true});
function csv(p,rs,cols){const e=v=>{v=String(v??'');return /[",\r\n]/.test(v)?'"'+v.replace(/"/g,'""')+'"':v};fs.writeFileSync(path.join(outDir,p),cols.join(',')+'\n'+rs.map(r=>cols.map(c=>e(r[c])).join(',')).join('\n')+'\n')}
csv('DDZ_Stage188_Unity_WASM_Import_Manifest.csv',imports.map((x,i)=>({index:i,module:x.module,name:x.name,kind:x.kind})),['index','module','name','kind']);
csv('DDZ_Stage188_Unity_WASM_Export_Manifest.csv',exports.map(x=>({name:x.name,kind:x.kind})),['name','kind']);
csv('DDZ_Stage188_Unity_WASM_Function_Names.csv',names,['function_index','name']);
const br=brPath&&fs.existsSync(brPath)?zlib.brotliDecompressSync(fs.readFileSync(brPath)):null;
const result={wasm_bytes:bytes.length,sha256:hash(bytes),imports:imports.length,exports:exports.length,function_name_records:names.length,import_module_counts:mods,import_kinds:imports.reduce((o,x)=>(o[x.kind]=(o[x.kind]||0)+1,o),{}),export_kinds:exports.reduce((o,x)=>(o[x.kind]=(o[x.kind]||0)+1,o),{}),brotli_byte_identical:br?br.equals(bytes):null,brotli_sha256:br?hash(br):null,gameplay_card_algorithm_named_symbols:names.filter(x=>/card|poker|landlord|ddz|guandan|bomb|hint|algorithm/i.test(x.name)).map(x=>x.name)};
fs.writeFileSync(path.join(outDir,'DDZ_Stage188_Unity_WASM_Validation.json'),JSON.stringify(result,null,2)+'\n');console.log(JSON.stringify(result,null,2));
