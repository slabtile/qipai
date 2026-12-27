#!/usr/bin/env python3
"""Build compact, version-controlled indexes from Stage186 extractor outputs."""
import csv,json,collections
from pathlib import Path
ap=Path(__file__).resolve().parent
out=ap/'analysis'; out.mkdir(exist_ok=True)
def read_csv(name):
    with (out/name).open(encoding='utf-8-sig',newline='') as f: return list(csv.DictReader(f))
mods=read_csv('DDZ_Stage186_NonPlugin_Webpack_Module_Inventory.csv')
edges=read_csv('DDZ_Stage186_NonPlugin_Webpack_Require_Graph.csv')
packages=sorted({x['package'] for x in mods}); bundle_keys=sorted({(x['package'],x['source_bundle']) for x in mods})
pi={v:i for i,v in enumerate(packages)}; bi={v:i for i,v in enumerate(bundle_keys)}
module_index={'schema':'ddz-webpack-module-id-index-v1','bundles':[list(x) for x in bundle_keys],
 'rows':[[bi[(x['package'],x['source_bundle'])],x['webpack_module_id']] for x in mods],
 'path_rule':'recovered_modules/<package>/<source_bundle_without_.js>/webpack_modules/<module_id>.function.js',
 'plugin_note':'Four plugin bundles excluded; their 110 define modules and 109 Webpack functions are tracked in Stage182/183.'}
(out/'DDZ_Stage186_NonPlugin_Module_ID_Index.compact.json').write_text(json.dumps(module_index,separators=(',',':'))+'\n',encoding='utf-8')
owner=collections.defaultdict(list)
for x in mods: owner[x['webpack_module_id']].append(x)
scope={'same_bundle':0,'cross_bundle':1,'ambiguous':2,'unresolved':3}
edge_rows=[]
for x in edges:
    target=owner.get(x['to_module_id'],[]); unique=target[0] if len(target)==1 else None
    edge_rows.append([pi[x['package']],bi[(x['package'],x['source_bundle'])],x['from_module_id'],x['to_module_id'],
       scope[x['resolution_scope']],pi[unique['package']] if unique else -1,bi[(unique['package'],unique['source_bundle'])] if unique else -1])
compact={'schema':'ddz-webpack-static-require-graph-v1','packages':packages,'bundles':[[x[0],x[1]] for x in bundle_keys],
 'module_rows':[[pi[x['package']],bi[(x['package'],x['source_bundle'])],x['webpack_module_id'],int(x['function_bytes']),x['function_sha256']] for x in mods],
 'edge_rows':edge_rows,'scope_codes':{str(v):k for k,v in scope.items()}}
(out/'DDZ_Stage186_NonPlugin_Webpack_Require_Graph.compact.json').write_text(json.dumps(compact,separators=(',',':'))+'\n',encoding='utf-8')
coll=[]
for mid,rows in sorted(owner.items()):
 if len(rows)>1:
  for x in rows: coll.append({'module_id':mid,'owner_count':len(rows),'package':x['package'],'source_bundle':x['source_bundle'],
    'function_bytes':x['function_bytes'],'function_sha256':x['function_sha256'],
    'identical_to_other_owners':len({z['function_sha256'] for z in rows})==1})
if coll:
 with (out/'DDZ_Stage186_Module_ID_Collisions.csv').open('w',newline='',encoding='utf-8-sig') as f:
  w=csv.DictWriter(f,fieldnames=list(coll[0]));w.writeheader();w.writerows(coll)
print(json.dumps({'modules':len(mods),'edges':len(edges),'compact_module_index_bytes':(out/'DDZ_Stage186_NonPlugin_Module_ID_Index.compact.json').stat().st_size,
 'compact_graph_bytes':(out/'DDZ_Stage186_NonPlugin_Webpack_Require_Graph.compact.json').stat().st_size,
 'colliding_ids':len({x['module_id'] for x in coll})},indent=2))
