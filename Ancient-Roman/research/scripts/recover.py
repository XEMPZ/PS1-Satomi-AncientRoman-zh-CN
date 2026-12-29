from pathlib import Path as P
import csv, json, hashlib, struct, subprocess, sys
H=P('handoff/project/roman')
W=P('work')
def sha(b):return hashlib.sha256(b).hexdigest()
def filehash(p):
    with open(p,'rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def dump(path,data):
    path.parent.mkdir(exist_ok=True,parents=True)
    path.write_text(json.dumps(data,ensure_ascii=False,indent=1),encoding='utf8')
def read(p):return json.loads(p.read_text(encoding='utf8'))
def audit(d):return read(H/f'patches/D{d}-build-audit.json')
def original(d):
    stem=P(audit(d)['source_BIN']).stem
    return P('../..')/stem/(stem+'.bin')
def iso(f):
    def get(l,n):
        f.seek(l*2352)
        return b''.join(f.read(2352)[24:2072] for _ in range((n+2047)//2048))[:n]
    pvd=get(16,2048)
    assert pvd[1:6]==b'CD001'
    files={}
    def walk(r,path):
        l,n=struct.unpack_from('<I4xI',r,2)
        if not r[25]&2:
            files[path]=[l,n]
            return
        b=get(l,n)
        i=0
        while i<n:
            if b[i]==0:
                i=(i//2048+1)*2048
                continue
            rec=b[i:i+b[i]]
            i+=len(rec)
            if rec[33]<2:continue
            name=rec[33:33+rec[32]].decode().split(';')[0]
            assert '/' not in name and chr(92) not in name and '..' not in name
            walk(rec,(path+'/' if path else '')+name)
    walk(pvd[156:190],'')
    return files,get
def rows(p):
    with p.open(encoding='utf-8-sig',newline='') as f:return list(csv.DictReader(f))
def decode(b):
    aliases={bytes.fromhex(r['pua_code']):r['char'] for r in manifest}
    return ''.join(aliases.get(c.encode('cp932',errors='replace'),c) for c in b.decode('cp932',errors='replace'))
manifest=rows(H/'font-expansion/glyph_manifest_expanded.csv')
def recover(d):
    a=audit(d)
    root=W/f'D{d}'
    orig=original(d)
    assert filehash(orig)==a['source_BIN_sha256']
    with orig.open('rb') as f:
        files,get=iso(f)
        dump(root/'iso.json',files)
        wanted={k:files[k] for k in a['tree_audit']['allowed_modified_paths'] if k!='CODE.DAT'}
        for k in list(files):
            if k.endswith(('C000.DAT','SYSTEM.DAT','SYSTEM.CNF')):wanted[k]=files[k]
        print(d,len(files),wanted,flush=True)
        for k,(l,n) in wanted.items():
            out=root/'jp'/k
            out.parent.mkdir(parents=True,exist_ok=True)
            out.write_bytes(get(l,n))
    patch=H/f'patches/ancient-roman-cn-d{d}.xdelta'
    assert filehash(patch)==a['patch_sha256']
    proc=subprocess.Popen(['xdelta3','-d','-c','-s',orig,patch],stdout=subprocess.PIPE)
    h=hashlib.sha256()
    pos=0
    def take(n):
        nonlocal pos
        b=proc.stdout.read(n)
        assert len(b)==n
        h.update(b)
        pos+=n
        return b
    for k,(l,n) in sorted(wanted.items(),key=lambda i:i[1]):
        while pos<l*2352:take(min(2**22,l*2352-pos))
        assert pos==l*2352
        b=take((n+2047)//2048*2352)
        old=b''.join(b[i+24:i+2072] for i in range(0,len(b),2352))[:n]
        out=root/'r4'/k
        out.parent.mkdir(parents=True,exist_ok=True)
        out.write_bytes(old)
    while pos<a['rebuilt_BIN_size']:take(min(2**22,a['rebuilt_BIN_size']-pos))
    assert proc.wait()==0 and h.hexdigest()==a['rebuilt_BIN_sha256']
    for rec in a['tree_audit']['DAT_files']:
        for src,key in [('jp','source_sha256'),('r4','sha256')]:
            assert filehash(root/src/'S00'/rec['file'])==rec[key]
    strings=[]
    key=None
    for r in rows(H/'static-text-stage/text-pointer-audit.csv'):
        if r['disc']!=f'D{d}':continue
        name=r['po_file'].split('_')[-1].split('.')[0]+'.DAT'
        if key!=name:
            key=name
            jp,cn=[(root/s/'S00'/name).read_bytes() for s in ('jp','r4')]
        start=int(r['chunk'][:4])*280576
        p=start+int(r['pointer_field_offset'])
        t=start+int(r['target_absolute_offset'])
        n=int(r['encoded_length'])
        assert p==int(r['po_offset'],16) and cn[t+n]==0
        assert int.from_bytes(cn[p:p+2],'little')+start+int(r['evfh_start'])==t
        strings.append(dict(file=name,field=p,target=t,original=jp[p:jp.index(0,p)].hex(),raw=cn[t:t+n].hex(),zh=decode(cn[t:t+n])))
    assert len(strings)==[0,5411,5212][d]
    dump(root/'text.json',strings)
    dump(root/'recover.json',dict(source=a['source_BIN_sha256'],patch=a['patch_sha256'],r4=h.hexdigest(),files=len(files),strings=len(strings),hashes={str(p.relative_to(root)):filehash(p) for p in sorted(root.rglob('*')) if p.is_file() and (p.relative_to(root).parts[0] in ('jp','r4','text.json','iso.json'))}))
    print('verified',d,len(strings),strings[:3],flush=True)
    with open('PROGRESS.md','a',encoding='utf8') as f:f.write(f'\n- python recover.py {d} 完成 D{d} 原盘索引 {len(files)} 项，流式旧版 SHA-256 {h.hexdigest()}，逐文件核对 S00，指针和终止符验证 {len(strings)} 条。见 work/D{d}/recover.json、text.json。\n')
if __name__=='__main__':
    for d in sys.argv[1:]:recover(int(d))

