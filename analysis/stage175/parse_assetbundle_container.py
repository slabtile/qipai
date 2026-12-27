#!/usr/bin/env python3
"""Extract AssetBundle PreloadTable and Container references from device-cache ZIPs.
Uses the Stage174 parser in ../stage174; dependency: pip install lz4.
"""
import argparse, csv, os, sys, zipfile
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "stage174"))
from parse_device_unityfs import parse_unityfs, parse_serialized_file

def align4(x): return (x + 3) & ~3

def read_string(buf, pos, endian):
    import struct
    n = struct.unpack_from(endian + "I", buf, pos)[0]; pos += 4
    s = buf[pos:pos+n].decode("utf-8", "replace")
    return s, align4(pos + n)

def parse_assetbundle(cab, sf):
    import struct
    assetbundle_type_ids = [i for i,t in enumerate(sf["types"]) if t["class_id"] == 142]
    matches = [o for o in sf["objects"] if o[3] in assetbundle_type_ids]
    if len(matches) != 1: raise ValueError(f"AssetBundle object count={len(matches)}")
    path_id, start, size, type_index = matches[0]
    pos = sf["data_offset"] + start
    obj = cab[pos:pos+size]
    name, pos = read_string(obj, 0, sf["endian"])
    preload_count = struct.unpack_from(sf["endian"]+"i", obj, pos)[0]; pos += 4
    if preload_count < 0 or preload_count > 2_000_000: raise ValueError("invalid preload count")
    preload = []
    for _ in range(preload_count):
        file_id = struct.unpack_from(sf["endian"]+"i", obj, pos)[0]; pos += 4
        ref_path_id = struct.unpack_from(sf["endian"]+"q", obj, pos)[0]; pos += 8
        preload.append((file_id, ref_path_id))
    container_count = struct.unpack_from(sf["endian"]+"i", obj, pos)[0]; pos += 4
    if container_count < 0 or container_count > 2_000_000: raise ValueError("invalid container count")
    object_by_path = {o[0]: o for o in sf["objects"]}
    entries = []
    for index in range(container_count):
        key, pos = read_string(obj, pos, sf["endian"])
        preload_index, preload_size = struct.unpack_from(sf["endian"]+"ii", obj, pos); pos += 8
        file_id = struct.unpack_from(sf["endian"]+"i", obj, pos)[0]; pos += 4
        ref_path_id = struct.unpack_from(sf["endian"]+"q", obj, pos)[0]; pos += 8
        target = object_by_path.get(ref_path_id) if file_id == 0 else None
        target_class_id = sf["types"][target[3]]["class_id"] if target else ""
        target_size = target[2] if target else ""
        preload_ok = preload_index >= 0 and preload_size >= 0 and preload_index + preload_size <= len(preload)
        entries.append({"container_index":index,"container_key":key,"preload_index":preload_index,
          "preload_size":preload_size,"file_id":file_id,"path_id":ref_path_id,
          "target_class_id":target_class_id,"target_object_bytes":target_size,
          "target_object_found":"yes" if target else "no",
          "preload_range_valid":"yes" if preload_ok else "no"})
    return name, preload, entries, pos, len(obj), object_by_path

def main():
    ap=argparse.ArgumentParser()
    ap.add_argument("input",help="ZIP containing .bundle files or directory")
    ap.add_argument("--output",default="stage175_output")
    a=ap.parse_args(); out=Path(a.output); out.mkdir(parents=True,exist_ok=True)
    if zipfile.is_zipfile(a.input):
        with zipfile.ZipFile(a.input) as z: items=[(n,z.read(n)) for n in z.namelist() if n.lower().endswith('.bundle')]
    else: items=[(str(p),p.read_bytes()) for p in Path(a.input).rglob('*.bundle')]
    details=[]; summaries=[]
    for name,raw in items:
        try:
            u=parse_unityfs(raw)
            if len(u['directories']) != 1: raise ValueError('expected one CAB')
            off,size,flags,cab_name=u['directories'][0]; cab=u['data'][off:off+size]
            sf=parse_serialized_file(cab)
            m_name,preload,entries,used,obj_size,object_by_path=parse_assetbundle(cab,sf)
            valid=sum(e['target_object_found']=='yes' and e['preload_range_valid']=='yes' for e in entries)
            preload_local=sum(file_id==0 for file_id,path_id in preload)
            preload_external=len(preload)-preload_local
            preload_local_found=sum(file_id==0 and path_id in object_by_path for file_id,path_id in preload)
            for e in entries: e.update({'bundle':os.path.basename(name),'cab_name':cab_name,'assetbundle_m_name':m_name})
            details.extend(entries)
            summaries.append({'bundle':os.path.basename(name),'cab_name':cab_name,'assetbundle_m_name':m_name,
              'preload_count':len(preload),'preload_local_refs':preload_local,
              'preload_external_refs':preload_external,'preload_local_refs_found':preload_local_found,
              'container_count':len(entries),'container_refs_valid':valid,
              'all_container_refs_valid':'yes' if valid==len(entries) else 'no',
              'assetbundle_object_bytes':obj_size,'parsed_container_end_offset':used,
              'assetbundle_object_trailing_bytes':obj_size-used})
        except Exception as e: summaries.append({'bundle':os.path.basename(name),'error':str(e)})
    for filename,rows in [('DDZ_Stage175_AssetBundle_Container_Entries.csv',details),('DDZ_Stage175_AssetBundle_Container_Summary.csv',summaries)]:
        fields=sorted({k for r in rows for k in r})
        with (out/filename).open('w',newline='',encoding='utf-8-sig') as f:
            w=csv.DictWriter(f,fieldnames=fields);w.writeheader();w.writerows(rows)
    good=sum('error' not in r for r in summaries)
    print(f"Parsed AssetBundle Containers: {good}/{len(summaries)} bundles; {len(details)} entries")
    if good != len(summaries): sys.exit(2)
if __name__=='__main__': main()
