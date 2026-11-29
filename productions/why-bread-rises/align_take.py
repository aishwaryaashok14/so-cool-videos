import json, re, subprocess, torch, whisper
from pathlib import Path
from whisper.timing import find_alignment
from whisper.tokenizer import get_tokenizer
# Optional reconstruction for the recorded Roger take, with its measured speech end.
d=Path(__file__).resolve().parent
project=d
text=(project/'approved.txt').read_text().strip()
sentences=re.split(r'(?<=[.?])\s+',text)
track=d/'narration.wav'
audio=whisper.load_audio(str(track))
r=subprocess.run(['ffmpeg','-hide_banner','-i',str(track),'-af','silencedetect=n=-42dB:d=0.58','-f','null','-'],capture_output=True,text=True,check=True)
gaps=[(float(lo),float(hi)) for lo,hi in zip(re.findall(r'silence_start: ([\d.]+)',r.stderr),re.findall(r'silence_end: ([\d.]+)',r.stderr))]
assert len(gaps)==len(sentences)-1,(len(gaps),len(sentences))
stops=[v[0] for v in gaps]+[47.02]
begins=[.0]+[v[1] for v in gaps]
torch.set_num_threads(4)
# The original pass loaded the local checkpoint directly. A named-model load
# applies different alignment heads and can move an individual word boundary.
checkpoint = Path.home()/'.cache/whisper/base.pt'
if not checkpoint.exists():
    whisper.load_model('base', device='cpu', download_root=str(checkpoint.parent))
model=whisper.load_model(str(checkpoint),device='cpu')
tok=get_tokenizer(model.is_multilingual,num_languages=model.num_languages,language='en',task='transcribe')
rows=[]
for idx,(sentence,start,stop) in enumerate(zip(sentences,begins,stops)):
    s=max(0,start-.18);e=min(len(audio)/16000,stop+.24)
    clip=audio[round(s*16000):round(e*16000)]
    mel=whisper.log_mel_spectrogram(whisper.pad_or_trim(clip),n_mels=model.dims.n_mels)
    norm=sentence.replace('’',"'")
    aligned=find_alignment(model,tok,tok.encode(' '+norm),mel,len(clip)//160)
    groups=[]
    for w in aligned:
        if w.word.startswith(' ') or not groups:groups.append([])
        groups[-1].append(w)
    assert len(groups)==len(sentence.split()),(sentence,groups)
    # Anchor each sentence to its measured breath so labels stay off the silent desk.
    times=[start]+[max(start,min(stop,s+float(g[0].start))) for g in groups[1:]]+[stop]
    # Use at least one frame per very short word, even between coarticulated syllables.
    for j in range(1,len(times)-1):
        times[j]=min(max(times[j],times[j-1]+1/24),stop-(len(times)-1-j)/24)
    for w,a,b in zip(sentence.split(),times,times[1:]):rows.append([round(a,3),round(b,3)])
    if idx==1:
        sig=audio[round((start-.13)*16000):round((stop+.18)*16000)]
        print('Isolated opening question:',model.transcribe(sig,language='en',fp16=False,temperature=0,beam_size=5,condition_on_previous_text=False,verbose=None)['text'])
assert len(rows)==len(text.split()) and all(a<b for a,b in rows)
build=d/'build'
build.mkdir(exist_ok=True)
output=build/'aligned.json'
output.write_text(json.dumps(rows))
print(f'Aligned {len(rows)} words in {output}')
