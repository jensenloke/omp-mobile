"""Exercise candidate screenshot review against generated images in a disposable tree."""
import importlib.util
import json
import os
from pathlib import Path
import struct
import sys
import tempfile
import zlib


def check(ok, detail):
    if not ok:
        raise RuntimeError(detail)


def hello_png():
    # Sans-serif uppercase HELLO, rasterised at 4x for smooth curves.
    word = 'HELLO'
    def ink(letter, x, y):
        if letter == 'H':
            return x < 6 or x >= 28 or 20 <= y < 26
        if letter == 'E':
            return x < 6 or (x < 31 and (y < 6 or y >= 40)) or (x < 28 and 20 <= y < 26)
        if letter == 'L':
            return x < 6 or (x < 29 and y >= 40)
        dx, dy = x - 19, y - 23
        return (dx/19)**2 + (dy/23)**2 <= 1 < (dx/13)**2 + (dy/17)**2

    def chunk(tag, data):
        return struct.pack('>I', len(data)) + tag + data + struct.pack('>I', zlib.crc32(tag + data))

    width, height = 254, 106
    pixels = bytearray([255]) * (width * height)
    for letter, left in zip(word, (30, 73, 113, 149, 186)):
        for y in range(46):
            for x in range(38 if letter == 'O' else 34):
                hits = sum(ink(letter, x+(i+.5)/4, y+(j+.5)/4) for i in range(4) for j in range(4))
                pixels[(30+y)*width + left+x] = round(255 * (1 - hits/16))
    rows = b''.join(b'\0' + pixels[i:i+width] for i in range(0,len(pixels),width))
    header = struct.pack('>2I5B', width, height, 8, 0, 0, 0, 0)
    return (b'\x89PNG\r\n\x1a\n' + chunk(b'IHDR', header)
            + chunk(b'IDAT', zlib.compress(rows)) + chunk(b'IEND', b''))


def exercise(candidate, scratch):
    spec = importlib.util.spec_from_file_location('candidate_phone_review', candidate)
    api = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(api)
    root = scratch/'fake-root'
    folder = root/'Pictures/Screenshots'
    folder.mkdir(parents=True)
    api.ROOT = str(root)
    check(api.OCR == '/usr/bin/tesseract', 'Unexpected OCR program')
    text = b'{"op":"phone_review","query":"screen_text"}'
    meta = b'{"op":"phone_review","query":"screenshots"}'
    def rejected(payload):
        try:
            api.review(payload)
        except api.ReviewError as err:
            return str(err)
        raise RuntimeError('Invalid fixture accepted')
    image = hello_png()
    check(api.dimensions(image) == (254,106), 'Invalid synthetic PNG')
    # Target and link both belong to this test. No actual user image is involved.
    (scratch/'outside.png').write_bytes(image)
    (folder/'link.png').symlink_to(scratch/'outside.png')
    check(api.review(meta)['count'] == 0, 'Symlink included in inventory')
    check(rejected(text) == 'No screenshot found', 'Expected empty inventory')
    check(rejected(b'{"op":"phone_review","query":"screen_text","path":"test.png"}')
          == 'Invalid phone review request', 'Expected rejection of arbitrary path')
    picture = folder/'test.png'
    picture.write_bytes(b'Not an image\n')
    check(rejected(text) == 'Offline OCR requires a PNG or JPEG screenshot', 'Expected format rejection')
    picture.write_bytes(image)
    metadata = api.review(meta)
    check(metadata['count'] == 1 and metadata['bytes'] == len(image) and 'text' not in metadata,
          'Metadata did not match fixture')
    print(json.dumps(dict(synthetic=True, symlink_ignored=True, path_rejected=True,
                          invalid_image_rejected=True, metadata_only=True)), flush=True)
    check(os.access(api.OCR, os.X_OK), 'Debian /usr/bin/tesseract missing')
    result = api.review(text)
    check(result['ok'] and result['count'] == 1 and result['items'][0]['name'] == 'test.png',
          'Wrong OCR source')
    check(result['text'].strip() == 'HELLO', 'Unexpected OCR text from synthetic HELLO fixture')
    print(json.dumps(dict(synthetic=True, engine=api.OCR, expected='HELLO', exact_match=True)))


if __name__ == '__main__':
    os.umask(0o077)
    try:
        check(len(sys.argv) == 2, 'Provide an absolute candidate phone_review.py path')
        source = Path(sys.argv[1])
        check(source.is_absolute() and source.name == 'phone_review.py' and source.is_file(),
              'Candidate phone_review.py missing or not an absolute path')
        with tempfile.TemporaryDirectory(prefix='omp-synthetic-ocr-') as tmp:
            exercise(source, Path(tmp).resolve())
    except Exception as exc:
        print(json.dumps(dict(synthetic=True, failure=str(exc))), file=sys.stderr)
        sys.exit(1)
