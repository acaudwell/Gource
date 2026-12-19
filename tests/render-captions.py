"""Run from Gource root. Supply path to an unmodified Gource executable."""
import hashlib
from concurrent.futures import ThreadPoolExecutor
import pathlib
import subprocess
import sys
import tempfile

def render(binary, events, single=False):
    with tempfile.TemporaryDirectory() as tmp:
        d = pathlib.Path(tmp)
        (d/'log').write_text('1600000000|neo|A|a\n1600000008|neo|M|a\n')
        (d/'captions').write_text(''.join(f'{1600000000+t}|{s}\n' for t,s in events))
        cmd = [binary,'-320x240','--log-format','custom','--seconds-per-day','86400',
               '--auto-skip-seconds','10','--hide','bloom,date,dirnames,files,filenames,mouse,progress,users,usernames,tree',
               '--caption-file',str(d/'captions'),'--caption-duration','2','-r','25',
               '--stop-at-time','7','-o',str(d/'frames')]
        if single:
            cmd.append('--single-slot-captions')
        subprocess.run(cmd+[str(d/'log')],check=True,timeout=240)
        frames=[]
        with (d/'frames').open('rb') as stream:
            while stream.readline()==b'P6\n':
                assert stream.readline().split()==[b'320',b'240',b'255']
                frame=stream.read(320*240*3)
                assert len(frame)==320*240*3
                frames.append(hashlib.sha256(frame).digest())
        print(binary,single,len(frames),flush=True)
        assert len(frames)>185
        return frames

events=[(1,'FIRST'),(2,'SECOND'),(2,'LAST'),(5,'FUTURE')]
with ThreadPoolExecutor(max_workers=4) as pool:
    runs = [pool.submit(render, sys.argv[1], events), pool.submit(render, './gource', events),
            pool.submit(render, './gource', events, True), pool.submit(render, sys.argv[1], events[2:])]
    original,default,single,reference=[job.result() for job in runs]
assert default == original
# The exporter can have a leading blank frame. Locate the transition
# independently in the baseline that starts with LAST.
blank = reference[0]
start = next(i for i, frame in enumerate(reference) if frame != blank)
assert 49 <= start <= 52
assert single[:start] == default[:start]
assert single[start:] == reference[start:]
assert single[35] != blank
assert single[65] != default[65] and single[65] != blank
assert single[110] == blank and single[140] != blank and single[185] == blank
print('PASS default parity, overlap, tie, expiry and future captions')
