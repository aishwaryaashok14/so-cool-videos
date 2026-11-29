from pathlib import Path
import numpy as np
from scipy.io import wavfile
from scipy.signal import butter,sosfilt
p=Path(__file__).parent
sr,voice=wavfile.read(p/'vo.wav')
mix=voice.astype(float)/32768
rng=np.random.default_rng(814)
def overlay(at,x):
 start=round(at*sr);end=min(start+len(x),len(mix));mix[start:end]+=x[:end-start]
def slide(at,duration,gain):
 t=np.arange(round(duration*sr))/sr; noise=rng.standard_normal(t.size)
 texture=sosfilt(butter(2,[740,6500],btype='bandpass',fs=sr,output='sos'),noise)
 env=np.sin(np.pi*t/duration)**1.45
 ripple=.59+.22*np.sin(2*np.pi*(17*t+9*t*t))+.1*np.cos(2*np.pi*39*t)
 overlay(at,texture*env*ripple*gain)
def tap(at,gain):
 t=np.arange(round(.12*sr))/sr
 impact=sosfilt(butter(2,[240,2900],btype='bandpass',fs=sr,output='sos'),rng.normal(0,1,len(t)))
 tonal=np.sin(2*np.pi*(155*t-75*t*t))*np.exp(-52*t)
 overlay(at,(impact*np.exp(-90*t)*.55+tonal*.7)*gain)
for at in [.63,4.72,5.30,7.42,12.29,19.18,21.68,22.44,24.46,26.49,32.36,35.53,39.51,47.0]:
 duration=rng.uniform(.17,.38);slide(max(.02,at-duration),duration,rng.uniform(.018,.032));tap(at,rng.uniform(.022,.043))
for at in [8.95,29.70,40.67,42.14]:tap(at,.014)
wavfile.write(p/'foley-vo.wav',sr,np.int16(np.clip(mix,-.99,.99)*32767))
