# Estúdio de Bateria

Ferramenta pessoal do Felipe (baterista, bateria eletrônica) para **simplificar partituras de bateria e tocar junto com a música original**. É uma alternativa ao Songsterr: a transcrição continua vindo do Songsterr (IA a partir de link do YouTube → exportar MIDI), e aqui fazemos a simplificação, a partitura com cursor e a sincronia com o vídeo/áudio original.

Site no ar: https://felipecbarroso.github.io/estudio-bateria/ (GitHub Pages, branch `main`, raiz).
O Felipe usa no PC (Windows) e no **iPhone pelo Safari** (adicionado à Tela de Início).

## Estrutura

- `index.html` — o app inteiro, um arquivo só (~1,8 MB). Contém em base64: os MIDIs das músicas (`EMBEDDED`) e as amostras de bateria (`KIT_SAMPLES`). Sem build.
- `musicas/originais/` — MIDIs exportados do Songsterr, como vieram.
- `musicas/` — MIDIs já tratados (ex.: The Rumbling sem pedal duplo), que são os embutidos no `index.html`.
- `tools/remover_pedal_duplo.py` — tira batidas de bumbo em semicolcheias seguidas (apaga a que cai fora da colcheia).
- `tools/gerar_pdf_niveis.py` — gera PDF (LilyPond) + MIDI nos 3 níveis.
- `tools/extrair_kit.py` — extrai os kits de bateria do SoundFont FluidR3Mono_GM.sf3 (MIT) e gera `KIT_SAMPLES`.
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
- **Sincronia**: `offset` (segundos de vídeo/áudio antes do compasso 1) + ajuste fino de andamento (%). Tecla **T** / botão marca o 1º tempo de um compasso e calcula o offset. Cada música pode ter padrões em `EMBEDDED` (`yt`, `offset`, `tempoScale`); o que o usuário ajusta fica no `localStorage` do aparelho e vale por cima do padrão.
- **UI**: seletor de música, níveis, velocidade (no YouTube só valores aceitos pelo player), loop (Alt+clique início, Shift+clique fim), metrônomo, seletor de som, botão "Testar som", botão Ocultar (no celular os controles recolhem sozinhos ao tocar).

## Músicas

| Música | Origem | Observações |
|---|---|---|
| The Pretty Reckless – Make Me Wanna Die | MIDI do Songsterr, 97 BPM, 96 compassos, um compasso 2/4 (comp. 5) | Bateria entra no compasso 6. YouTube padrão: `txBfhpm1jI0` (clipe oficial, permite embed). **Offset ainda não calibrado (0).** |
| SiM – The Rumbling | MIDI do Songsterr, 145 BPM, 4/4 | Pedal duplo removido (15 batidas, compassos 11, 12, 16, 22, 28, 31, 32, 47, 48, 57, 58, 70, 84, 121, 122). Ainda sem link do YouTube. |

### Adicionar uma música nova
1. Felipe exporta o MIDI do Songsterr (geralmente nome `Artista-Musica-DD-MM-AAAA.mid`) e salva em `musicas/originais/`.
2. Se pedir, tratar (ex.: `tools/remover_pedal_duplo.py`) e salvar em `musicas/`.
3. Adicionar em `EMBEDDED` no `index.html`: `{name, yt, offset, b64}` (base64 do MIDI).
4. Commit + push na `main` → GitHub Pages publica em ~1 min.

## Pendências / ideias

- Calibrar o offset de Make Me Wanna Die (Felipe vai mandar o valor) e pegar o link do YouTube de The Rumbling.
- Refatorar o `index.html`: tirar os base64 de dentro e carregar `musicas/*.mid` e os kits por `fetch` (funciona no Pages, mesma origem). Facilita adicionar músicas e editar o código.
- Lista de músicas a partir de um `musicas.json` (nome, arquivo, yt, offset).
- Sincronia automática (detectar onde a bateria entra no áudio).
- Opção de versão sem bateria da música (separação com Demucs) para tocar por cima.
- Testar mais no iPhone: YouTube pode exigir um toque no próprio vídeo na primeira vez.

## Histórico (resumo da conversa no Claude.ai)

- Começou simplificando a partitura de Make Me Wanna Die (PDF + MIDI) e virou um player interativo.
- Primeiro foi um artifact do claude.ai (ainda existe, mas lá o YouTube não funciona; o próprio app bloqueia iframes). Depois uma versão local com servidor PowerShell (`Abrir Estudio.bat` na Área de Trabalho, pasta "Estudio de Bateria"). Agora o principal é o GitHub Pages.
- Os sons sintetizados soavam "eletrônicos"; trocamos por amostras reais do FluidR3 (kit Power).
- No iPhone o som não saía por causa do modo silencioso → truque do áudio silencioso.
- O app do Claude no GitHub foi instalado **só** neste repositório.
