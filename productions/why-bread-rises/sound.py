from film import D,C,DUR
import numpy as np
from scipy.io import wavfile
from scipy.signal import butter,sosfilt
sr=48000; rng=np.random.default_rng(71)
room=sosfilt(butter(2,1100,fs=sr,output='sos'),rng.standard_normal(round((DUR+.02)*sr)))
mix=room*.0005
def apply(at,m):
    s=int(at*sr);e=min(len(mix),s+len(m));mix[s:e]+=m[:e-s]
def slide(at,duration,gain):
    t=np.arange(round(duration*sr))/sr
    n=sosfilt(butter(2,[650,6000],btype='bandpass',fs=sr,output='sos'),rng.standard_normal(len(t)))
    apply(at,n*(np.sin(np.pi*t/duration)**1.6)*(.62+.24*np.sin(2*np.pi*(17*t+14*t*t)))*gain)
def tap(at,g):
    t=np.arange(int(.13*sr))/sr
    n=sosfilt(butter(2,[250,2300],btype='bandpass',fs=sr,output='sos'),rng.standard_normal(len(t)))
    apply(at,g*(np.sin(2*np.pi*(190*t-80*t*t))*np.exp(-47*t)+n*.9*np.exp(-72*t)))
for phrase,offset,dur in [('hole in',0,.1),('When you mix',.5,.47),('fold tiny',.5,.24),('yeast feeds',0,.19),('sugars and',.06,.16),('carbon dioxide',0,.25),('into those pockets',-.15,.23),('Gluten forms',.3,.35),('Mark the height',.4,.28),('risen past',0,.39),('In the oven',.89,.27),('The next morning',.48,.36),('spread butter',.40,.21),('melts right',0,.45),('bubble used',.37,.21)]:
    t=C(phrase)+offset;slide(max(.03,t-dur),dur,.070 if dur>.25 else .055);tap(t,.056 if dur>.25 else .039)
wavfile.write(D/'foley.wav',sr,np.int16(np.clip(mix,-.99,.99)*32767))
