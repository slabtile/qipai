#!/usr/bin/env python3
"""Create a combined test-only ddz ZIP with Stage204 + Stage220 capture hooks.

Input is Stage205's config-810-instrumented archive. This script changes only
ModuleInGameBase's WXAPKG (one member, game.js). It preserves Stage205's GameBase
config-810 capture modification and every other package byte-for-byte relative
to the input. The original ddz.zip is not modified.
"""
from __future__ import annotations
import argparse, hashlib, importlib.util, json, subprocess, sys, tempfile, zipfile
from pathlib import Path
TARGET_PACKAGE='general/_-1565087784_481.wxapkg'
TARGET_MEMBER='src/Unity/ModuleInGameBase/game.js'

def load_parser(p):
 spec=importlib.util.spec_from_file_location('wxapkg_parser',p)
 if spec is None or spec.loader is None: raise RuntimeError(f'cannot load parser: {p}')
 m=importlib.util.module_from_spec(spec); spec.loader.exec_module(m); return m

def split_package(data,parser):
 entries,info=parser.parse_wxapkg(data)
 members={}
 for rel,off,size in entries: members[rel.as_posix()]=data[off:off+size]
 return members,info

def pack_package(original,members,parser):
 parsed,_=parser.parse_wxapkg(original)
 raw_entries=[]; cursor=18; count=int.from_bytes(original[14:18],'big')
 for _ in range(count):
  nlen=int.from_bytes(original[cursor:cursor+4],'big'); cursor+=4
  raw=original[cursor:cursor+nlen]; cursor+=nlen
  off=int.from_bytes(original[cursor:cursor+4],'big'); size=int.from_bytes(original[cursor+4:cursor+8],'big'); cursor+=8
  norm=raw.decode('utf-8','strict').replace('\\','/').lstrip('/')
  raw_entries.append((norm,raw))
 names=[p.as_posix() for p,_,_ in parsed]
 if set(names)!=set(members) or len(names)!=len(members): raise ValueError('member set changed')
 raw_names=dict(raw_entries)
 if set(raw_names)!=set(names): raise ValueError('raw index path map mismatch')
 ilen=4+sum(4+len(raw_names[n])+8 for n in names)
 dlen=sum(len(members[n]) for n in names)
 offset=14+ilen; idx=bytearray(len(names).to_bytes(4,'big')); payload=bytearray()
 for n in names:
  raw=raw_names[n]; body=members[n]
  idx += len(raw).to_bytes(4,'big')+raw+offset.to_bytes(4,'big')+len(body).to_bytes(4,'big')
  payload += body; offset += len(body)
 if len(idx)!=ilen or len(payload)!=dlen: raise AssertionError('size mismatch')
 header=bytearray(original[:18]); header[0]=0xBE; header[5:9]=ilen.to_bytes(4,'big'); header[9:13]=dlen.to_bytes(4,'big'); header[13]=0xED
 out=bytes(header[:14])+bytes(idx)+bytes(payload); parser.parse_wxapkg(out); return out

def sha(b): return hashlib.sha256(b).hexdigest()

def main():
 ap=argparse.ArgumentParser(description=__doc__)
 ap.add_argument('--input-zip',type=Path,required=True)
 ap.add_argument('--output-zip',type=Path,required=True)
 ap.add_argument('--patcher',type=Path,required=True)
 ap.add_argument('--parser',type=Path,required=True)
 a=ap.parse_args()
 src=a.input_zip.resolve(); out=a.output_zip.resolve()
 if src==out: raise SystemExit('refusing to overwrite input archive')
 if not src.is_file() or not a.patcher.is_file() or not a.parser.is_file(): raise SystemExit('missing input, patcher or parser')
 parser=load_parser(a.parser)
 with zipfile.ZipFile(src,'r') as zin:
  if zin.testzip(): raise SystemExit('input outer ZIP CRC failed')
  names=zin.namelist()
  if names.count(TARGET_PACKAGE)!=1: raise SystemExit(f'target package count mismatch: {names.count(TARGET_PACKAGE)}')
  pkg_originals={}; pkg_members={}; pkg_info={}
  for name in names:
   if name.lower().endswith('.wxapkg'):
    raw=zin.read(name); mem,info=split_package(raw,parser)
    pkg_originals[name]=raw; pkg_members[name]=mem; pkg_info[name]=info
  if len(pkg_originals)!=51: raise SystemExit(f'expected 51 WXAPKGs, got {len(pkg_originals)}')
  if TARGET_MEMBER not in pkg_members[TARGET_PACKAGE]: raise SystemExit('target member missing')
  if len(pkg_members[TARGET_PACKAGE])!=1: raise SystemExit('unexpected target package members; refusing patch')
  original_js=pkg_members[TARGET_PACKAGE][TARGET_MEMBER]
  with tempfile.TemporaryDirectory(prefix='ddz_stage220_') as td:
   td=Path(td); fsrc=td/'src'/'game.js'; fout=td/'out'/'game.js'; fsrc.parent.mkdir(parents=True)
   fsrc.write_bytes(original_js)
   proc=subprocess.run([sys.executable,str(a.patcher),'--source',str(fsrc),'--output',str(fout)],capture_output=True,text=True)
   if proc.returncode: raise SystemExit('patcher failed:\n'+proc.stdout+proc.stderr)
   patched_js=fout.read_bytes()
   if patched_js==original_js: raise SystemExit('patcher output identical to input')
   # Parse the patched full JS before repacking.
   check=td/'out'/'syntax.js'; check.write_bytes(patched_js)
   proc2=subprocess.run(['node','--check',str(check)],capture_output=True,text=True)
   if proc2.returncode: raise SystemExit('patched JS syntax error:\n'+proc2.stderr[-3000:])
  pkg_members[TARGET_PACKAGE][TARGET_MEMBER]=patched_js
  rebuilt={}
  for name,raw in pkg_originals.items():
   rebuilt[name]=pack_package(raw,pkg_members[name],parser) if name==TARGET_PACKAGE else raw
  # Byte-identical guard: relative to Stage205 input, only target package changes.
  changed=[n for n in pkg_originals if rebuilt[n]!=pkg_originals[n]]
  if changed!=[TARGET_PACKAGE]: raise SystemExit(f'unexpected modified packages: {changed}')
  check_members,check_info=split_package(rebuilt[TARGET_PACKAGE],parser)
  if check_members[TARGET_MEMBER]!=patched_js: raise SystemExit('target member verification mismatch')
  out.parent.mkdir(parents=True,exist_ok=True)
  with zipfile.ZipFile(out,'w') as zout:
   zout.comment=zin.comment
   for info in zin.infolist():
    data=zin.read(info.filename)
    if info.filename in rebuilt: data=rebuilt[info.filename]
    zout.writestr(info,data)
 with zipfile.ZipFile(out,'r') as z:
  if z.testzip(): raise SystemExit('output outer ZIP CRC failed')
  if z.namelist()!=names: raise SystemExit('outer ZIP member order changed')
  for n in names:
   if n in rebuilt and z.read(n)!=rebuilt[n]: raise SystemExit(f'outer member mismatch {n}')
  # Stage205's config-810 hook must survive unchanged.
  base_pkg, _=split_package(z.read('general/_1252569603_481.wxapkg'),parser)
  gamebase=base_pkg['src/GameBase/game.js']
  if b'[Stage204] config 810 captured' not in gamebase: raise SystemExit('Stage204 config810 hook was not preserved')
  stage220_pkg=split_package(z.read(TARGET_PACKAGE),parser)[0]
  if b'DDZ_Stage220_AsyncLoadEventHook_Capture.json' not in stage220_pkg[TARGET_MEMBER]: raise SystemExit('Stage220 capture hook missing after pack')
 result={
  'status':'verified_combined_test_package',
  'input_stage205_zip':str(src),'input_sha256':sha(src.read_bytes()),
  'output_zip':str(out),'output_sha256':sha(out.read_bytes()),
  'wxapkg_count_validated':len(pkg_originals),
  'newly_modified_wxapkg':[TARGET_PACKAGE],
  'stage204_config810_hook_preserved':True,
  'stage220_async_load_hook_added':True,
  'target_member':TARGET_MEMBER,
  'target_member_original_bytes':len(original_js),'target_member_patched_bytes':len(patched_js),
  'target_member_original_sha256':sha(original_js),'target_member_patched_sha256':sha(patched_js),
  'target_package_member_count':check_info['member_count'],
  'all_other_wxapkgs_byte_identical_to_stage205_input':True,
  'outer_zip_crc':'passed','patched_js_node_syntax':'passed',
  'original_ddz_zip_overwritten':False,'runtime_capture_executed':False,
  'capture_file':'wx.env.USER_DATA_PATH/DDZ_Stage220_AsyncLoadEventHook_Capture.json'
 }
 report=out.with_suffix(out.suffix+'.verification.json')
 report.write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
 print(json.dumps(result,ensure_ascii=False,indent=2))
 return 0
if __name__=='__main__': raise SystemExit(main())
