"""Extrai amostras de bateria de um SoundFont (.sf2/.sf3) e gera o objeto KIT_SAMPLES do player.

O player usa os kits "Power" (programa 16, banco 128) como "Rock" e "Room" (programa 8) como "Acústico",
tirados do FluidR3Mono_GM.sf3 (licença MIT), baixado de:
https://raw.githubusercontent.com/musescore/MuseScore/v3.6.2/share/sound/FluidR3Mono_GM.sf3

Uso:
    python tools/extrair_kit.py FluidR3Mono_GM.sf3 --saida kit_samples.js
Saída: um arquivo JS com `const KIT_SAMPLES = {power:{BD:<wav base64>,...}, room:{...}};`
(WAV mono 16 bits 22050 Hz, que o iPhone decodifica; Ogg não funciona em todo iPhone).
Requer: pip install numpy soundfile
"""
import struct, io, numpy as np, soundfile as sf
import sys, os, base64, json, argparse
ap=argparse.ArgumentParser(); ap.add_argument('sf3'); ap.add_argument('--saida',default='kit_samples.js')
A=ap.parse_args()
data=open(A.sf3,'rb').read()
def chunks(buf,off,end):
    while off<end:
        cid=buf[off:off+4].decode('latin1'); ln=struct.unpack('<I',buf[off+4:off+8])[0]
        yield cid, off+8, ln
        off+=8+ln+(ln&1)
top={}
for cid,o,l in chunks(data,12,len(data)):
    if cid=='LIST':
        lt=data[o:o+4].decode()
        for c2,o2,l2 in chunks(data,o+4,o+l): top[(lt,c2)]=(o2,l2)
smpl_o,smpl_l=top[('sdta','smpl')]
def recs(name,fmt,size):
    o,l=top[('pdta',name)]; return [struct.unpack(fmt,data[o+i:o+i+size]) for i in range(0,l,size)]
phdr=recs('phdr','<20sHHHIII',38); pbag=recs('pbag','<HH',4); pgen=recs('pgen','<HH',4)
inst=recs('inst','<20sH',22); ibag=recs('ibag','<HH',4); igen=recs('igen','<HH',4)
shdr=recs('shdr','<20sIIIIIBbHH',46)

def gens_of(genlist, bags, bi):
    g0=bags[bi][0]; g1=bags[bi+1][0]; return {op:amt for op,amt in genlist[g0:g1]}
def rng(v): return (v&0xff, v>>8)
def s16(v): return v-65536 if v>32767 else v
def preset_zones(prog,bank=128):
    i=[k for k,p in enumerate(phdr[:-1]) if p[1]==prog and p[2]==bank][0]
    b0=phdr[i][3]; b1=phdr[i+1][3]; zones=[]; glob={}
    for bi in range(b0,b1):
        g=gens_of(pgen,pbag,bi)
        if 41 not in g: glob=g; continue
        zones.append({**glob,**g})
    return zones
def inst_zones(ii):
    b0=inst[ii][1]; b1=inst[ii+1][1]; zones=[]; glob={}
    for bi in range(b0,b1):
        g=gens_of(igen,ibag,bi)
        if 53 not in g: glob=g; continue
        zones.append({**glob,**g})
    return zones
_cache={}
def decode(si):
    if si in _cache: return _cache[si]
    h=shdr[si]; st,en=h[1],h[2]; rate=h[5]
    raw=data[smpl_o+st:smpl_o+en]
    a,r=sf.read(io.BytesIO(raw),dtype='float32')
    if a.ndim>1: a=a.mean(1)
    _cache[si]=(a,r,h); return _cache[si]
def render(prog,key,vel=110,maxdur=1.2,sr=32000):
    for pz in preset_zones(prog):
        lo,hi=rng(pz.get(43,0x7f00))
        if not(lo<=key<=hi): continue
        for iz in inst_zones(pz[41]):
            lo,hi=rng(iz.get(43,0x7f00)); vlo,vhi=rng(iz.get(44,0x7f00))
            if not(lo<=key<=hi and vlo<=vel<=vhi): continue
            a,r,h=decode(iz[53])
            root=iz.get(58,h[6]); scale=iz.get(56,100)
            coarse=s16(iz.get(51,0))+s16(pz.get(51,0)); fine=s16(iz.get(52,0))+s16(pz.get(52,0))
            cents=(key-root)*scale + coarse*100 + fine + h[7]
            ratio=2**(cents/1200)*r/sr
            n=int(min(len(a)/ratio, maxdur*sr))
            idx=np.arange(n)*ratio
            out=np.interp(idx, np.arange(len(a)), a).astype(np.float32)
            att=s16(iz.get(48,0))  # initialAttenuation cB
            out*=10**(-att/200)
            fade=int(min(n,0.15*sr)); out[-fade:]*=np.linspace(1,0,fade)
            return out
    return None


import io as _io
KEYS={'BD':36,'SN':38,'HH':42,'PH':44,'OH':46,'CR':49,'CH':52,'RD':51,'RB':53,'HT':50,'MT':47,'FT':41,'TB':54,'CB':56}
DUR={'CR':2.2,'CH':1.8,'RD':1.6,'RB':1.2,'OH':0.9,'FT':0.9,'MT':0.8,'HT':0.7,'BD':0.6,'SN':0.6,'HH':0.25,'PH':0.25,'TB':0.4,'CB':0.4}
kits={}
for prog,kit in [(16,'power'),(8,'room')]:
    for k,key in KEYS.items():
        a=render(prog,key,110,DUR[k],22050)
        if a is None: print(kit,k,'não encontrado'); continue
        a=a/max(1e-6,np.abs(a).max())*0.95
        b=_io.BytesIO(); sf.write(b,a,22050,format='WAV',subtype='PCM_16')
        kits.setdefault(kit,{})[k]=base64.b64encode(b.getvalue()).decode()
open(A.saida,'w').write('const KIT_SAMPLES = '+json.dumps(kits)+';')
print('ok ->',A.saida)
