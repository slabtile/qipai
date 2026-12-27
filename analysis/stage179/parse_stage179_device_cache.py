#!/usr/bin/env python3
"""Stage179 parser for the uploaded WeChat DDZ targeted cache ZIP.
Requires Python 3.9+ and `pip install lz4`; no network access required.
"""
from __future__ import annotations
import argparse, csv, hashlib, io, json, os, struct, zipfile, collections
from pathlib import Path
import lz4.block


def cstring(buf: bytes, pos: int):
    end = buf.index(b"\0", pos)
    return buf[pos:end].decode("utf-8", "replace"), end + 1


def parse_unityfs(buf: bytes):
    sig, p = cstring(buf, 0)
    if sig != "UnityFS": raise ValueError(f"not UnityFS: {sig}")
    version = struct.unpack_from(">I", buf, p)[0]; p += 4
    player, p = cstring(buf, p); engine, p = cstring(buf, p)
    declared = struct.unpack_from(">Q", buf, p)[0]; p += 8
    info_c, info_u, flags = struct.unpack_from(">III", buf, p); p += 12
    info_off = ((p + 15) & ~15) if flags & 0x200 else p
    comp = buf[info_off:info_off + info_c]
    method = flags & 0x3F
    if method in (2, 3): info = lz4.block.decompress(comp, uncompressed_size=info_u)
    elif method == 0: info = comp
    else: raise ValueError(f"unsupported BlockInfo compression {method}")
    q = 16; nblocks = struct.unpack_from(">I", info, q)[0]; q += 4; blocks=[]
    for _ in range(nblocks):
        unc, c, fl = struct.unpack_from(">IIH", info, q); q += 10; blocks.append((unc,c,fl))
    ndirs = struct.unpack_from(">I", info, q)[0]; q += 4; dirs=[]
    for _ in range(ndirs):
        off, size, fl = struct.unpack_from(">qQI", info, q); q += 20
        name, q = cstring(info, q); dirs.append((off,size,fl,name))
    dataoff = info_off + info_c
    if flags & 0x200: dataoff = (dataoff + 15) & ~15
    chunks=[]
    for unc,c,fl in blocks:
        chunk=buf[dataoff:dataoff+c]; dataoff += c
        m=fl & 0x3F
        dec=lz4.block.decompress(chunk,uncompressed_size=unc) if m in (2,3) else chunk if m==0 else None
        if dec is None or len(dec)!=unc: raise ValueError("invalid data block")
        chunks.append(dec)
    if declared != len(buf): raise ValueError("UnityFS file size mismatch")
    return {"version":version,"engine":engine,"flags":flags,"blocks":blocks,"directories":dirs,"data":b"".join(chunks)}


def parse_serialized_v22(raw: bytes):
    version=struct.unpack_from(">I",raw,8)[0]
    if version != 22: raise ValueError(f"SerializedFile version {version}, expected 22")
    endian="<" if raw[16]==0 else ">"
    metadata_size=struct.unpack_from(">I",raw,20)[0]
    file_size=struct.unpack_from(">Q",raw,24)[0]
    data_offset=struct.unpack_from(">Q",raw,32)[0]
    engine,p=cstring(raw,48); platform=struct.unpack_from(endian+"i",raw,p)[0]; p+=4
    type_tree_enabled=raw[p]; p+=1
    type_count=struct.unpack_from(endian+"i",raw,p)[0]; p+=4
    if not 0 < type_count < 10000: raise ValueError("invalid type count")
    types=[]
    for _ in range(type_count):
        class_id=struct.unpack_from(endian+"i",raw,p)[0]; p+=4
        stripped=raw[p]; p+=1
        script_index=struct.unpack_from(endian+"h",raw,p)[0]; p+=2
        script_id=None
        if class_id==114: script_id=raw[p:p+16].hex(); p+=16
        old_hash=raw[p:p+16].hex(); p+=16
        node_count=0; string_size=0; deps=[]
        if type_tree_enabled:
            node_count,string_size=struct.unpack_from(endian+"ii",raw,p); p+=8
            if not 0 <= node_count <= 200000 or not 0 <= string_size <= 20000000: raise ValueError("invalid TypeTree size")
            p += node_count * 32
            if p+string_size+4 > len(raw): raise ValueError("TypeTree exceeds file")
            p += string_size
            dep_count=struct.unpack_from(endian+"i",raw,p)[0]; p+=4
            if not 0 <= dep_count <= 200000: raise ValueError("invalid type dependency count")
            if dep_count: deps=list(struct.unpack_from(endian+"i"*dep_count,raw,p))
            p += dep_count*4
        types.append({"class_id":class_id,"stripped":stripped,"script_type_index":script_index,
                      "script_id":script_id,"old_type_hash":old_hash,"node_count":node_count,
                      "string_buffer_size":string_size,"dependencies":deps})
    object_count=struct.unpack_from(endian+"i",raw,p)[0]; p+=4
    if not 0 <= object_count <= 5000000: raise ValueError("invalid object count")
    p=(p+3)&~3; objects=[]
    for _ in range(object_count):
        p=(p+3)&~3
        path_id=struct.unpack_from(endian+"q",raw,p)[0]; p+=8
        start=struct.unpack_from(endian+"Q",raw,p)[0]; p+=8
        size=struct.unpack_from(endian+"I",raw,p)[0]; p+=4
        type_id=struct.unpack_from(endian+"i",raw,p)[0]; p+=4
        objects.append((path_id,start,size,type_id))
    if file_size != len(raw) or data_offset > file_size: raise ValueError("SerializedFile header size mismatch")
    if any(not 0 <= o[3] < len(types) or o[1]+o[2] > file_size-data_offset for o in objects):
        raise ValueError("invalid object record bounds")
    return {"version":version,"endian":endian,"metadata_size":metadata_size,"file_size":file_size,
            "data_offset":data_offset,"engine":engine,"platform":platform,
            "type_tree_enabled":type_tree_enabled,"types":types,"objects":objects,
            "object_count":object_count,"metadata_cursor":p}


def read_aligned_string(buf, pos, endian):
    n=struct.unpack_from(endian+"I",buf,pos)[0]; pos+=4
    s=buf[pos:pos+n].decode("utf-8","replace")
    pos=(pos+n+3)&~3
    return s,pos


def parse_assetbundle_container(cab, sf):
    ab_types=[i for i,t in enumerate(sf["types"]) if t["class_id"]==142]
    ab_objs=[o for o in sf["objects"] if o[3] in ab_types]
    if len(ab_objs)!=1: raise ValueError(f"AssetBundle object count {len(ab_objs)}")
    path_id,start,size,type_id=ab_objs[0]; obj=cab[sf["data_offset"]+start:sf["data_offset"]+start+size]
    name,pos=read_aligned_string(obj,0,sf["endian"])
    preload_count=struct.unpack_from(sf["endian"]+"i",obj,pos)[0]; pos+=4
    if not 0<=preload_count<=2000000: raise ValueError("invalid preload count")
    preload=[]
    for _ in range(preload_count):
        file_id=struct.unpack_from(sf["endian"]+"i",obj,pos)[0]; pos+=4
        pid=struct.unpack_from(sf["endian"]+"q",obj,pos)[0]; pos+=8
        preload.append((file_id,pid))
    count=struct.unpack_from(sf["endian"]+"i",obj,pos)[0]; pos+=4
    if not 0<=count<=2000000: raise ValueError("invalid container count")
    object_by_path={o[0]:o for o in sf["objects"]}; entries=[]
    for i in range(count):
        key,pos=read_aligned_string(obj,pos,sf["endian"])
        preload_index,preload_size=struct.unpack_from(sf["endian"]+"ii",obj,pos); pos+=8
        file_id=struct.unpack_from(sf["endian"]+"i",obj,pos)[0]; pos+=4
        ref_path=struct.unpack_from(sf["endian"]+"q",obj,pos)[0]; pos+=8
        target=object_by_path.get(ref_path) if file_id==0 else None
        class_id=sf["types"][target[3]]["class_id"] if target else ""
        entries.append({"container_index":i,"container_key":key,"preload_index":preload_index,
          "preload_size":preload_size,"file_id":file_id,"path_id":ref_path,
          "target_class_id":class_id,"target_object_bytes":target[2] if target else "",
          "target_object_found":"yes" if target else "no",
          "preload_range_valid":"yes" if 0<=preload_index and 0<=preload_size and preload_index+preload_size<=len(preload) else "no"})
    return name,preload,entries


def read_varint(buf,p):
    value=0; shift=0
    while p<len(buf):
        b=buf[p]; p+=1; value |= (b&127)<<shift
        if b<128: return value,p
        shift+=7
        if shift>70: raise ValueError("protobuf varint overflow")
    raise ValueError("truncated protobuf varint")


def parse_proto_fields(buf):
    p=0; result=[]
    while p<len(buf):
        tag,p=read_varint(buf,p); number=tag>>3; wire=tag&7
        if number==0: raise ValueError("protobuf field number zero")
        if wire==0: value,p=read_varint(buf,p)
        elif wire==1: value=buf[p:p+8]; p+=8
        elif wire==2:
            n,p=read_varint(buf,p); value=buf[p:p+n]; p+=n
            if len(value)!=n: raise ValueError("truncated length-delimited field")
        elif wire==5: value=buf[p:p+4]; p+=4
        else: raise ValueError(f"unsupported protobuf wire type {wire}")
        result.append((number,wire,value))
    return result


def signed64(v): return v-(1<<64) if isinstance(v,int) and v>=(1<<63) else v


def csv_write(path, rows):
    rows=list(rows)
    fields=list(dict.fromkeys(k for r in rows for k in r))
    with open(path,"w",newline="",encoding="utf-8-sig") as f:
        w=csv.DictWriter(f,fieldnames=fields); w.writeheader(); w.writerows(rows)


def main():
    ap=argparse.ArgumentParser()
    ap.add_argument("input_zip",help="Device_Cache_Targeted_Collection.zip")
    ap.add_argument("--output",default="stage179_output")
    args=ap.parse_args(); out=Path(args.output); out.mkdir(parents=True,exist_ok=True)
    with zipfile.ZipFile(args.input_zip) as z:
        names=z.namelist()
        # 1) Parse all four UnityFS audio bundles.
        summary=[]; objects=[]; containers=[]; type_rows=[]; keysets={}
        for n in names:
            if not n.lower().endswith(".ab"): continue
            raw=z.read(n); u=parse_unityfs(raw)
            if len(u["directories"])!=1: raise ValueError(f"{n}: expected one CAB")
            off,size,flags,cabname=u["directories"][0]; cab=u["data"][off:off+size]
            sf=parse_serialized_v22(cab)
            abname,preload,entries=parse_assetbundle_container(cab,sf)
            counts=collections.Counter(sf["types"][o[3]]["class_id"] for o in sf["objects"])
            bundle=os.path.basename(n)
            for e in entries: e.update({"bundle":bundle,"cab_name":cabname,"assetbundle_m_name":abname})
            containers.extend(entries); keysets[bundle]={e["container_key"] for e in entries}
            for o in sf["objects"]:
                objects.append({"bundle":bundle,"path_id":o[0],"class_id":sf["types"][o[3]]["class_id"],
                  "type_index":o[3],"byte_start":o[1],"byte_size":o[2]})
            for i,t in enumerate(sf["types"]):
                type_rows.append({"bundle":bundle,"type_index":i,"class_id":t["class_id"],
                  "type_tree_nodes":t["node_count"],"type_tree_string_bytes":t["string_buffer_size"],
                  "type_dependencies":len(t["dependencies"])})
            summary.append({"bundle":bundle,"bundle_bytes":len(raw),"unityfs_version":u["version"],
              "unity_engine":u["engine"],"unity_flags":f"0x{u['flags']:03X}","cab_name":cabname,
              "cab_bytes":len(cab),"serialized_version":sf["version"],"platform":sf["platform"],
              "type_tree_enabled":sf["type_tree_enabled"],"type_count":len(sf["types"]),
              "object_count":sf["object_count"],"class_id_counts":json.dumps(dict(counts),ensure_ascii=False),
              "assetbundle_m_name":abname,"preload_count":len(preload),"container_count":len(entries),
              "container_targets_found":sum(e["target_object_found"]=="yes" for e in entries),
              "container_preload_ranges_valid":sum(e["preload_range_valid"]=="yes" for e in entries),
              "metadata_cursor":sf["metadata_cursor"],"metadata_size":sf["metadata_size"]})
        compare=[]
        ks=list(keysets)
        for i,a in enumerate(ks):
            for b in ks[i+1:]:
                inter=keysets[a]&keysets[b]
                compare.append({"bundle_a":a,"bundle_b":b,"keys_a":len(keysets[a]),"keys_b":len(keysets[b]),
                  "overlap":len(inter),"union":len(keysets[a]|keysets[b]),
                  "a_subset_b":"yes" if keysets[a]<=keysets[b] else "no",
                  "b_subset_a":"yes" if keysets[b]<=keysets[a] else "no"})
        csv_write(out/"DDZ_Stage179_UnityFS_Bundle_Summary.csv",summary)
        csv_write(out/"DDZ_Stage179_UnityFS_Object_Manifest.csv",objects)
        csv_write(out/"DDZ_Stage179_UnityFS_Type_Manifest.csv",type_rows)
        csv_write(out/"DDZ_Stage179_UnityFS_Container_Manifest.csv",containers)
        csv_write(out/"DDZ_Stage179_UnityFS_Container_Comparison.csv",compare)

        # 2) Decode QuickChatVoiceCfg using generic protobuf wire parsing.
        cfg_names=[n for n in names if "QuickChatVoiceCfg.pbbin.mina" in n]
        if len(cfg_names)!=1: raise ValueError(f"QuickChatVoiceCfg file count {len(cfg_names)}")
        cfg=z.read(cfg_names[0]); root=parse_proto_fields(cfg)
        categories=[]; chats=[]; voice_groups=[]; other=[]
        for top,wire,value in root:
            if wire!=2: continue
            sub=parse_proto_fields(value)
            def getstr(field):
                vals=[v.decode("utf-8","replace") for f,w,v in sub if f==field and w==2]
                return vals[0] if vals else ""
            def getint(field):
                vals=[signed64(v) for f,w,v in sub if f==field and w==0]
                return vals[0] if vals else ""
            if top==1:
                categories.append({"category_id":getint(1),"category_name":getstr(2),"icon_path":getstr(3)})
            elif top==2:
                chats.append({"quickchat_id":getint(1),"text":getstr(2),"alternate_text":getstr(3),
                  "voice_resource_field4":getstr(4),"category":getstr(5),"flag_field9":getint(9),
                  "wire_fields":";".join(str(f) for f,w,v in sub)})
            elif top==3:
                voice_groups.append({"group_id":getint(1),"field2":getstr(2),"field3":getstr(3),
                  "event_names":";".join(v.decode("utf-8","replace") for f,w,v in sub if f==6 and w==2)})
            else:
                other.append({"top_field":top,"record_bytes":len(value),"wire_fields":";".join(str(f) for f,w,v in sub)})
        csv_write(out/"DDZ_Stage179_QuickChat_Categories.csv",categories)
        csv_write(out/"DDZ_Stage179_QuickChat_Entries.csv",chats)
        csv_write(out/"DDZ_Stage179_QuickChat_VoiceGroups.csv",voice_groups)
        csv_write(out/"DDZ_Stage179_QuickChat_OtherRecords.csv",other)

        # 3) Inventory MP3 files directly from ZIP; hashes prove identity, not speaker semantics.
        mp3=[]
        for n in names:
            if not n.lower().endswith(".mp3"): continue
            b=z.read(n); row={"path_in_zip":n,"file_name":os.path.basename(n),"bytes":len(b),
              "sha256":hashlib.sha256(b).hexdigest(),"md5":hashlib.md5(b).hexdigest()}
            try:
                from mutagen.mp3 import MP3
                info=MP3(io.BytesIO(b)).info
                row.update({"duration_seconds":round(info.length,3),"bitrate":info.bitrate,
                  "sample_rate":info.sample_rate,"channels":info.channels})
            except Exception as exc: row["metadata_error"]=str(exc)
            mp3.append(row)
        csv_write(out/"DDZ_Stage179_MP3_Inventory.csv",mp3)

        # 4) Explicitly identify package/index inventory paths not represented by pulled files.
        inv_name=[n for n in names if n.endswith("Targeted_File_Inventory.csv")]
        if len(inv_name)!=1: raise ValueError("Targeted_File_Inventory.csv missing or ambiguous")
        inv=list(csv.DictReader(io.StringIO(z.read(inv_name[0]).decode("utf-8-sig"))))
        target_cats={"appbrand_commLib","appbrand_firstParty","appbrand_pagesidx"}
        missing=[r for r in inv if r.get("category") in target_cats and r.get("extension") in (".wxapkg",".idx")]
        csv_write(out/"DDZ_Stage179_Missing_AppBrand_Pull_Manifest.csv",missing)
        actual_files=[n for n in names if "/files/" in n and not n.endswith("/")]
        actual_by_root=collections.Counter(n.split("/files/",1)[1].split("/",1)[0] for n in actual_files)
        actual=collections.Counter(os.path.splitext(os.path.basename(n))[1].lower() for n in actual_files)
        summary_json={"zip_entries":len(names),"quickchat_cfg_bytes":len(cfg),"protobuf_root_records":len(root),
          "quickchat_categories":len(categories),"quickchat_entries":len(chats),"voice_event_groups":len(voice_groups),
          "other_proto_records":len(other),"unityfs_bundles":len(summary),"serialized_objects":len(objects),
          "container_entries":len(containers),"mp3_files":len(mp3),"inventory_rows":len(inv),
          "missing_appbrand_pull_candidates":len(missing),"actual_pulled_files":len(actual_files),
          "actual_files_by_root":dict(actual_by_root),"actual_file_extensions":dict(actual)}
        (out/"DDZ_Stage179_Machine_Summary.json").write_text(json.dumps(summary_json,ensure_ascii=False,indent=2),encoding="utf-8")
        print(json.dumps(summary_json,ensure_ascii=False,indent=2))

if __name__=="__main__": main()