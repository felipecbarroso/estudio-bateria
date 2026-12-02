# Estúdio de Bateria

Ferramenta pessoal do Felipe (baterista, bateria eletrônica) para **simplificar partituras de bateria e tocar junto com a música original**. É uma alternativa ao Songsterr: a transcrição continua vindo do Songsterr (IA a partir de link do YouTube → exportar MIDI), e aqui fazemos a simplificação, a partitura com cursor e a sincronia com o vídeo/áudio original.

Site no ar: https://felipecbarroso.github.io/estudio-bateria/ (GitHub Pages, branch `main`, raiz).
O Felipe usa no PC (Windows) e no **iPhone pelo Safari** (adicionado à Tela de Início).

## Estrutura

- `index.html` — o código do app (HTML+CSS+JS num arquivo só, ~60 KB). Sem build. Carrega tudo o resto por `fetch` (mesma origem no Pages), então **não funciona aberto direto como arquivo** (`file://`): precisa do site ou de um servidor local (`python -m http.server`).
- `musicas.json` — lista de músicas do seletor (ver formato abaixo).
- `musicas/` — os MIDIs que o app usa (já tratados quando precisou, ex.: The Rumbling sem pedal duplo).
- `musicas/originais/` — MIDIs exportados do Songsterr, como vieram.
- `kits/power/*.wav`, `kits/room/*.wav` — amostras de bateria (WAV mono 16 bits 22050 Hz), uma por instrumento (BD, SN, HH, PH, OH, CR, CH, RD, RB, HT, MT, FT, TB, CB). Listas `KITS`/`KIT_INSTS` no `index.html`.
- `tools/remover_pedal_duplo.py` — tira batidas de bumbo em semicolcheias seguidas (apaga a que cai fora da colcheia).
- `tools/gerar_pdf_niveis.py` — gera PDF (LilyPond) + MIDI nos 3 níveis.
- `tools/extrair_kit.py` — extrai os kits de bateria do SoundFont FluidR3Mono_GM.sf3 (MIT) e gera os WAVs em `kits/`.
- Dependências Python dos tools: `pip install mido lilypond numpy soundfile`.

## Como o index.html funciona

- **MIDI**: parser próprio em JS (`parseMidi`). Pega as notas do canal 10 (índice 9), mapa tempo/compasso. `GM` mapeia notas GM → instrumentos (BD, SN, HH, OH, PH, CR, RD, HT, MT, FT, TB, CB). China (52) → CR, 88 → OH (o Songsterr usa 88).
- **Níveis** (`simplify(level)`), aplicados em cima do MIDI:
  - `completo` (botão "Avançado"): tudo, quantizado em semicolcheias, ghost notes entre parênteses.
  - `intermediario`: sem ghost notes, só colcheias, chimbal/condução contínuos em colcheias quando há ≥4 no compasso.
  - `basico`: condução em colcheias, bumbo no 1 e 3, caixa no 2 e 4; viradas (≥5 batidas de mão, ou compasso sem groove) viram semínimas; prato só no 1º tempo (exceto quando o prato é a condução).
- **Partitura**: SVG desenhado à mão (`render`, `drawBar`): duas vozes (mãos haste para cima, pés para baixo), colchetes de 1 e 2 linhas, pausas. No celular (<560px) cabem 2 compassos por linha.
- **Áudio**:
  - Música original: **YouTube** (IFrame API, `ytMedia`) ou **mp3** (`fileMedia`). O relógio mestre é o tempo da mídia menos o `offset`.
  - Bateria: amostras WAV (kits "Rock" = Power e "Acústico" = Room) via Web Audio, com fallback de síntese ("Eletrônico") e um modo de compatibilidade com `<audio>` caso o Web Audio não rode.
  - iPhone: há um `<audio>` silencioso em loop (`silentEl`) para o som sair mesmo no modo silencioso, e `unlockAudio()` em touchend/click.
  - Volume geral (`volMaster`) multiplica tudo; volumes separados para original e bateria.
- **Sincronia**: `offset` (segundos de vídeo/áudio antes do compasso 1) + ajuste fino de andamento (%). Tecla **T** / botão marca o 1º tempo de um compasso e calcula o offset. Cada música tem padrões no `musicas.json` (`yt`, `offset`, `tempoScale`). O que o usuário ajusta fica no `localStorage` do aparelho (`drum:<id>`, formato `{v:2, level, offset?, tempoScale?}`) e vale por cima do padrão — mas offset/andamento só são gravados se o usuário mexeu neles (`syncCustom`), para que uma calibração nova no `musicas.json` chegue a todos os aparelhos. O link do YouTube só vai para o `localStorage` (`drumyt:<id>`) se for diferente do padrão.
- **Sincronia automática** (`autoSync`/`analyzeSync`, botão 🎯 e automática ao carregar um mp3 se o usuário ainda não ajustou a sincronia): **só com mp3**, porque o YouTube não deixa o site ler o áudio. Decodifica o mp3 num OfflineAudioContext a 22050 Hz, separa graves (<120 Hz) e agudos (>3 kHz), calcula um envelope de ataques (aumento do log da energia, quadros de 256 amostras ≈ 11,6 ms) e faz a correlação (FFT, `makeFFT`) com as batidas do MIDI no nível completo (bumbo → graves; caixa/pratos/chimbal → agudos) para 61 andamentos entre 98,5% e 101,5%. Escolhe o melhor atraso+andamento (o andamento atual só é trocado se melhorar >2%) e refina abaixo de um quadro. Confiança = pico em desvios-padrão (z > 6 alta, > 4 média; na automática, "baixa" não aplica nada). Testado com áudio sintético (bateria do próprio MIDI + ruído, 30% das batidas apagadas e batidas falsas): erro de ~5 ms e andamento exato, ~1,5 s de análise no PC.
- **Contagem** (`countIn`, seletor "Contagem": sem, 2, 3, 5, 8, 10, 15 s; guardado em `drum:countIn`): ao apertar Tocar/Espaço, mostra uma contagem regressiva em tela cheia com um clique por segundo e só então começa (tempo para pegar as baquetas). Tocar de novo ou na contagem cancela. Para o iPhone deixar tocar depois da espera, a mídia é "destravada" dentro do toque (toca mudo ~250 ms, pausa e volta à posição); `counting` faz o `onStateChange` do YouTube ignorar esse play.
- **Kits**: os WAVs começam a ser baixados ao abrir a página (`fetchKit`) e são decodificados no primeiro toque (`loadKit`, precisa do AudioContext). O modo de compatibilidade usa `<audio src="kits/...">`.
- **UI**: seletor de música, níveis, velocidade (no YouTube só valores aceitos pelo player), loop (Alt+clique início, Shift+clique fim), metrônomo, seletor de som, botão "Testar som", botão Ocultar (no celular os controles recolhem sozinhos ao tocar).

## Músicas

| Música | Origem | Observações |
|---|---|---|
| The Pretty Reckless – Make Me Wanna Die | MIDI do Songsterr, 97 BPM, 96 compassos, um compasso 2/4 (comp. 5) | Bateria entra no compasso 6. YouTube padrão: `txBfhpm1jI0` (clipe oficial, permite embed). **Offset ainda não calibrado (0).** |
| SiM – The Rumbling | MIDI do Songsterr, 145 BPM, 4/4, 132 compassos | Pedal duplo removido (15 batidas, compassos 11, 12, 16, 22, 28, 31, 32, 47, 48, 57, 58, 70, 84, 121, 122). YouTube padrão: `OBqw818mQ1E`, offset 0,87 s (calibrado pelo Felipe). |

### musicas.json
```json
[{"titulo": "SiM — The Rumbling", "arquivo": "musicas/SiM-The_Rumbling-sem_pedal_duplo.mid",
  "id": "SiM-The_Rumbling.mid", "yt": "https://www.youtube.com/watch?v=OBqw818mQ1E", "offset": 0.87}]
```
- `titulo` (opcional; senão vem do nome do arquivo), `arquivo` (caminho do MIDI), `yt` e `offset` (s), `tempoScale` opcional (1 = 100%).
- `id` é a chave do `localStorage`; se omitido, é o nome do arquivo. As duas músicas atuais têm `id` = nome antigo do arquivo embutido, para não perder o que o Felipe já ajustou nos aparelhos. **Não mudar o `id` de músicas existentes.**
- O seletor guarda a posição na lista (`drum:lastSong`); adicione músicas novas no fim.
- O `musicas.json` é buscado com `cache: 'no-cache'`; os MIDIs e WAVs podem ficar ~10 min em cache no Pages.

### Adicionar uma música nova
1. Felipe exporta o MIDI do Songsterr (geralmente nome `Artista-Musica-DD-MM-AAAA.mid`) e salva em `musicas/originais/`.
2. Copiar para `musicas/` (tratando antes se ele pedir, ex.: `tools/remover_pedal_duplo.py`).
3. Adicionar uma entrada no fim do `musicas.json`.
4. Commit + push na `main` → GitHub Pages publica em ~1 min.

## Pendências / ideias

- Calibrar o offset de Make Me Wanna Die (Felipe vai mandar o valor).
- Sincronia automática com YouTube: não dá para ler o áudio do vídeo; uma ideia seria ouvir pelo microfone enquanto o vídeo toca (só com alto-falante, não com fone).
- Testar a sincronia automática com mp3 de verdade e a contagem no iPhone com YouTube.
- Opção de versão sem bateria da música (separação com Demucs) para tocar por cima.
- Testar mais no iPhone: YouTube pode exigir um toque no próprio vídeo na primeira vez.

## Histórico (resumo da conversa no Claude.ai)

- Começou simplificando a partitura de Make Me Wanna Die (PDF + MIDI) e virou um player interativo.
- Primeiro foi um artifact do claude.ai (ainda existe, mas lá o YouTube não funciona; o próprio app bloqueia iframes). Depois uma versão local com servidor PowerShell (`Abrir Estudio.bat` na Área de Trabalho, pasta "Estudio de Bateria"). Agora o principal é o GitHub Pages.
- Os sons sintetizados soavam "eletrônicos"; trocamos por amostras reais do FluidR3 (kit Power).
- No iPhone o som não saía por causa do modo silencioso → truque do áudio silencioso.
- O app do Claude no GitHub foi instalado **só** neste repositório.
- (Claude Code) Tirados os base64 do `index.html`: MIDIs e kits viraram arquivos carregados por `fetch`, lista de músicas no `musicas.json`. Link + offset de The Rumbling adicionados.
- (Claude Code) Sincronia automática para mp3 e contagem antes de tocar.
