"""Apply one verified patch. No original image or existing output is modified."""
from pathlib import Path
import argparse,hashlib,json,subprocess,shutil,sys
def digest(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def check(condition,message):
    if not condition:raise SystemExit(message)
def apply(folder,d,source,verify):
    stem='Roman-CN-D'+str(d)
    meta=json.loads((folder/f'D{d}.json').read_text(encoding='utf8'))
    patch=folder/(stem+'.xdelta')
    cue=folder/(stem+'.cue')
    check(shutil.which('xdelta3'),'未找到 xdelta3，请先将其加入本次终端的 PATH')
    check(source.is_file() and source.stat().st_size==meta['size'] and digest(source)==meta['source'],'原盘不匹配，未写入任何文件')
    check(digest(patch)==meta['patch'] and digest(cue)==meta['cue'],'补丁或 CUE 校验失败')
    dest=folder/(stem+'.bin')
    if not verify and dest.exists():
        check(digest(dest)==meta['output'],'目标已存在且与期望不符，不覆盖')
        print('已有正确镜像',dest)
        return
    tmp=dest.with_suffix('.partial')
    handle=None if verify else tmp.open('xb')
    try:
        h=hashlib.sha256()
        with subprocess.Popen(['xdelta3','-d','-c','-s',source,patch],stdout=subprocess.PIPE) as proc:
            while block:=proc.stdout.read(4<<20):
                if handle:handle.write(block)
                h.update(block)
            check(proc.wait()==0 and h.hexdigest()==meta['output'],'回解失败或输出 SHA256 不匹配')
    finally:
        if handle:handle.close()
    if handle:
        check(digest(tmp)==meta['output'] and not dest.exists(),'落盘校验失败或目标已存在')
        tmp.rename(dest)
    print(f'D{d}',h.hexdigest(),'校验通过' if verify else str(cue))
if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('disc',type=int,choices=(1,2))
    p.add_argument('source',type=Path,help='原始 BIN 路径')
    p.add_argument('--verify',action='store_true',help='只流式验证，不写镜像')
    a=p.parse_args()
    apply(Path(__file__).resolve().parent,a.disc,a.source,a.verify)
