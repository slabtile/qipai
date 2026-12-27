#!/usr/bin/env python3
"""Stage202 actual ZIP/Ogg integrity and AudioClip duration audit (stdlib only)."""
from __future__ import annotations
import argparse,csv,json,zipfile,zlib
from io import BytesIO
from pathlib import Path

def read_csv(path):
    with Path(path).open("r",newline="",encoding="utf-8-sig") as f:
        return list(csv.DictReader(f))

def ogg_info(data):
    p=0; granule=0; rate=0; channels=0; pages=0
    while p+27<=len(data):
        if data[p:p+4]!=b"OggS":
            p+=1; continue
        if data[p+4]!=0: raise ValueError("unsupported Ogg version")
        n=data[p+26]
        if p+27+n>len(data): break
        laces=data[p+27:p+27+n]; size=sum(laces); payload=p+27+n
        if payload+size>len(data): break
        g=int.from_bytes(data[p+6:p+14],"little",signed=True)
        if g>=0: granule=max(granule,g)
        if pages==0:
            packet=bytearray(); off=payload
            for length in laces:
                packet.extend(data[off:off+length]); off+=length
                if length<255: break
            i=packet.find(b"\x01vorbis")
            if i>=0 and i+16<=len(packet):
                channels=packet[i+11]
                rate=int.from_bytes(packet[i+12:i+16],"little")
        pages+=1; p=payload+size
    return {"ogg_pages":pages,"sample_rate_hz":rate,"channels":channels,
            "duration_seconds":granule/rate if rate else None}

def archive_ogg(audio_root):
    outer_path=audio_root/"语音.zip"
    with zipfile.ZipFile(outer_path) as outer:
        for nested_name in outer.namelist():
            if not nested_name.lower().endswith(".zip"): continue
            with zipfile.ZipFile(BytesIO(outer.read(nested_name))) as nested:
                for name in nested.namelist():
                    if name.lower().endswith(".ogg") and not name.endswith("/"):
                        data=nested.read(name)
                        yield {"archive":f"语音.zip::{nested_name}","source_type":"catalog_embedded",
                               "path":name,"file":Path(name).name,"size":len(data),
                               "crc32":f"{zlib.crc32(data)&0xffffffff:08x}",**ogg_info(data)}
    for archive_name in ("manhuangyouxinan_Dialect_Package.zip","manhuangyouxinv_Dialect_Package.zip"):
        with zipfile.ZipFile(audio_root/archive_name) as archive:
            for name in archive.namelist():
                if name.lower().endswith(".ogg") and not name.endswith("/"):
                    data=archive.read(name)
                    yield {"archive":archive_name,"source_type":"external_95_package",
                           "path":name,"file":Path(name).name,"size":len(data),
                           "crc32":f"{zlib.crc32(data)&0xffffffff:08x}",**ogg_info(data)}

def main():
    ap=argparse.ArgumentParser()
    ap.add_argument("--audio-root",type=Path,required=True)
    ap.add_argument("--audioclip-crosswalk",type=Path,required=True)
    ap.add_argument("--output-dir",type=Path,required=True)
    a=ap.parse_args(); a.output_dir.mkdir(parents=True,exist_ok=True)
    clips=[r for r in read_csv(a.audioclip_crosswalk)
           if r.get("clip_name","").startswith("Chat_") and r.get("clip_name","")[5:].isdigit()]
    oggs=list(archive_ogg(a.audio_root)); rows=[]
    for clip in clips:
        paths=set(x for x in clip.get("catalog_voice_paths","").split(";") if x)
        for ogg in oggs:
            if ogg["file"].lower()!=(clip["clip_name"]+".ogg").lower(): continue
            exact=ogg["path"] in paths
            diff=abs(float(clip["duration_seconds"])-float(ogg["duration_seconds"]))
            rows.append({
              "container_index":clip.get("container_index",""),"container_key":clip.get("container_key",""),
              "clip_name":clip["clip_name"],"clip_duration_seconds":clip["duration_seconds"],
              "clip_resource_offset":clip.get("resource_offset",""),"clip_resource_size_bytes":clip.get("resource_size_bytes",""),
              "source_archive":ogg["archive"],"source_type":ogg["source_type"],"ogg_path":ogg["path"],
              "ogg_size_bytes":ogg["size"],"ogg_crc32":ogg["crc32"],"ogg_sample_rate_hz":ogg["sample_rate_hz"],
              "ogg_channels":ogg["channels"],"ogg_pages":ogg["ogg_pages"],
              "ogg_duration_seconds":f'{ogg["duration_seconds"]:.6f}',"duration_abs_difference_seconds":f"{diff:.6f}",
              "relation_type":"exact_catalog_path_candidate" if exact else "basename_only_candidate"})
    rows.sort(key=lambda r:(int(r["container_index"]),r["source_archive"]))
    fields=list(rows[0]) if rows else ["container_index","clip_name"]
    with (a.output_dir/"DDZ_Stage202_AudioClip_OGG_Duration_Crosswalk.csv").open("w",newline="",encoding="utf-8-sig") as f:
        w=csv.DictWriter(f,fieldnames=fields);w.writeheader();w.writerows(rows)
    exact=[r for r in rows if r["relation_type"]=="exact_catalog_path_candidate"]
    base=[r for r in rows if r["relation_type"]=="basename_only_candidate"]
    def within(rs,t): return sum(float(r["duration_abs_difference_seconds"])<t for r in rs)
    all_valid=sum(x["sample_rate_hz"]>0 and x["channels"]>0 and x["duration_seconds"] is not None for x in oggs)
    summary={"stage":202,"ogg_count":len(oggs),"ogg_vorbis_valid_count":all_valid,
      "chat_n_audioclip_records":len(clips),"candidate_rows":len(rows),
      "exact_catalog_path_rows":len(exact),"basename_only_rows":len(base),
      "exact_path_duration":{"within50ms":within(exact,.05),"within100ms":within(exact,.1),"within250ms":within(exact,.25)},
      "basename_only_duration":{"within50ms":within(base,.05),"within100ms":within(base,.1),"within250ms":within(base,.25)},
      "binary_identity_verified":False}
    (a.output_dir/"DDZ_Stage202_Machine_Summary.json").write_text(json.dumps(summary,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    print(json.dumps(summary,ensure_ascii=False,indent=2))
if __name__=="__main__": main()
