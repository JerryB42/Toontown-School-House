import os, re, subprocess
HERE = os.path.dirname(os.path.abspath(__file__))
BIN = r'C:\OtherProjects\ToonTownTesting\venv\Scripts'
subprocess.run([os.path.join(BIN, 'bam2egg.exe'), '-o', 'burnout.egg', 'burnout.bam'], cwd=HERE, check=True, capture_output=True)
p = os.path.join(HERE, 'burnout.egg')
t = re.sub(r'"[^"\r\n]*/maps/', '"maps/', open(p).read())
open(p, 'w', newline='\n').write(t)
print(re.findall(r'"([^"\n]*\.jpg)"', t))
r = subprocess.run([os.path.join(BIN, 'egg2bam.exe'), '-o', 'work/egg_roundtrip_test.bam', 'burnout.egg'], cwd=HERE, capture_output=True, text=True)
print('egg2bam exit', r.returncode, r.stderr[-300:])
