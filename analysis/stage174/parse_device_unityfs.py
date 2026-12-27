#!/usr/bin/env python3
"""Parse UnityFS v8 device-cache bundles from the 2022.3.61t4 build.
Supports the observed flags 0x243 layout and SerializedFile v22 with TypeTree disabled.
Dependency: python -m pip install lz4
"""
import argparse, csv, os, struct, sys, zipfile
from pathlib import Path
try:
    import lz4.block
except ImportError:
    raise SystemExit("Install dependency: python -m pip install lz4")

def cstring(buf, pos):
    end = buf.index(b"\0", pos)
    return buf[pos:end].decode("utf-8", "replace"), end + 1

def parse_unityfs(buf):
    sig, p = cstring(buf, 0)
    if sig != "UnityFS": raise ValueError(f"not UnityFS: {sig!r}")
    version = struct.unpack_from(">I", buf, p)[0]; p += 4
    player, p = cstring(buf, p); engine, p = cstring(buf, p)
    declared = struct.unpack_from(">Q", buf, p)[0]; p += 8
    csz, usz, flags = struct.unpack_from(">III", buf, p); p += 12
    info_off = ((p + 15) & ~15) if flags & 0x200 else p
    comp = buf[info_off:info_off + csz]
    if len(comp) != csz: raise ValueError("truncated BlockInfo")
    method = flags & 0x3F
    info = lz4.block.decompress(comp, uncompressed_size=usz) if method in (2, 3) else comp if method == 0 else None
    if info is None or len(info) != usz: raise ValueError("unsupported or invalid BlockInfo compression")
    q = 16; count = struct.unpack_from(">I", info, q)[0]; q += 4
    blocks = []
    for _ in range(count):
        unc, comp_size, bflags = struct.unpack_from(">IIH", info, q); q += 10
        blocks.append((unc, comp_size, bflags))
    dcount = struct.unpack_from(">I", info, q)[0]; q += 4
    dirs = []
    for _ in range(dcount):
        off, size, dflags = struct.unpack_from(">qQI", info, q); q += 20
        name, q = cstring(info, q); dirs.append((off, size, dflags, name))
    data_off = info_off + csz
    if flags & 0x200: data_off = (data_off + 15) & ~15
    pos = data_off; parts = []
    for unc, comp_size, bflags in blocks:
        chunk = buf[pos:pos + comp_size]; pos += comp_size
        if len(chunk) != comp_size: raise ValueError("truncated data block")
        method = bflags & 0x3F
        dec = lz4.block.decompress(chunk, uncompressed_size=unc) if method in (2, 3) else chunk if method == 0 else None
        if dec is None or len(dec) != unc: raise ValueError("data block decode mismatch")
        parts.append(dec)
    if declared != len(buf): raise ValueError("UnityFS file size mismatch")
    return {"version":version,"engine":engine,"flags":flags,"info_off":info_off,
            "blocks":blocks,"dirs":dirs,"data":b"".join(parts)}

def parse_serialized(raw):
    version = struct.unpack_from(">I", raw, 8)[0]
    if version != 22: raise ValueError(f"expected SerializedFile v22, got {version}")
    endian = "<" if raw[16] == 0 else ">"
    metadata = struct.unpack_from(">I", raw, 20)[0]
    file_size = struct.unpack_from(">Q", raw, 24)[0]
    data_off = struct.unpack_from(">Q", raw, 32)[0]
    engine, p = cstring(raw, 48)
    platform = struct.unpack_from(endian+"i", raw, p)[0]; p += 4
    tree = raw[p]; p += 1
    if tree: raise ValueError("TypeTree-enabled file unsupported")
    type_count = struct.unpack_from(endian+"i", raw, p)[0]; p += 4
    types = []
    for _ in range(type_count):
        cid = struct.unpack_from(endian+"i", raw, p)[0]; p += 4
        stripped = raw[p]; p += 1
        script_index = struct.unpack_from(endian+"h", raw, p)[0]; p += 2
        script_id = None
        if cid == 114: script_id = raw[p:p+16].hex(); p += 16
        old_hash = raw[p:p+16].hex(); p += 16
        types.append((cid, stripped, script_index, script_id, old_hash))
    obj_count = struct.unpack_from(endian+"i", raw, p)[0]; p += 4
    p = (p + 3) & ~3
    objects = []
    for _ in range(obj_count):
        p = (p + 3) & ~3
        path_id = struct.unpack_from(endian+"q", raw, p)[0]; p += 8
        start = struct.unpack_from(endian+"Q", raw, p)[0]; p += 8
        size = struct.unpack_from(endian+"I", raw, p)[0]; p += 4
        type_id = struct.unpack_from(endian+"i", raw, p)[0]; p += 4
        objects.append((path_id, start, size, type_id))
    if file_size != len(raw): raise ValueError("SerializedFile size mismatch")
    if data_off > len(raw) or metadata > len(raw): raise ValueError("invalid metadata/data offset")
    if any(start+size > len(raw)-data_off or not 0 <= tid < len(types) for _,start,size,tid in objects):
        raise ValueError("invalid object table range or type index")
    return {"version":version,"endian":endian,"metadata":metadata,"file_size":file_size,
            "data_off":data_off,"engine":engine,"platform":platform,"tree":tree,
            "types":types,"objects":objects}

def inspect(name, raw):
    u = parse_unityfs(raw)
    if len(u["dirs"]) != 1: raise ValueError("expected one CAB directory")
    off, size, dflags, cab_name = u["dirs"][0]
    cab = u["data"][off:off+size]
    if len(cab) != size or size != len(u["data"]): raise ValueError("CAB size mismatch")
    s = parse_serialized(cab)
    ab_types = [i for i,t in enumerate(s["types"]) if t[0] == 142]
    ab_objects = [o for o in s["objects"] if o[3] in ab_types]
    if len(ab_objects) != 1: raise ValueError(f"AssetBundle object count={len(ab_objects)}")
    path_id, start, obj_size, type_id = ab_objects[0]
    npos = s["data_off"] + start
    nlen = struct.unpack_from(s["endian"]+"I", cab, npos)[0]
    m_name = cab[npos+4:npos+4+nlen].decode("utf-8","replace")
    return {"bundle":os.path.basename(name),"bundle_bytes":len(raw),"unityfs_version":u["version"],
      "unity_engine":u["engine"],"unity_flags":f"0x{u['flags']:03X}","block_info_offset":u["info_off"],
      "block_count":len(u["blocks"]),"compressed_block_bytes":sum(x[1] for x in u["blocks"]),
      "decompressed_block_bytes":sum(x[0] for x in u["blocks"]),
      "block_flags":";".join(map(str,sorted({x[2] for x in u["blocks"]}))),
      "cab_name":cab_name,"cab_bytes":size,"serialized_version":s["version"],
      "serialized_engine":s["engine"],"platform":s["platform"],
      "endian":"little" if s["endian"]=="<" else "big","type_tree_enabled":s["tree"],
      "type_count":len(s["types"]),"object_count":len(s["objects"]),
      "object_records_valid":len(s["objects"]),"assetbundle_object_path_id":path_id,
      "assetbundle_object_bytes":obj_size,"assetbundle_m_name":m_name}

def main():
    ap=argparse.ArgumentParser()
    ap.add_argument("input",help="ZIP containing .bundle files or a directory")
    ap.add_argument("--output",default="stage174_output")
    a=ap.parse_args(); out=Path(a.output); out.mkdir(parents=True,exist_ok=True)
    if zipfile.is_zipfile(a.input):
        with zipfile.ZipFile(a.input) as z: items=[(n,z.read(n)) for n in z.namelist() if n.lower().endswith(".bundle")]
    else: items=[(str(p),p.read_bytes()) for p in Path(a.input).rglob("*.bundle")]
    results=[]
    for name,raw in items:
        try: results.append(inspect(name,raw))
        except Exception as e: results.append({"bundle":os.path.basename(name),"error":str(e)})
    fields=sorted({k for r in results for k in r})
    with (out/"UnityFS_SerializedFile_Inventory.csv").open("w",newline="",encoding="utf-8-sig") as f:
        w=csv.DictWriter(f,fieldnames=fields);w.writeheader();w.writerows(results)
    ok=sum("error" not in r for r in results)
    print(f"Parsed {ok}/{len(results)} bundles; output: {out/'UnityFS_SerializedFile_Inventory.csv'}")
    if ok != len(results): sys.exit(2)
if __name__=="__main__": main()
