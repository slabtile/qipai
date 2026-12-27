#!/usr/bin/env python3
"""Parse a WeChat AppBrand commLib.zip containing WXAPKG package files.

Verified layout: 0xBE, uint32 index length at 5, uint32 data length at 9,
0xED at 13, uint32 member count at 14, followed by UTF-8 path/offset/size records.
"""
from __future__ import annotations
import argparse, collections, csv, hashlib, json, zipfile
from pathlib import Path, PurePosixPath

def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()

def parse_wxapkg(data: bytes, package_name: str = "<memory>") -> list[dict]:
    if len(data) < 18 or data[0] != 0xBE or data[13] != 0xED:
        raise ValueError(f"{package_name}: invalid WXAPKG header markers")
    index_length = int.from_bytes(data[5:9], "big")
    data_length = int.from_bytes(data[9:13], "big")
    member_count = int.from_bytes(data[14:18], "big")
    pos, seen, entries, ranges = 18, set(), [], []
    for i in range(member_count):
        if pos + 4 > len(data): raise ValueError(f"{package_name}: truncated member name length at {i}")
        name_length = int.from_bytes(data[pos:pos+4], "big"); pos += 4
        if name_length <= 0 or pos + name_length + 8 > len(data):
            raise ValueError(f"{package_name}: invalid member name length at {i}")
        raw_name = data[pos:pos+name_length].decode("utf-8"); pos += name_length
        normalized = raw_name.lstrip("/")
        rel = PurePosixPath(normalized)
        if not normalized or rel.is_absolute() or ".." in rel.parts or "\\" in raw_name or "\x00" in raw_name:
            raise ValueError(f"{package_name}: unsafe member path {raw_name!r}")
        if normalized in seen: raise ValueError(f"{package_name}: duplicate member path {normalized!r}")
        seen.add(normalized)
        offset = int.from_bytes(data[pos:pos+4], "big")
        size = int.from_bytes(data[pos+4:pos+8], "big"); pos += 8
        if offset < pos or offset + size > len(data):
            raise ValueError(f"{package_name}: member range out of bounds: {normalized}")
        ranges.append((offset, offset+size, normalized))
        entries.append({"member":raw_name,"normalized_member":normalized,"offset":offset,
                        "size_bytes":size,"member_index":i})
    if pos - 14 != index_length: raise ValueError(f"{package_name}: index length mismatch")
    if sum(x["size_bytes"] for x in entries) != data_length: raise ValueError(f"{package_name}: data length mismatch")
    ranges.sort()
    for a,b in zip(ranges,ranges[1:]):
        if a[1] > b[0]: raise ValueError(f"{package_name}: overlapping members {a[2]} and {b[2]}")
    return entries

def main():
    ap=argparse.ArgumentParser()
    ap.add_argument("archive",type=Path); ap.add_argument("--output-dir",type=Path,required=True)
    ap.add_argument("--baseline-dir",type=Path); ap.add_argument("--no-extract",action="store_true")
    args=ap.parse_args(); raw=args.archive.read_bytes()
    packages=[]; all_rows=[]; exact_matches=[]; args.output_dir.mkdir(parents=True,exist_ok=True)
    with zipfile.ZipFile(args.archive) as outer:
        bad=outer.testzip()
        if bad: raise SystemExit(f"outer ZIP CRC failure: {bad}")
        inner_names=[n for n in outer.namelist() if not n.endswith("/") and n.lower().endswith(".wxapkg")]
        if not inner_names: raise SystemExit("no WXAPKG members found in outer ZIP")
        baseline={}
        if args.baseline_dir and args.baseline_dir.exists():
            for p in args.baseline_dir.rglob("*.wxapkg"):
                baseline.setdefault(sha256(p.read_bytes()),[]).append(str(p))
        for inner_name in inner_names:
            data=outer.read(inner_name); rows=parse_wxapkg(data,inner_name); h=sha256(data)
            packages.append({"inner_path":inner_name,"bytes":len(data),"sha256":h,
                "magic":"0xBE","marker":"0xED","index_length":int.from_bytes(data[5:9],"big"),
                "data_length":int.from_bytes(data[9:13],"big"),"member_count":len(rows),
                "index_valid":True,"data_length_valid":True,"ranges_in_bounds":True,
                "ranges_nonoverlap":True,"baseline_exact_sha_matches":baseline.get(h,[])})
            for old in baseline.get(h,[]): exact_matches.append({"inner_path":inner_name,"baseline_path":old,"sha256":h})
            package_root=args.output_dir/Path(inner_name).stem
            for row in rows:
                payload=data[row["offset"]:row["offset"]+row["size_bytes"]]
                row["sha256"]=sha256(payload)
                row["extension"]=PurePosixPath(row["normalized_member"]).suffix.lower() or "<none>"
                row["first16_hex"]=payload[:16].hex()
                if not args.no_extract:
                    target=package_root/Path(*PurePosixPath(row["normalized_member"]).parts)
                    target.parent.mkdir(parents=True,exist_ok=True); target.write_bytes(payload)
                    row["extracted_path"]=str(target)
                all_rows.append({"package":inner_name,**row})
    counts=dict(collections.Counter(r["extension"] for r in all_rows))
    summary={"archive":str(args.archive),"outer_bytes":len(raw),"outer_sha256":sha256(raw),
        "outer_crc":"passed","inner_packages":packages,"inner_package_count":len(packages),
        "members":len(all_rows),"total_member_bytes":sum(r["size_bytes"] for r in all_rows),
        "extension_counts":counts,"baseline_exact_sha_matches":exact_matches,"parse_errors":0}
    (args.output_dir/"DDZ_commLib_Parse_Summary.json").write_text(json.dumps(summary,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    fields=["package","member_index","member","normalized_member","offset","size_bytes","extension","sha256","first16_hex","extracted_path"]
    with (args.output_dir/"DDZ_commLib_File_Index.csv").open("w",newline="",encoding="utf-8-sig") as f:
        w=csv.DictWriter(f,fieldnames=fields); w.writeheader(); w.writerows(all_rows)
    print(json.dumps({k:summary[k] for k in ["outer_bytes","outer_sha256","inner_package_count","members","total_member_bytes","extension_counts","baseline_exact_sha_matches","parse_errors"]},ensure_ascii=False,indent=2))
if __name__=="__main__": main()
