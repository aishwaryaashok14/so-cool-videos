from pathlib import Path
import json, torch, whisper, numpy as np, re
from whisper.timing import find_alignment
from whisper.tokenizer import get_tokenizer
d=Path(__file__).parent
torch.set_num_threads(4)
m=whisper.load_model(str(Path.home()/'.cache/whisper/base.pt'),device='cpu')
tok=get_tokenizer(m.is_multilingual,num_languages=m.num_languages,language='en',task='transcribe')
a=whisper.load_audio(str(d/'vo.wav'))
segs=json.loads((d/'segments.json').read_text())
words=[]
for i,s in enumerate(segs):
 line=s['text'].replace('“','').replace('”','')
 clip=a[round(s['start']*16000):round(s['end']*16000)]
 mel=whisper.log_mel_spectrogram(whisper.pad_or_trim(clip),n_mels=m.dims.n_mels)
 ts=find_alignment(m,tok,tok.encode(' '+line),mel,len(clip)//160)
 # Preserve original spelling and punctuation. Aggregate all tokenizer pieces per printed word.
 visible=line.split(); pieces=[[] for w in visible]
 j=-1
 for p in ts:
  if p.word.startswith(' ') or j<0: j+=1
  if j<len(pieces): pieces[j].append(p)
 assert len(pieces)==len(visible) and all(pieces),(line,[p.word for p in ts])
 for word,group in zip(visible,pieces):
  start=s['start']+max(0,float(group[0].start))
  end=min(s['end'],s['start']+float(group[-1].end))
  words.append(dict(text=word,start=round(start,3),end=round(max(start,end),3),seg=i))
(d/'words.json').write_text(json.dumps(words))
print(len(words),'timed words')
