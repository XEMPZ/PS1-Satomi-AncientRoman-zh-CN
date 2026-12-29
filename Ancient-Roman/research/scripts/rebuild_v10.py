"""Reproduce the Ancient Roman v10 (unified MuzaiPixelFix 7x11 menu, col<31) build in memory."""
from stage import stage
from disc import *
from audit_fbs import audit as audit_fbs
import argparse, re

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('run', help='new output subdirectory under each work/Dn, e.g. check_v10')
    parser.add_argument('--images', action='store_true', help='build isolated BIN/CUE/xdelta under work/Dn/<run>/')
    args = parser.parse_args()
    assert __debug__ and re.fullmatch('[a-zA-Z0-9_-]{1,40}', args.run)
    assert P.cwd().resolve() == P(__file__).resolve().parent
    for d in (1, 2):
        root = W / f'D{d}'
        assert not (root / args.run).exists(), '请选择未使用的轮次名'
        if not (root / 'recover.json').exists():
            recover(d)
        r = read(root / 'recover.json')
        assert r['source'] == audit(d)['source_BIN_sha256'] and r['r4'] == audit(d)['rebuilt_BIN_sha256']
        for k, v in r['hashes'].items():
            assert filehash(root / k) == v, k
    for d in (1, 2):
        root = W / f'D{d}'
        stage(d, args.run, menu_font='muzai', fresh_menu_carriers=True)
        res = audit_fbs(d, args.run, allow_legacy_u_wrap=False)
        assert res['all_clear'] and res['collisions']['mt_u_wrap'] == 0
        folder = root / args.run
        expected = read(P('delivery-v10') / f'D{d}.json')
        assert filehash(folder / 'stage.json') == expected['stage'], f'D{d} stage.json mismatch'
        digest, lbas = build(d, args.run, dry=True, isolated=True)
        assert digest == expected['output'] and len(lbas) == expected['sectors']
        dump(folder / 'recheck.json', dict(output=digest, stage=expected['stage'], sectors=len(lbas)))
        if args.images:
            build(d, args.run, isolated=True)
            assert read(folder / 'disc.json')['patch'] == expected['patch']
        print('Reproduced v10 D' + str(d), digest, flush=True)

if __name__ == '__main__':
    main()
