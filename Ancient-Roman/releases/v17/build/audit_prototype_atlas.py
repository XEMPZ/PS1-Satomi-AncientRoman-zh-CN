"""Audit actual v16.1/v17-glyph EXE references and FBS texture index geometry."""
from pathlib import Path as P
import hashlib,sys,struct,json,collections,numpy as np,csv
from patch_magic_def import iso,readjson,readlabels,writejson
def tokinfo(t,atlas,mode):
    if t==65535:return {'status':'missing'}
    page,sel,rr,cc=t>>12,(t>>10)&3,(t>>5)&31,t&31
    if mode=='menu':
        w,h=8,12; x=(page-9)*256+cc*w; y=rr*h
        if page not in range(9,16) or x<0 or x+w>1792 or y+h>256:return {'status':'invalid_bounds','token':f'{t:04x}','page':page,'col':cc,'row':rr}
        if cc==31 or y+h>=256:return {'status':'uv_wrap','token':f'{t:04x}'}
        m=3 if sel==0 else 8 if sel==1 else 0
    else:
        w,h=16,16;cc&=15;rr&=15;x=(page-9)*256+cc*w;y=rr*h;m=1<<sel
        if page not in range(9,16) or x<0 or x+w>1792 or y+h>256:return {'status':'invalid_bounds','token':f'{t:04x}'}
    bits=(atlas[y:y+h,x:x+w]&m)>0
    return dict(status='ok' if bits.any() else 'empty',token=f'{t:04x}',page=page,selector=sel,row=rr,col=cc,nonzero=int(bits.sum()),mask_sha256=hashlib.sha256(bits.astype(np.uint8).tobytes()).hexdigest())
def alltokens(e,atlas,delta):
    mt=np.frombuffer(e,'<u2',0x169d,0x83970-delta)
    dt=np.frombuffer(e,'<u2',0x1733,0x866b4-delta)
    return mt,dt
def audit(d,src,refs,out):
    img=src/f'Roman-CN-D{d}.bin';delta=(d-1)*328;b=refs/f'D{d}'/'v13_status_labels_candidate6'
    glyphs=readjson(b/'glyphs.json'); menu=readjson(b/'menu.json')
    inv={int(v['code'],16):k for k,v in glyphs.items()}
    with img.open('rb') as f:
        idx,get=iso(f);exename=next(n for n in idx if n.startswith('SLPS_'));e=get(*idx[exename]);fbs=get(*idx['DATA0000/BASE.FBS'])
    packed=np.frombuffer(fbs,np.uint8,896*256,8).reshape(256,896);atlas=np.stack([packed&15,packed>>4],2).reshape(256,1792)
    mt,dt=alltokens(e,atlas,delta)
    labels=readlabels(e,d,glyphs)
    checks=[]
    for mode,table in [('menu',mt),('dialog',dt)]:
        for c,g in glyphs.items():
            cp=int(g['code'],16);v=g.get(mode)
            if not v:continue
            t=int(table[cp-0x8140]);r=tokinfo(t,atlas,mode)
            checks.append(dict(mode=mode,char=c,code=f'{cp:04x}',manifest_token=v['token'],match=t==int(v['token'],16),**r))
    # Parse actual menu data from known offsets up to null or allocated byte length, including two-byte spaces and ASCII format chars.
    refs_raw=[]; bad=[]
    for row in menu+[dict(offset=x['offset'],length=5,text=x['characters']) for x in labels]:
        raw=e[row['offset']:row['offset']+row['length']]
        i=0
        while i<len(raw) and raw[i]:
            if raw[i]<128:
                # Special %d etc are converted at runtime by 0x8003e44c; don't infer glyph ID from untranslated byte.
                i+=1;continue
            if i+1>=len(raw):break
            cp=int.from_bytes(raw[i:i+2],'big');i+=2
            if not 0x8140<=cp<0x8140+len(mt):
                bad.append(dict(source=row.get('source'),offset=row['offset'],text=row['text'],code=f'{cp:04x}',char=inv.get(cp,'?'),status='out_of_range'))
                continue
            t=int(mt[cp-0x8140]);r=tokinfo(t,atlas,'menu')
            obj=dict(source=row.get('source'),offset=row['offset'],text=row['text'],code=f'{cp:04x}',char=inv.get(cp,bytes.fromhex(f'{cp:04x}').decode('cp932','replace')),**r)
            refs_raw.append(obj)
            if r['status']!='ok' and cp not in (0x8140,0x818f):bad.append(obj)
    reserved=lambda cp:src.name=='prototype-help' and (0x8500<=cp<=0x857f or 0x85fe<=cp<=0x863f)
    assert not any(reserved(cp) for cp in inv)
    assert not any(reserved(int(x['code'],16)) for x in refs_raw)
    mtall=[(i+0x8140,tokinfo(int(t),atlas,'menu')) for i,t in enumerate(mt) if t!=65535 and not reserved(i+0x8140)]
    # Original palette has 1st/2nd pair on page D, generated codes should never wrap. Record absolute all-table.
    result=dict(disc=d,version=src.name,labels=labels,manifest_totals={f'{mode}_{st}':n for (mode,st),n in collections.Counter((x['mode'],x['status']) for x in checks).items()},manifest_nonmatches=[x for x in checks if not x['match']],manifest_nonok=[x for x in checks if x['status']!='ok'],total_table_tokens=len(mtall),all_mt_nonok=[dict(code=f'{cp:04x}',char=inv.get(cp,''),**x) for cp,x in mtall if x['status']!='ok'],menu_records=len(menu),menu_referenced_pairs=len(refs_raw),menu_bad=bad)
    result['excluded_reserved_MT_ranges']=['8500-857f','85fe-863f'] if src.name=='prototype-help' else []
    writejson(out/f'{src.name}-D{d}-atlas.json',result)
    print(src.name,d, 'known menu refs',len(refs_raw),'menu_bad',len(bad),'manifest_totals',result['manifest_totals'],'all table nonok',len(result['all_mt_nonok']),flush=True)
    for x in bad[:30]:print(x,flush=True)
    return result
if __name__=='__main__':
    out=P(__file__).parent
    refs=out.parents[2]/'Roman'/'work'
    print('refs',refs)
    for src in map(P,sys.argv[1:]):
        for d in (1,2):audit(d,src,refs,out)
