#!/usr/bin/env python3
"""Patch ModuleInGameBase/game.js to capture actual AsyncLoadEventHook inputs.

The patch is test-only and read-only with respect to all game state. It captures
SetLoadDefs parameters and the generated split mapping after hook initialization,
then writes a JSON snapshot under wx.env.USER_DATA_PATH. The original source is
never overwritten.
"""
from __future__ import annotations
import argparse
from pathlib import Path

MARKER = 'this.m_eventHook=new h.m(d,g,S),this.m_eventHook.init()'
INJECTION = r'''this.m_eventHook=new h.m(d,g,S),this.m_eventHook.init();try{var __s220wx=typeof wx!="undefined"?wx:(typeof window!="undefined"?window.wx:null);var __s220fs=__s220wx&&__s220wx.getFileSystemManager?__s220wx.getFileSystemManager():null;var __s220base=__s220wx&&__s220wx.env?__s220wx.env.USER_DATA_PATH:"";if(__s220fs&&__s220base){var __s220plain=function(v){if(v==null||typeof v=="string"||typeof v=="number"||typeof v=="boolean")return v;if(Array.isArray(v))return v.map(__s220plain);return String(v)};var __s220defs=[];if(Array.isArray(d))d.forEach(function(x,i){var kind="unknown",name="",path="",task="";try{if(b.V.isViewDef(x)){kind="view";name=x.viewCtor&&x.viewCtor.name||"";path=x.viewCtor&&x.viewCtor.PrefabPath||""}else if(b.V.isPrefabDef(x)){kind="prefab";path=x.prefabPath||""}else if(b.V.isTaskDef(x)){kind="task";task=x.taskName||""}}catch(__s220kindError){}var desc="";try{desc=b.V.GetDescription(x)}catch(__s220descError){}var deps=Array.isArray(x&&x.dependentOnEvents)?x.dependentOnEvents.map(__s220plain):[];__s220defs.push({index:i,kind:kind,name:name,path:path,task_name:task,description:desc,dependent_on_events:deps})});var __s220splits=[];try{if(this.m_eventHook&&this.m_eventHook.m_map)this.m_eventHook.m_map.forEach(function(v,k){var resources=[];(v.ResList||[]).forEach(function(x){var kind="unknown",name="",path="",task="",desc="";try{if(b.V.isViewDef(x)){kind="view";name=x.viewCtor&&x.viewCtor.name||"";path=x.viewCtor&&x.viewCtor.PrefabPath||""}else if(b.V.isPrefabDef(x)){kind="prefab";path=x.prefabPath||""}else if(b.V.isTaskDef(x)){kind="task";task=x.taskName||""}}catch(__s220resourceKindError){}try{desc=b.V.GetDescription(x)}catch(__s220resourceDescError){}resources.push({kind:kind,name:name,path:path,task_name:task,description:desc})});__s220splits.push({source_event_id:__s220plain(k),generated_event_id:__s220plain(v.EvtID),resource_count:resources.length,resources:resources})})}catch(__s220mapError){}var __s220eventList=Array.isArray(T)?T.map(__s220plain):(T==null?[]:[__s220plain(T)]);var __s220record={stage:220,capture_type:"AsyncLoadEventHook.SetLoadDefs",captured_at:new Date().toISOString(),async_load_mode:!!this.m_isAsyncLoadMode,event_id_begin:__s220plain(g),event_id_end:__s220plain(S),dependent_on_events_parameter:__s220eventList,async_load_definition_count:__s220defs.length,async_load_definitions:__s220defs,generated_split_map_count:__s220splits.length,generated_split_map:__s220splits,source_note:"Captured after InGameAsyncLoadUIManager.SetLoadDefs assigns dependentOnEvents and AsyncLoadEventHook.init builds its split map."};var __s220path=__s220base+"/DDZ_Stage220_AsyncLoadEventHook_Capture.json";__s220fs.writeFileSync(__s220path,JSON.stringify(__s220record,null,2),"utf8");if(typeof CS!=="undefined"&&CS.UnityEngine&&CS.UnityEngine.Debug)CS.UnityEngine.Debug.Log("[Stage220] AsyncLoadEventHook captured path="+__s220path+" defs="+__s220defs.length+" dependencies="+__s220eventList.length+" split="+__s220splits.length)}else{if(typeof console!=="undefined"&&console.warn)console.warn("[Stage220] wx filesystem unavailable; AsyncLoadEventHook snapshot not written")}}catch(__s220captureError){try{if(typeof console!=="undefined"&&console.warn)console.warn("[Stage220] capture failed: "+(__s220captureError&&__s220captureError.message||String(__s220captureError)))}catch(__s220ignore){}}'''


def main() -> int:
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--source',required=True,type=Path)
    ap.add_argument('--output',required=True,type=Path)
    args=ap.parse_args()
    if not args.source.is_file(): raise SystemExit(f'source file not found: {args.source}')
    raw=args.source.read_text(encoding='utf-8',errors='strict')
    count=raw.count(MARKER)
    if count!=1: raise SystemExit(f'expected exactly one SetLoadDefs hook insertion point, found {count}; no output written')
    patched=raw.replace(MARKER,INJECTION,1)
    if patched.count('[Stage220]')<2: raise SystemExit('injection self-check failed')
    args.output.parent.mkdir(parents=True,exist_ok=True)
    args.output.write_text(patched,encoding='utf-8')
    print(f'patched: {args.output}')
    print(f'source_bytes: {len(raw.encode("utf-8"))}')
    print(f'output_bytes: {len(patched.encode("utf-8"))}')
    print('matched_insertion_points: 1')
    print('captured_fields: async_load_mode,event_id_begin,event_id_end,dependent_on_events_parameter,async_load_definitions,generated_split_map')
    print('capture_file: wx.env.USER_DATA_PATH/DDZ_Stage220_AsyncLoadEventHook_Capture.json')
    print('source_overwritten: false')
    return 0

if __name__=='__main__':
    raise SystemExit(main())
