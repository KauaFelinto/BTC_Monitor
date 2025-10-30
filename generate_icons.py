from PIL import Image
from pathlib import Path

BASE = Path(__file__).resolve().parent
STATIC = BASE / 'static'
SOURCE = STATIC / 'bitcoin.png'

SIZES = {
    'btc-16.png': (16, 16),
    'btc-32.png': (32, 32),
    'btc-180.png': (180, 180),
    'btc-192.png': (192, 192),
    'btc-512.png': (512, 512),
}


def main():
    if not SOURCE.exists():
        print(f'Source image not found: {SOURCE}')
        return 1

    img = Image.open(SOURCE).convert('RGBA')

    for name, size in SIZES.items():
        out = STATIC / name
        resized = img.resize(size, Image.LANCZOS)
        resized.save(out, format='PNG')
        print(f'Wrote {out} ({size[0]}x{size[1]})')

    # Also write a fallback btc.png (copy of a large variant if not present)
    fallback = STATIC / 'btc.png'
    if not fallback.exists():
        large = STATIC / 'btc-512.png'
        if large.exists():
            large.replace(fallback)
            print(f'Created fallback {fallback}')

    return 0


if __name__ == '__main__':
    raise SystemExit(main())
