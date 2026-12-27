#!/usr/bin/env python3
"""Build Stage201 crosswalk between BGM AudioClip Chat_N records and extracted OGGs.

This intentionally distinguishes exact Catalog-path candidate relations from
basename-only relations. Neither class claims that the AudioClip binary payload
has been proven byte-identical to the candidate OGG file.
"""
from __future__ import annotations
import argparse, csv, json
from collections import defaultdict
from pathlib import Path

def read_csv(path: Path):
    with path.open("r", newline="", encoding="utf-8-sig") as f:
        return list(csv.DictReader(f))

def write_csv(path: Path, rows, fields):
    with path.open("w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=fields, extrasaction="ignore")
        w.writeheader()
        w.writerows(rows)

def main():
    ap=argparse.ArgumentParser()
    ap.add_argument("--master-index",type=Path,required=True)
    ap.add_argument("--audioclip-crosswalk",type=Path,required=True)
    ap.add_argument("--output-dir",type=Path,required=True)
    args=ap.parse_args()
    args.output_dir.mkdir(parents=True,exist_ok=True)

    master=read_csv(args.master_index)
    clips=[r for r in read_csv(args.audioclip_crosswalk)
           if r.get("clip_name","").startswith("Chat_") and
           r.get("clip_name","")[5:].isdigit()]
    oggs=[r for r in master if r.get("record_type")=="DialectZip_OGG"]
    by_name=defaultdict(list)
    for o in oggs:
        by_name[o.get("file_name","").lower()].append(o)

    rows=[]
    clip_with_any=set()
    clip_with_exact=set()
    kinds=defaultdict(int)
    archive_counts=defaultdict(int)
    no_exact_names=set()
    for c in clips:
        catalog_paths={x for x in c.get("catalog_voice_paths","").split(";") if x}
        candidates=by_name.get((c.get("clip_name","")+".ogg").lower(),[])
        if candidates:
            clip_with_any.add(c.get("container_index",""))
        exact_for_clip=False
        for o in candidates:
            exact=o.get("resource_path","") in catalog_paths
            exact_for_clip |= exact
            relation=("exact_catalog_path_candidate" if exact else "basename_only_candidate")
            kinds[relation]+=1
            archive_counts[o.get("source_archive","")]+=1
            rows.append({
                "container_index":c.get("container_index",""),
                "container_key":c.get("container_key",""),
                "clip_name":c.get("clip_name",""),
                "clip_duration_seconds":c.get("duration_seconds",""),
                "clip_resource_offset":c.get("resource_offset",""),
                "clip_resource_size_bytes":c.get("resource_size_bytes",""),
                "catalog_voice_path_candidate_count":c.get("catalog_voice_path_count",""),
                "source_archive":o.get("source_archive",""),
                "ogg_resource_path":o.get("resource_path",""),
                "ogg_size_bytes":o.get("size_bytes",""),
                "ogg_sha256":o.get("sha256",""),
                "ogg_duration_seconds":o.get("duration_seconds",""),
                "relation_type":relation,
                "interpretation":(
                    "Exact path occurs in AudioClip's Catalog path candidate list; binary payload identity not proven."
                    if exact else
                    "Same basename only; candidate relation, not a verified asset mapping."
                )
            })
        if exact_for_clip:
            clip_with_exact.add(c.get("container_index",""))
        else:
            no_exact_names.add(c.get("clip_name",""))

    rows.sort(key=lambda r:(int(r["container_index"]),r["source_archive"],r["ogg_resource_path"]))
    fields=list(rows[0].keys()) if rows else [
        "container_index","container_key","clip_name","clip_duration_seconds",
        "clip_resource_offset","clip_resource_size_bytes","catalog_voice_path_candidate_count",
        "source_archive","ogg_resource_path","ogg_size_bytes","ogg_sha256",
        "ogg_duration_seconds","relation_type","interpretation"]
    write_csv(args.output_dir/"DDZ_Stage201_AudioClip_DialectOGG_Crosswalk.csv",rows,fields)

    summary={
      "stage":201,"chat_n_audioclip_records":len(clips),
      "unique_chat_n_names":len({r["clip_name"] for r in clips}),
      "extracted_dialect_ogg_files":len(oggs),
      "unique_ogg_basenames":len(by_name),
      "candidate_relations":len(rows),
      "clip_records_with_any_same_basename_ogg_candidate":len(clip_with_any),
      "clip_records_with_exact_catalog_path_candidate":len(clip_with_exact),
      "clip_records_without_exact_catalog_path_candidate":len(clips)-len(clip_with_exact),
      "relation_types":dict(kinds),"candidate_relations_by_archive":dict(archive_counts),
      "basename_only_clip_record_names":sorted(no_exact_names),
      "ogg_entries_with_sha256":sum(bool(r.get("sha256")) for r in oggs),
      "ogg_entries_with_size":sum(bool(r.get("size_bytes")) for r in oggs),
      "ogg_entries_with_duration_metadata":sum(bool(r.get("duration_seconds")) for r in oggs),
      "binary_equality_verified":False,
      "binary_verification_limit":"AudioClip payload bytes are not included in the input crosswalk; this is a path/basename/hash manifest, not a binary-equality test."
    }
    (args.output_dir/"DDZ_Stage201_Machine_Summary.json").write_text(
      json.dumps(summary,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    print(json.dumps(summary,ensure_ascii=False,indent=2))

if __name__=="__main__":
    main()
