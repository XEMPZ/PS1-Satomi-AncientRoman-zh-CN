from build import *
def validate_str():
    D=P('audit/str');D.mkdir(exist_ok=True)
    old,o=scan(ORIG[1])
    new,a=scan(OUT/'Roman-CN-D1.bin')
    assert a==o
    jobs=[]
    with open(D/'frames.csv','w',newline='') as f:
        w=csv.writer(f)
        w.writerow(['header_frame','pts_seconds_2x','first_lba','last_lba','video_lbas','bytes_capacity','original_bytes','new_bytes','original_q','new_q','original_MDEC_half32','new_MDEC_half32','changed'])
        for i,seq in new.items():
            for (lba,sector),(l,orig) in zip(seq,old[i],strict=True):
                assert lba==l and sector[:36]==orig[:36] and sector[40:44]==orig[40:44] and sector[50:56]==orig[50:56]
                assert disc.fix(bytearray(sector))==sector
            def header(s):
                size,half,q=struct.unpack_from('<I4xH2xH',s,36)
                return size,q,half
            size,q,h=header(seq[0][1])
            osize,oq,oh=header(old[i][0][1])
            changed=seq!=old[i]
            assert changed==(42<=i<=583)
            data=b''.join(s[56:2072] for _,s in seq)
            if changed:
                bs=P(f'encoded/{i}.bs').read_bytes()
                assert data==bs.ljust(len(data),b'\0')
            (D/f'{i}.bs').write_bytes(data[:size])
            jobs.append(f'{i} {len(data)}\n')
            w.writerow([i,round((i-1)*1001/15000,6),seq[0][0],seq[-1][0],' '.join(str(l) for l,_ in seq),len(data),osize,size,oq,q,oh,h,changed])
    (D/'jobs.txt').write_text(''.join(jobs))
    dump(D/'xa.json',dict(lbas=list(a),all_equal=a==o,sha256=sha(b''.join(a.values()))))
    codec(D)
def patch(d,target=OUT,report=P('audit')):
    tag=f'Roman-CN-D{d}'
    source=ORIG[d]
    path=target/(tag+'.bin')
    old=read(src(d).parent/'disc.json')
    assert filehash(source)==old['source']
    modified=[];xa=0
    with source.open('rb') as org,path.open('rb') as img:
        assert iso(org)[0]==iso(img)[0]
        org.seek(0);img.seek(0)
        for i in range(old['size']//2352):
            a=org.read(2352);b=img.read(2352)
            assert len(b)==2352 and a[:24]==b[:24]
            if a[18]&4:
                xa+=1
                assert a==b
            if a!=b:
                assert not a[18]&32 and b==disc.fix(bytearray(b))
                modified.append(i)
        assert not img.read(1) and not org.read(1)
    dump(report/f'D{d}/diff-original.json',dict(xa_identical=xa,lbas=modified))
    dest=path.with_suffix('.xdelta')
    if not dest.exists():subprocess.run(['xdelta3','-e','-9','-A','-s',source,path,dest],check=True)
    info=dict(version=target.name,disc=d,source=old['source'],output=filehash(path),size=old['size'],patch=filehash(dest),cue=filehash(path.with_suffix('.cue')),sectors=len(modified),xa_identical=xa)
    dump(target/f'D{d}.json',info)
    subprocess.run([sys.executable,target/'apply_patch.py',str(d),source,'--verify'],check=True)
    print(info,flush=True)
if __name__=='__main__':
    validate_str()
    shutil.copyfile(P('../../PUBLIC_RELEASE_COMBINED_20261229/PS1-Satomi-AncientRoman-zh-CN/Ancient-Roman/apply_patch.py'),OUT/'apply_patch.py')
    for d in (1,2):patch(d)
    (OUT/'SHA256SUMS.txt').write_text(''.join(f'{filehash(p)}  {p.name}\n' for p in sorted(OUT.iterdir()) if p.is_file() and p.name!='SHA256SUMS.txt'))
