#!/usr/bin/env python3
import importlib.util, json, sys
from pathlib import Path
root=Path(__file__).resolve().parents[1]
spec=importlib.util.spec_from_file_location('analyzer',root/'tools/analyze_stage220_async_load_capture.py')
m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
capture=json.loads((root/'fixtures/Stage220_Synthetic_Capture.json').read_text())
coverage=m.read_coverage(root/'inputs/DDZ_Stage218_PurePB_Network_Listener_Coverage_191.csv')
rows,summary=m.analyze(capture,coverage)
by={r['event_id']:r for r in rows}
assert len(rows)==191
assert by[3501]['static_network_listener_found'] is True
assert by[3501]['async_resource_gate_confirmed'] is True
assert by[3601]['static_network_listener_found'] is False
assert by[3601]['async_resource_gate_confirmed'] is True
assert by[3502]['static_network_listener_found'] is True
assert by[3502]['async_resource_gate_confirmed'] is False
assert summary['dependency_event_ids_not_in_purepb_schema']==[99999]
assert summary['generated_internal_ids_in_range_count']==2
assert summary['generated_internal_ids_out_of_range_count']==0
print(json.dumps({'test':'passed','purepb_rows':len(rows),'static_listener_and_gate':summary['purepb_events_with_static_listener_and_gate'],'gate_only_no_static_listener':summary['purepb_events_with_gate_but_no_static_listener'],'extras':summary['dependency_event_ids_not_in_purepb_schema']},indent=2))
