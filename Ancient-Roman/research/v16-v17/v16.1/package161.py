from revision import *
zipname=P('Roman-CN-v16.1-patches.zip')
with zipfile.ZipFile(zipname,'x',compression=zipfile.ZIP_DEFLATED,compresslevel=3) as z:
    for p in sorted(TARGET.iterdir()):
        if p.suffix in ['.json','.xdelta','.cue','.m3u','.py','.txt']:z.write(p,p.name)
    z.write('PATCH_README.txt','README.txt')
test=LOG/'roundtrip'
test.mkdir(exist_ok=False)
with zipfile.ZipFile(zipname) as z:
    assert z.testzip() is None and all('/' not in n and '\\' not in n and not n.endswith('.bin') for n in z.namelist())
    z.extractall(test)
for d in (1,2):
    subprocess.run([sys.executable,test/'apply_patch.py',str(d),ORIG[d]],check=True)
    b=test/f'Roman-CN-D{d}.bin'
    with b.open('rb') as f,(TARGET/b.name).open('rb') as g:
        while data:=f.read(4<<20):assert data==g.read(len(data))
        assert not g.read(1)
    print('same bytes:',b.name,filehash(b))
for line in (test/'SHA256SUMS.txt').read_text().splitlines():
    h,name=line.split('  ')
    assert filehash(test/name)==h
P(str(zipname)+'.sha256').write_text(f'{filehash(zipname)}  {zipname}\n')
