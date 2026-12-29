from recover import W, read, dump
import argparse
from pathlib import Path
import numpy as np
from PIL import Image

def atlas_masks(fbs, glyphs, phrase, kind='menu'):
    packed = np.frombuffer(fbs, dtype=np.uint8, offset=8, count=896 * 256).reshape(256, 896)
    atlas = np.stack([packed & 15, packed >> 4], 2).reshape(256, -1)
    masks = []
    for char in phrase:
        row = glyphs[char][kind]
        if row['source'] == 'jp':
            token = int(row['token'], 16)
            page = token >> 12
            bit = token >> 10 & 3
            if kind == 'menu':
                x = (page - 9) * 256 + (token & 31) * 8
                y = (token >> 5 & 31) * 12
            else:
                x = (page - 9) * 256 + (token & 15) * 16
                y = (token >> 5 & 15) * 16
        else:
            x, y, bit = row['x'], row['y'], row['bit']
        height, width = (12, 8) if kind == 'menu' else (13, 13)
        masks.append((atlas[y:y + height, x:x + width] >> bit & 1).astype(np.uint8))
    spacing = 0 if kind == 'menu' else 1
    parts = []
    for index, mask in enumerate(masks):
        if index and spacing:
            parts.append(np.zeros((mask.shape[0], spacing), dtype=np.uint8))
        parts.append(mask)
    return np.concatenate(parts, axis=1)

def find_phrase(binary, target):
    windows = np.lib.stride_tricks.sliding_window_view(binary, target.shape)
    return [(int(x), int(y)) for y, x in zip(*np.where((windows == target).all(axis=(2, 3))))]

def scan(directory, disc, version, phrases, kind='menu', thresholds=(100, 160, 220)):
    root = W / f'D{disc}'
    glyphs = read(root / version / 'glyphs.json')
    fbs = (root / version / 'files/DATA0000/BASE.FBS').read_bytes()
    phrase_masks = {phrase: atlas_masks(fbs, glyphs, phrase, kind) for phrase in phrases}
    results = []
    for image in sorted(Path(directory).glob('*.png')):
        frame = int(image.stem) if image.stem.isdigit() else None
        luminance = np.asarray(Image.open(image).convert('L'))
        hits = []
        for threshold in thresholds:
            binary = luminance > threshold
            for phrase, target in phrase_masks.items():
                for x, y in find_phrase(binary, target):
                    hits.append(dict(phrase=phrase, x=x, y=y, threshold=threshold))
        if hits:
            results.append(dict(frame=frame, image=image.name, hits=hits))
    return results

if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('disc', type=int)
    parser.add_argument('version')
    parser.add_argument('directory')
    parser.add_argument('phrases', nargs='+')
    parser.add_argument('--kind', choices=('menu', 'dialog'), default='menu')
    args = parser.parse_args()
    assert args.disc in (1, 2)
    results = scan(args.directory, args.disc, args.version, args.phrases, args.kind)
    output = Path(args.directory) / 'text-detection.json'
    dump(output, results)
    print(len(results), output)
    for result in results[:40]:
        print(result['frame'], result['hits'])
