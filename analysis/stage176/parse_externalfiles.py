#!/usr/bin/env python3
"""Parse SerializedFile v22 ScriptReferences and ExternalFiles, mapping preload PPtrs.
Uses ../stage174/parse_device_unityfs.py; requires Python lz4.
"""
import argparse,csv,os,sys,struct,zipfile
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'stage174'))
from parse_device_unityfs import parse_unityfs,parse_serialized_file

def cstring(buf,pos):
    end=buf.index(b'\0',pos)
    return buf[pos:end].decode('utf-8','replace'),end+1

def object_table_end(raw,sf):
    p=cstring(raw,48)[1]+4+1+4
    for t in sf['types']:
        p+=4+1+2+(16 if t['class_id']==114 else 0)+16
    p+=4;p=(p+3)&~3
    for _ in sf['objects']:
        p=(p+3)&~3;p+=8+8+4+4
    return p

def parse_external_table(raw,sf):
    p=object_table_end(raw,sf);e=sf['endian']
    script_count=struct.unpack_from(e+'i',raw,p)[0];p+=4
    if script_count<0 or script_count>100000: raise ValueError('invalid ScriptReferences count')
    scripts=[]
    for _ in range(script_count):
        local_index=struct.unpack_from(e+'i',raw,p)[0];p+=4
        local_id=struct.unpack_from(e+'q',raw,p)[0];p+=8
        scripts.append((local_index,local_id))
    external_count=struct.unpack_from(e+'i',raw,p)[0];p+=4
    if external_count<0 or external_count>100000: raise ValueError('invalid ExternalFiles count')
    refs=[]
    for i in range(external_count):
        empty_len=struct.unpack_from(e+'i',raw,p)[0];p+=4
        p+=empty_len
        guid=raw[p:p+16].hex();p+=16
        type_byte=raw[p];p+=1
        path,p=cstring(raw,p)
        refs.append({'external_file_id':i+1,'empty_string_len':empty_len,'guid':guid,
                     'type_byte':type_byte,'external_path':path})
    return scripts,refs,p

def parse_assetbundle_preload(raw,sf):
    ab_types=[i for i,t in enumerate(sf['types']) if t['class_id']==142]
    ab_objs=[o for o in sf['objects'] if o[3] in ab_types]
    if len(ab_objs)!=1: raise ValueError(f'AssetBundle object count={len(ab_objs)}')
    _,start,size,_=ab_objs[0]
    obj=raw[sf['data_offset']+start:sf['data_offset']+start+size]
    name_len=struct.unpack_from(sf['endian']+'I',obj,0)[0]
    name=obj[4:4+name_len].decode('utf-8','replace')
    p=(4+name_len+3)&~3
    count=struct.unpack_from(sf['endian']+'i',obj,p)[0];p+=4
    refs=[]
    for _ in range(count):
        fid=struct.unpack_from(sf['endian']+'i',obj,p)[0];p+=4
        pid=struct.unpack_from(sf['endian']+'q',obj,p)[0];p+=8
        refs.append((fid,pid))
    return name,refs

def main():
    ap=argparse.ArgumentParser()
    ap.add_argument('input',help='ZIP containing .bundle files or directory')
    ap.add_argument('--output',default='stage176_output')
    a=ap.parse_args();out=Path(a.output);out.mkdir(parents=True,exist_ok=True)
    if zipfile.is_zipfile(a.input):
        with zipfile.ZipFile(a.input) as z:items=[(n,z.read(n)) for n in z.namelist() if n.lower().endswith('.bundle')]
    else:items=[(str(p),p.read_bytes()) for p in Path(a.input).rglob('*.bundle')]
    rows=[];summaries=[]
    for name,bundle in items:
        try:
            u=parse_unityfs(bundle)
            if len(u['directories'])!=1:raise ValueError('expected one CAB directory')
            off,size,flags,cab_name=u['directories'][0];raw=u['data'][off:off+size]
            sf=parse_serialized_file(raw)
            scripts,external,cursor=parse_external_table(raw,sf)
            m_name,preload=parse_assetbundle_preload(raw,sf)
            counts={}
            for fid,pid in preload:counts[fid]=counts.get(fid,0)+1
            bad=[fid for fid in counts if fid<0 or fid>len(external)]
            local_count=counts.get(0,0);external_ptrs=sum(v for k,v in counts.items() if k>0)
            for x in external:
                x.update({'bundle':os.path.basename(name),'cab_name':cab_name,'assetbundle_m_name':m_name,
                          'preload_ptr_count':counts.get(x['external_file_id'],0)})
                rows.append(x)
            summaries.append({'bundle':os.path.basename(name),'cab_name':cab_name,'assetbundle_m_name':m_name,
              'script_reference_count':len(scripts),'external_file_count':len(external),
              'preload_pointer_count':len(preload),'local_preload_pointer_count':local_count,
              'external_preload_pointer_count':external_ptrs,'invalid_external_file_ids':len(bad),
              'external_table_end_offset':cursor,'metadata_end_offset':48+sf['metadata_size']})
        except Exception as e:summaries.append({'bundle':os.path.basename(name),'error':str(e)})
    for filename,data in [('DDZ_Stage176_ExternalFile_Reference_Manifest.csv',rows),('DDZ_Stage176_ExternalFile_Summary.csv',summaries)]:
        fields=sorted({k for r in data for k in r})
        with (out/filename).open('w',newline='',encoding='utf-8-sig') as f:
            w=csv.DictWriter(f,fieldnames=fields);w.writeheader();w.writerows(data)
    ok=sum('error' not in r for r in summaries)
    print(f'Parsed ExternalFiles: {ok}/{len(summaries)} bundles; {len(rows)} external refs')
    if ok!=len(summaries) or any(int(r.get('invalid_external_file_ids',0)) for r in summaries):sys.exit(2)
if __name__=='__main__':main()
