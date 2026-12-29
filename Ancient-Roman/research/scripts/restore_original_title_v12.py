"""Title-only isolated repair from the verified v10, no experimental STR/FBS changes."""
from disc import *
import shutil
VER='v12_title_only'
for d in (1,2):
    root=W/f'D{d}'
    old=root/'v10'
    out=root/VER
    assert not out.exists()
    a=read(old/'stage.json')
    out.mkdir()
    for k,h in a['files'].items():
        src=old/'files'/k
        assert filehash(src)==h
        if k in ('C05/TITLE.TIM','C05/ROGO.TIM'):
            src=root/'jp'/k
            assert src.stat().st_size==(old/'files'/k).stat().st_size
        dst=out/'files'/k
        dst.parent.mkdir(parents=True,exist_ok=True)
        shutil.copyfile(src,dst)
        a['files'][k]=filehash(dst)
    for name,h in a.get('tables',{}).items():
        src=old/name
        assert filehash(src)==h
        shutil.copyfile(src,out/name)
    dump(out/'stage.json',a)
    build(d,VER,isolated=True)
    for k,h in a['files'].items():
        if k in ('C05/TITLE.TIM','C05/ROGO.TIM'):
            assert h==filehash(root/'jp'/k)
        else:
            assert h==filehash(old/'files'/k)
    print('Restored original title resources only, D'+str(d),flush=True)
