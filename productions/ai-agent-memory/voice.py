from pathlib import Path
import json, numpy as np, soundfile as sf, os
from kokoro_onnx import Kokoro
d=Path(__file__).parent
base=Path.home()/'.cache/hyperframes/tts'
model=Kokoro(str(base/'models/kokoro-v1.0.onnx'),str(base/'voices/voices-v1.0.bin'))
print([o.name for o in model.sess.get_outputs()],flush=True)
lines=[
"How did your AI agent remember that you like short updates?",
"On Monday, you tell it, “For weekly updates, give me three bullets. Put blockers first.”",
"During that chat, your words are already in the context the agent can use.",
"Here's the extra step. An agent with long-term memory can save that preference under your profile.",
"Now it's Friday. You open a fresh chat and ask, “How did the launch go?”",
"The agent looks up your saved preference and brings it into this conversation.",
"It takes the facts from this week's launch notes. Your preference tells it how to present them.",
"So the blocker comes first, followed by two more bullets.",
"What traveled from Monday to Friday? One useful instruction, pulled back in when it mattered."
]
voice='af_heart'
waves=[]; spans=[];offset=.12
waves.append(np.zeros(round(offset*24000),dtype=np.float32))
for i,line in enumerate(lines):
  a,sr=model.create(line.replace('AI agent','A.I. agent'),voice=voice,speed=.84,lang='en-us')
  sig=np.flatnonzero(abs(a)>.004)
  if len(sig): a=a[max(0,sig[0]-400):min(len(a),sig[-1]+1500)]
  duration=len(a)/sr
  spans.append(dict(text=line,start=offset,end=offset+duration))
  pause=[.48,.58,.6,.65,.45,.60,.55,.65,1.70][i]
  waves.extend([a,np.zeros(round(pause*sr),dtype=np.float32)])
  offset+=duration+pause
  print(i,round(spans[-1]['start'],3),round(duration,3),flush=True)
sf.write(d/'vo.wav',np.concatenate(waves),sr)
(d/'segments.json').write_text(json.dumps(spans))
print('runtime',offset,flush=True)
