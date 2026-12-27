#!/usr/bin/env python3
"""Extract the verified WXAPKG variant used by the DDZ WeChat mini-program."""
from __future__ import annotations
import argparse, csv, hashlib, json
from pathlib import Path, PurePosixPath

def parse_package(data: bytes, package_name: str = "<memory>") -> list[dict]:
    if len(data) < 18 or data[0] != 0xBE or data[13] != 0xED:
        raise ValueError(f"{package_name}: invalid WXAPKG header markers")
    index_len = int.from_bytes(data[5:9], "big")
    body_len = int.from_bytes(data[9:13], "big")
    count = int.from_bytes(data[14:18], "big")
    pos, entries, names, ranges = 18, [], set(), []
    for i in range(count):
        if pos + 4 > len(data): raise ValueError(f"{package_name}: truncated name length at {i}")
        n = int.from_bytes(data[pos:pos+4], "big"); pos += 4
        if not n or pos + n + 8 > len(data): raise ValueError(f"{package_name}: invalid name length at {i}")
        name = data[pos:pos+n].decode("utf-8"); pos += n
        normalized = name.lstrip("/")
        p = PurePosixPath(normalized)
        if not normalized or p.is_absolute() or ".." in p.parts or "\\" in name: raise ValueError(f"{package_name}: unsafe member path {name!r}")
        if normalized in names: raise ValueError(f"{package_name}: duplicate member {name!r}")
        names.add(normalized)
        offset = int.from_bytes(data[pos:pos+4], "big"); size = int.from_bytes(data[pos+4:pos+8], "big"); pos += 8
        if offset < pos or offset + size > len(data): raise ValueError(f"{package_name}: invalid bounds for {name}")
        ranges.append((offset, offset+size, name)); entries.append({"member":name,"offset":offset,"size":size})
    if pos - 14 != index_len: raise ValueError(f"{package_name}: index length mismatch {pos-14} != {index_len}")
    if sum(e["size"] for e in entries) != body_len: raise ValueError(f"{package_name}: body length mismatch")
    ranges.sort()
    for a,b in zip(ranges,ranges[1:]):
        if a[1] > b[0]: raise ValueError(f"{package_name}: overlapping data ranges {a[2]} and {b[2]}")
    return entries

def extract(package: Path, output: Path) -> list[dict]:
    data=package.read_bytes(); entries=parse_package(data,package.name); result=[]
    for e in entries:
        rel=PurePosixPath(e["member"].lstrip("/")); target=output/package.stem/Path(*rel.parts)
        target.parent.mkdir(parents=True,exist_ok=True); payload=data[e["offset"]:e["offset"]+e["size"]]; target.write_bytes(payload)
        result.append({**e,"package":package.name,"sha256":hashlib.sha256(payload).hexdigest(),"output":target.as_posix()})
    return result

def main():
    ap=argparse.ArgumentParser(); ap.add_argument("package_dir",type=Path); ap.add_argument("output_dir",type=Path); ap.add_argument("--manifest",type=Path)
    a=ap.parse_args(); packages=sorted(a.package_dir.glob("*.wxapkg")); entries=[]; errors=[]
    for p in packages:
        try: entries.extend(extract(p,a.output_dir))
        except Exception as ex: errors.append({"package":p.name,"error":str(ex)})
    result={"packages":len(packages),"members":len(entries),"errors":errors,"entries":entries}
    if a.manifest:
        a.manifest.parent.mkdir(parents=True,exist_ok=True); a.manifest.write_text(json.dumps(result,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    print(json.dumps({k:result[k] for k in ("packages","members","errors")},ensure_ascii=False))
    if errors: raise SystemExit(1)
if __name__=="__main__": main()