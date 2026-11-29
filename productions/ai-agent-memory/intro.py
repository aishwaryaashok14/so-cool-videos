from pathlib import Path
import numpy as np, soundfile as sf, json
from kokoro_onnx import Kokoro
d=Path(__file__).parent; base=Path.home()/'.cache/hyperframes/tts'
m=Kokoro(str(base/'models/kokoro-v1.0.onnx'),str(base/'voices/voices-v1.0.bin'))
line='How did your agent remember that you like short updates?'
w,sr=m.create(line,voice='af_heart',speed=.85,lang='en-us')
ind=np.flatnonzero(np.abs(w)>.004);w=w[max(0,ind[0]-400):min(len(w),ind[-1]+1500)]
full,fs=sf.read(d/'vo.wav',dtype='float32')
rows=json.loads((d/'segments.json').read_text());s=round(rows[0]['start']*fs);end=round(rows[1]['start']*fs)
assert len(w)<end-s and fs==sr
full[s:end]=0;full[s:s+len(w)]=w
sf.write(d/'vo.wav',full,fs)
rows[0]['end']=(s+len(w))/sr;rows[0]['text']=line
(d/'segments.json').write_text(json.dumps(rows));print(rows[0])
