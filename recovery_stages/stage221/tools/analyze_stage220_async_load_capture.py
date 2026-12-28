#!/usr/bin/env python3
"""Join a Stage220 AsyncLoadEventHook capture with the 191 PurePB event index.

The analyzer distinguishes direct static listeners from host-injected resource
load dependency gates. It never upgrades a dynamic gate hit into a business
payload consumer; it only reports that the event is included in the captured
async-load dependency mechanism.
"""
from __future__ import annotations
import argparse, csv, json, re
from pathlib import Path


def norm_id(value):
    if value is None or isinstance(value, bool): return None
    if isinstance(value, int): return value
    if isinstance(value, float) and value.is_integer(): return int(value)
    if isinstance(value, str):
        v=value.strip()
        if re.fullmatch(r"-?\d+", v): return int(v)
    return None


def list_ids(value):
    if value is None: return []
    if not isinstance(value, list): value=[value]
    out=[]
    for x in value:
        n=norm_id(x)
        if n is not None and n not in out: out.append(n)
    return out


def read_coverage(path):
    rows=[]
    with path.open(newline='',encoding='utf-8-sig') as f:
        for r in csv.DictReader(f):
            n=norm_id(r.get('event_id'))
            if n is None: continue
            rows.append((n,r))
    return rows


def analyze(capture, coverage):
    if capture.get('stage') != 220 and capture.get('capture_type') != 'AsyncLoadEventHook.SetLoadDefs':
        raise ValueError('input does not look like a Stage220 capture')
    dependent=list_ids(capture.get('dependent_on_events_parameter'))
    defs=capture.get('async_load_definitions') or []
    def_ids=[]
    for d in defs:
        def_ids.extend(list_ids(d.get('dependent_on_events')))
    def_ids=list(dict.fromkeys(def_ids))
    splits=capture.get('generated_split_map') or []
    split_by_source={}
    duplicate_sources=[]
    generated=[]
    for s in splits:
        source=norm_id(s.get('source_event_id'))
        gid=norm_id(s.get('generated_event_id'))
        if source is None: continue
        if source in split_by_source: duplicate_sources.append(source)
        split_by_source[source]=gid
        if gid is not None: generated.append(gid)
    begin=norm_id(capture.get('event_id_begin'))
    end=norm_id(capture.get('event_id_end'))
    range_valid=(begin is not None and end is not None and begin<=end)
    generated_in_range=[]
    generated_out_of_range=[]
    for gid in generated:
        (generated_in_range if range_valid and begin<=gid<=end else generated_out_of_range).append(gid)
    dep_set=set(dependent); def_set=set(def_ids)
    results=[]
    for eid,r in coverage:
        in_global=eid in dep_set
        in_defs=eid in def_set
        in_split=eid in split_by_source
        gate=in_global or in_defs or in_split
        direct=(r.get('static_network_listener_found','').strip().lower()=='true')
        row={
          'event_id':eid,
          'outer_oneof_case':r.get('outer_oneof_case',''),
          'schema_module_id':r.get('schema_module_id',''),
          'schema_field_count':r.get('schema_field_count',''),
          'static_network_listener_found':direct,
          'network_listener_methods':r.get('network_listener_methods',''),
          'host_dependent_on_events_hit':in_global,
          'resource_definition_dependency_hit':in_defs,
          'generated_split_map_source_hit':in_split,
          'generated_internal_event_id':split_by_source.get(eid,''),
          'async_resource_gate_confirmed':gate,
          'interpretation':('static_listener_and_async_gate' if direct and gate else 'static_listener_only' if direct else 'async_gate_only_no_static_business_listener' if gate else 'no_static_or_captured_async_gate_evidence')
        }
        results.append(row)
    extras=sorted((dep_set|def_set|set(split_by_source))-set(e for e,_ in coverage))
    summary={
      'stage':221,
      'input_capture_stage':220,
      'purepb_schema_event_count':len(coverage),
      'static_direct_listener_count':sum(1 for _,r in coverage if r.get('static_network_listener_found','').strip().lower()=='true'),
      'captured_global_dependency_event_count':len(dep_set),
      'captured_resource_definition_dependency_event_count':len(def_set),
      'captured_split_map_source_event_count':len(split_by_source),
      'purepb_events_with_async_resource_gate':sum(1 for r in results if r['async_resource_gate_confirmed']),
      'purepb_events_with_static_listener_and_gate':sum(1 for r in results if r['static_network_listener_found'] and r['async_resource_gate_confirmed']),
      'purepb_events_with_gate_but_no_static_listener':sum(1 for r in results if not r['static_network_listener_found'] and r['async_resource_gate_confirmed']),
      'purepb_events_without_static_listener_or_gate':sum(1 for r in results if not r['static_network_listener_found'] and not r['async_resource_gate_confirmed']),
      'generated_event_id_range':{'begin':begin,'end':end,'valid':range_valid},
      'generated_internal_ids_in_range_count':len(generated_in_range),
      'generated_internal_ids_out_of_range_count':len(generated_out_of_range),
      'generated_internal_ids_out_of_range':generated_out_of_range,
      'duplicate_split_map_source_event_ids':sorted(set(duplicate_sources)),
      'dependency_event_ids_not_in_purepb_schema':extras,
      'capture_timestamp':capture.get('captured_at'),
      'capture_is_real_runtime_data_only_when_user_supplies_wechat_export':True,
      'interpretation_caveat':'An async resource gate hit proves interception/dependency linkage only; it does not prove a business listener reads the event payload.'
    }
    return results,summary


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--capture-json',type=Path,required=True)
    ap.add_argument('--coverage-csv',type=Path,required=True)
    ap.add_argument('--out-dir',type=Path,required=True)
    a=ap.parse_args()
    capture=json.loads(a.capture_json.read_text(encoding='utf-8'))
    coverage=read_coverage(a.coverage_csv)
    rows,summary=analyze(capture,coverage)
    a.out_dir.mkdir(parents=True,exist_ok=True)
    csv_path=a.out_dir/'DDZ_Stage221_PurePB_AsyncLoad_Gate_Crosswalk.csv'
    with csv_path.open('w',newline='',encoding='utf-8-sig') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0].keys()) if rows else ['event_id'])
        w.writeheader();w.writerows(rows)
    json_path=a.out_dir/'DDZ_Stage221_Machine_Summary.json'
    json_path.write_text(json.dumps(summary,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print(json.dumps({'rows':len(rows),'summary':summary,'csv':str(csv_path),'json':str(json_path)},ensure_ascii=False,indent=2))

if __name__=='__main__': main()
