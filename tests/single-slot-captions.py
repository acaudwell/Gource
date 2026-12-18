"""Run with: xvfb-run -a python3 tests/single-slot-captions.py ./gource"""
import hashlib
import pathlib
import subprocess
import sys
import tempfile


def render(captions, *options):
    caption_file.write_text(''.join(f'{start + offset}|{text}\n'
                                    for offset, text in captions))
    subprocess.run([binary, '-320x240', '--log-format', 'custom',
                    '--hide', 'bloom,date,dirnames,files,filenames,mouse,progress,root,tree,users,usernames',
                    '--disable-auto-skip', '--seconds-per-day', '1',
                    '--caption-duration', '1', '--caption-file', caption_file,
                    '--stop-at-time', '3', '-r', '25', '-o', output,
                    *options, log], check=True, timeout=90)
    frames = []
    with output.open('rb') as stream:
        while stream.readline() == b'P6\n':
            width, height, scale = map(int, stream.readline().split())
            assert scale == 255
            pixels = stream.read(width * height * 3)
            assert len(pixels) == width * height * 3
            frames.append(hashlib.sha256(pixels).digest())
    assert len(frames) >= 70
    return frames[:70]


binary = sys.argv[1]
start = 1609459200
with tempfile.TemporaryDirectory() as directory:
    root = pathlib.Path(directory)
    caption_file = root / 'captions.txt'
    output = root / 'frames.ppm'
    log = root / 'commits.log'
    log.write_text(f'{start}|A|A|/one\n{start + 345600}|B|A|/two\n')
    first = [(0, 'First')]
    # These three events fall in the same frame, including a timestamp tie.
    burst = [(50000, 'Skipped'), (50001, 'Also skipped'), (50001, 'Winner')]
    later = [(177000, 'Later')]
    events = first + burst + later
    flag = '--single-slot-captions'
    slot = render(events, flag)
    stacked = render(events)
    first_only = render(first)
    newest_only = render(burst[-1:] + later)
    blank = render([])
    assert slot[:12] == first_only[:12] and slot[8] != blank[8]
    assert slot[16:] == newest_only[16:]
    assert slot[20] != blank[20] and slot[20] != stacked[20]
    assert slot[45] == blank[45] and slot[60] != blank[60]
    print('PASS: replacement, same-frame tie, default stacking, expiry and future caption')
