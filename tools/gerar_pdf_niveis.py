"""Gera PDFs (LilyPond) e MIDIs da bateria em 3 níveis: basico, intermediario, avancado.

Uso:
    python tools/gerar_pdf_niveis.py musica.mid --titulo "The Rumbling" --artista "SiM" --bpm 145

Saída: <nome>_<nivel>.ly/.pdf e <nome>-<nivel>.mid na pasta atual.
Assume compasso 4/4. Requer: pip install mido lilypond
As regras de simplificação são as mesmas do player (index.html, função simplify).
"""
import mido, json, collections, copy, subprocess, argparse, os
ap=argparse.ArgumentParser(); ap.add_argument('midi'); ap.add_argument('--titulo',required=True)
ap.add_argument('--artista',default=''); ap.add_argument('--bpm',type=int,default=120)
A=ap.parse_args()
SRC_FULL=A.midi; BASE=os.path.splitext(os.path.basename(A.midi))[0]
_full=mido.MidiFile(SRC_FULL)
DRUM_TI=next(i for i,t in enumerate(_full.tracks) if any(x.type=='note_on' and x.channel==9 for x in t))
m=mido.MidiFile(type=1,ticks_per_beat=_full.ticks_per_beat); m.tracks=[mido.MidiTrack(), _full.tracks[DRUM_TI]]
tpb=m.ticks_per_beat; S16=tpb/4
P={36:'bd',35:'bd',38:'sn',42:'hh',44:'hhp',46:'hho',88:'hho',49:'cymc',57:'cymca',52:'cymch',59:'cymrb',51:'cymr',53:'rb',41:'tomfl',43:'tomfh',47:'tomml',48:'tommh'}
GMOUT={'bd':36,'sn':38,'hh':42,'hhp':44,'hho':46,'cymc':49,'cymca':57,'cymch':52,'cymrb':59,'cymr':51,'rb':53,'tomfl':41,'tomfh':43,'tomml':47,'tommh':48}
DOWN={'bd','hhp'}; CRASH={'cymc','cymca','cymch'}; RIDE={'cymr','cymrb','rb'}; TOMS={'tomfl','tomfh','tomml','tommh'}
ab=0; raw=collections.defaultdict(lambda: collections.defaultdict(dict)); nb=0
for x in m.tracks[1]:
    ab+=x.time
    if x.type=='note_on' and x.velocity>0 and x.note in P:
        q=round(ab/S16); b=q//16; s=q%16; nb=max(nb,b+1)
        p=P[x.note]; c=raw[b][s]
        if p in c: c[p]['trem']=True
        else: c[p]={'ghost': p=='sn' and x.velocity<60,'trem':False}
def bars_of(level):
    out=[]
    for b in range(nb):
        S=[{p:dict(v) for p,v in raw[b][s].items()} for s in range(16)]
        if level=='avancado': out.append(S); continue
        # intermediário
        T=[{} for _ in range(16)]
        for i in range(0,16,2):
            for p,v in S[i].items():
                if p=='sn' and v['ghost']: continue
                q='cymc' if p in CRASH else ('cymr' if p in RIDE else p)
                T[i][q]={'ghost':False,'trem':False}
        for c in T:
            if 'hho' in c: c.pop('hh',None)
        for k in ('hh','cymr'):
            if sum(1 for i in range(0,16,2) if k in T[i])>=4:
                for i in range(0,16,2):
                    c=T[i]
                    if not ({'hho','cymc','cymr','hh'} & set(c)): c[k]={'ghost':False,'trem':False}
        if level=='intermediario': out.append(T); continue
        # básico
        hands={'sn'}|TOMS
        handHits=sum(1 for c in T if hands & set(c))
        hadBD=any('bd' in c for c in T); hadSN=any('sn' in c for c in T)
        groove = hadBD or any({'hh','hho','cymr'} & set(c) for c in T)
        crashCnt=sum(1 for c in T if 'cymc' in c)
        isFill = handHits>=5 or (not groove and handHits>0)
        for i,c in enumerate(T):
            if isFill:
                if i%4:
                    for h in hands|{'bd'}: c.pop(h,None)
            else:
                for h in hands|{'bd'}: c.pop(h,None)
            if crashCnt<4 and 'cymc' in c and i!=0: c.pop('cymc')
        if not isFill:
            for beat in range(4):
                if hadBD and beat in (0,2): T[beat*4]['bd']={'ghost':False,'trem':False}
                if hadSN and beat in (1,3): T[beat*4]['sn']={'ghost':False,'trem':False}
        out.append(T)
    return out
D={1:'16',2:'8',3:'8.',4:'4'}
def voice_beat(cells,beat,down,otherHas):
    sl=[s for s in range(beat*4,beat*4+4) if any((p in DOWN)==down for p in cells[s])]
    if not sl: return ('s4' if (down and otherHas) else 'r4')
    out=[]; lead=sl[0]-beat*4
    if lead: out.append('r'+D[lead])
    for j,s in enumerate(sl):
        nxt=sl[j+1] if j+1<len(sl) else beat*4+4
        ps=[(p,v) for p,v in cells[s].items() if (p in DOWN)==down]
        trem=any(v['trem'] for p,v in ps)
        items=[('\\parenthesize ' if v['ghost'] else '')+p for p,v in sorted(ps)]
        ch=items[0] if len(items)==1 and not items[0].startswith('\\') else '<'+' '.join(items)+'>'
        out.append(ch+D[nxt-s]+(':32' if trem and nxt-s==1 else ''))
    return ' '.join(out)
NOTES={'basico':'Básico: condução em colcheias, bumbo no 1 e no 3, caixa no 2 e no 4, viradas em semínimas, prato só no 1º tempo.',
 'intermediario':'Intermediário: sem pedal duplo, sem ghost notes, tudo em colcheias, pratos de ataque/China unificados.',
 'avancado':'Avançado: transcrição completa.'}
TITLES={'basico':'Básico','intermediario':'Intermediário','avancado':'Avançado'}
for level in ['basico','intermediario','avancado']:
    B=bars_of(level); up=[];dn=[]
    for b,cells in enumerate(B):
        has=lambda down: any(any((p in DOWN)==down for p in c) for c in cells)
        if not has(True) and not has(False): up.append(f'R1 | % {b+1}'); dn.append('s1 |'); continue
        up.append((' '.join(voice_beat(cells,k,False,False) for k in range(4)) if has(False) else 's1')+f' | % {b+1}')
        if has(True):
            upHas=[any(any(p not in DOWN for p in cells[s]) for s in range(k*4,k*4+4)) for k in range(4)]
            dn.append(' '.join(voice_beat(cells,k,True,upHas[k]) for k in range(4))+' |')
        else: dn.append('s1 |')
    ly=r'''\version "2.24.0"
\header { title = "'''+A.titulo+r'''" subtitle = "Bateria – nível '''+TITLES[level]+r'''" composer = "'''+A.artista+r'''" tagline = ##f }
\paper { #(set-paper-size "a4") indent = 0 system-system-spacing.basic-distance = #13 }
\markup \fill-line { \small \italic "'''+NOTES[level]+r'''" }
up = \drummode { \stemUp
'''+'\n'.join(up)+r'''
}
dn = \drummode { \stemDown
'''+'\n'.join(dn)+r'''
}
\score { \new DrumStaff << \tempo 4 = '''+str(A.bpm)+r''' \numericTimeSignature \time 4/4 \compressMMRests
  \new DrumVoice { \voiceOne \up } \new DrumVoice { \voiceTwo \dn } >> \layout { } }
'''
    fn=f'{BASE}_{level}'
    open(fn+'.ly','w').write(ly)
    r=subprocess.run([__import__('lilypond').executable(),fn+'.ly'],capture_output=True,text=True)
    print(level, 'OK' if r.returncode==0 else r.stderr[-800:])
    # MIDI: full song with this level's drums
    ev=[]
    for b,cells in enumerate(B):
        for s,c in enumerate(cells):
            t=int((b*16+s)*S16)
            for p,v in c.items():
                vel=55 if v['ghost'] else 100
                ev.append((t,1,GMOUT[p],vel)); ev.append((t+int(S16*0.9),0,GMOUT[p],0))
                if v['trem']: ev.append((t+int(S16/2),1,GMOUT[p],vel)); ev.append((t+int(S16*0.95),0,GMOUT[p],0))
    ev.sort(key=lambda e:(e[0],e[1]))
    tr=mido.MidiTrack(); tr.append(mido.MetaMessage('track_name',name=f'Bateria ({TITLES[level]})',time=0)); last=0
    for t,on,n,vel in ev:
        tr.append(mido.Message('note_on' if on else 'note_off',channel=9,note=n,velocity=vel,time=t-last)); last=t
    full=mido.MidiFile(SRC_FULL); full.tracks[DRUM_TI]=tr
    full.save(f'{BASE}-{level}.mid')
