"""Run from the Roman project root. Dry runs reconstruct every changed sector in memory."""
from stage import stage
from disc import *
from audit_fbs import audit as audit_fbs
import argparse,re
def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('run',help='new output subdirectory under each work/Dn, e.g. test07')
    parser.add_argument('--images',action='store_true',help='refresh the two verified working images and create fresh patches')
    args=parser.parse_args()
    assert __debug__ and re.fullmatch('[a-zA-Z0-9_-]{1,40}',args.run)
    assert P.cwd().resolve()==P(__file__).resolve().parent
    for d in [1,2]:
        root=W/f'D{d}'
        assert not (root/args.run).exists(),'请选择未使用的轮次名'
        if not (root/'recover.json').exists():recover(d)
        r=read(root/'recover.json')
        assert r['source']==audit(d)['source_BIN_sha256'] and r['r4']==audit(d)['rebuilt_BIN_sha256']
        for k,v in r['hashes'].items():assert filehash(root/k)==v,k
    for d in [1,2]:
        root=W/f'D{d}'
        stage(d,args.run)
        assert audit_fbs(d,args.run,allow_legacy_u_wrap=True)['all_clear']
        folder=root/args.run
        expected=read(P('delivery')/f'D{d}.json')
        assert filehash(folder/'stage.json')==expected['stage'],'stage.json 与 v06 不同'
        digest,lbas=build(d,args.run,dry=True)
        assert digest==expected['output'] and len(lbas)==expected['sectors']
        dump(folder/'recheck.json',dict(output=digest,stage=expected['stage'],sectors=len(lbas)))
        if args.images:
            build(d,args.run)
            assert read(folder/'disc.json')['patch']==expected['patch']
        print('Reproduced',d,digest,flush=True)
if __name__=='__main__':main()
