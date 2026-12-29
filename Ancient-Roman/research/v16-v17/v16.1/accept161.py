from revision import *
Q=P('qa16.1')
def verify_qa():
    results={}
    for mode in ('cinema','play','d1reload','d2reload','d2new'):
        p=Q/mode
        base=P('qa')/mode
        d=2 if mode.startswith('d2') else 1
        meta=read(p/'av.json');assert meta['start']==0 and meta['state']=='None'
        img=TARGET/f'Roman-CN-D{d}.bin'
        assert P(meta['source'])==img.with_suffix('.cue')
        pcm=(p/'pcm.sha256').read_text()
        changes=[];compared=0
        if base.exists():
            assert (base/'pcm.sha256').read_text()==pcm
            for shot in base.glob('*.png'):
                compared+=1
                if shot.read_bytes()!=(p/shot.name).read_bytes():changes.append(shot.name)
            assert sorted(changes)==(['07201_cinema.png','12401_cinema.png'] if mode=='cinema' else [])
        with img.open('rb') as f:
            idx,get=iso(f)
            fb=np.frombuffer(get(*idx['DATA0000/BASE.FBS']),'u1',896*256,8).reshape(256,896)
            for capture in p.glob('*.vram'):
                assert np.array_equal(fb[:,:640],np.frombuffer(capture.read_bytes(),'u1').reshape(256,896)[:,:640])
        card=p/'card/pcsx-card1.mcd'
        if mode in ('play','d1reload','d2reload'):
            assert card.stat().st_size==131072 and card.read_bytes()[138:157]==b'BISLPS-01108SAVEDATA'[:19]
            assert card.read_bytes()==(Q/'play/card/pcsx-card1.mcd').read_bytes()
        results[mode]=dict(end=meta['end'],pcm=pcm,compared=compared,changed=changes,card=filehash(card),vram=[x.name for x in p.glob('*.vram')])
    dump(LOG/'qa.json',results)
    print(results)
def verify_text(d,img):
    g=read(P(f'audit/D{d}/glyphs.json'))
    codes={bytes.fromhex(v['code']):c for c,v in g.items()};codes[b'\x81\x8f']='\n'
    assert len(codes)==len(g)+1
    b=src(d).parent;table=read(b/'strings.json')
    fixed={(x['file'],int(x['offset'],16)):x['text'] for x in read(P(f'audit/D{d}/edits.json'))}
    fixed.update({(x['file'],x['offset']):x['new'] for x in read(LOG/f'D{d}/edits.json')})
    with img.open('rb') as f:
        idx,get=iso(f);cache={}
        for r in table:
            file='S00/'+r['file'];p=r['new']
            if file not in cache:cache[file]=get(*idx[file])
            raw=cache[file];ptr=r['field']
            assert (ptr if raw[ptr]<248 else ptr+(raw[ptr+1]&127)+((raw[ptr+2]&127)<<7))==p
            assert raw.index(0,ptr)-ptr==len(r['original'])//2
            text=''.join(codes[raw[i:i+2]] for i in range(p,raw.index(0,p),2))
            assert text.rstrip('\u3000')==fixed.get((file,p),r['text']).rstrip('\u3000')
            assert not re.search('[ぁ-ヺa-zA-Z�]|强壮男子|场景对白|内容内容',text)
        exe=next((b/'files').glob('SLPS*')).name
        raw=get(*idx[exe])
        ref=bytearray((b/'files'/exe).read_bytes())
        for file,p,old,new,a,z in updates(d):
            if file==exe:ref[p:p+len(old)]=new.ljust(len(old),b'\0')
        assert raw==ref
        assert readback_hash(img,'DATA0000/BASE.FBS')==readback_hash(OUT/img.name,'DATA0000/BASE.FBS')
        same=[key for key in idx if key.endswith(('TITLE.TIM','ROGO.TIM','OVER.TIM','FIN.TIM'))]
        for key in same:assert sha(get(*idx[key]))==readback_hash(src(d),key)
        dump(LOG/f'D{d}/text.json',dict(dialogue=len(table),glyphs=len(g),v13_title_identical=same,exe_except_item_identical=True,v15_fb_identical=True))
def check_movies():
    changes={r[0]:r for r in read(FIX/'table.json')}
    for d in (1,2):
        img=TARGET/f'Roman-CN-D{d}.bin'
        verify_text(d,img)
        manifest=[]
        for key,_ in assets(d):
            frames=index(img,key);srcframes=index(ORIG[d],key)
            for row in read(E/'table.json'):
                fid,cd,name,n,cap,text=changes.get(row[0],row)
                if cd!=d or key!=name:continue
                folder=FIX if fid in changes else E
                data=(folder/f'{fid}.bs').read_bytes()
                seq=frames[n];head=seq[0][1]
                assert struct.unpack_from('<I',head,36)[0]==len(data)
                assert b''.join(s[56:2072] for l,s in seq)==data.ljust(cap,b'\0')
                assert head[44:52]==data[:8]
                decoded=folder/f'decoded{fid}.png'
                assert decoded.exists() and Image.open(decoded).size==(320,240)
                lbas=[l for l,s in seq]
                assert lbas==[l for l,s in srcframes[n]]
                manifest.append([key,n,lbas[0],lbas[-1],cap,struct.unpack_from('<I',srcframes[n][0][1],36)[0],len(data),int.from_bytes(data[:2],'little'),data[4],text,sha(data),' '.join(map(str,lbas))])
        assert len(manifest)==(1361 if d==1 else 1713)
        with open(LOG/f'D{d}/frames.csv','w',encoding='utf-8-sig',newline='') as f:
            csv.writer(f).writerows([['name','frame','first','last','capacity','original','used','half32','q','text','sha256','lbas']]+manifest)
def mosaic(path,rows,cols):
    im=Image.new('RGB',(cols*326,266*((len(rows)+cols-1)//cols)),(19,23,31))
    for i,(img,desc) in enumerate(rows):
        x=i%cols*326+3;y=i//cols*266+3
        im.paste(Image.open(img),(x,y));ImageDraw.Draw(im).text((x+4,y+244),desc,fill='white')
    im.save(LOG/path)
def sheets():
    rows=[]
    for tag,mode,frame in [('v15','cinema','07201'),('v16.1','cinema','07201'),('v15','cinema','12401'),('v16.1','cinema','12401'),('v13','base','03151'),('v16.1','play','03151'),('v13','base','03566'),('v16.1','play','03566')]:
        path=next(((Q if tag=='v16.1' else P('qa'))/mode).glob(frame+'*.png'))
        rows.append((path,f'{tag}    {mode}    {frame}'))
    mosaic('before-after.png',rows,2)
    rows=[]
    for mode,fs in [('cinema','00851 01121 02001 02641 03681 07201 09601 12401 14711'),('play','19021 21591 34513 34751 35481 37561 39721 42721 45430'),('d1reload','02400 03148'),('d2reload','01200 02400 03148'),('d2new','01972')]:
        for frame in fs.split():
            path=next((Q/mode).glob(frame+'*.png'))
            rows.append((path,f'v16.1    {mode}    {path.stem}'))
    mosaic('runtime.png',rows,3)
if __name__=='__main__':
    verify_qa();check_movies();sheets()
