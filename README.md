# Securato Render

Serviço que transforma **narração + roteiro de cenas (JSON)** em Reel vertical **1080x1920 / 30fps / MP4**, com a identidade visual do @vinicius.securato. É feito pra ser chamado pelo n8n.

- Fundo escuro com grid, verde `#76DEA0`, cabeçalho estilo Instagram (foto + @ + "Seguir") no topo
- Legenda animada com palavras-chave em verde
- Final com card de perfil e o botão "Seguir" sendo clicado
- Fila de um vídeo por vez, sem duplicar (`ref`), callback quando termina, limpeza automática após 7 dias

## Endpoints

| Método | Rota | Auth | O que faz |
|---|---|---|---|
| GET | `/health` | — | status e tamanho da fila |
| POST | `/render` | `X-API-Key` | cria um job → `{id, status_url, video_url}` |
| GET | `/jobs/{id}` | `X-API-Key` | `queued` → `processing` (com `progress`) → `done` / `error` |
| GET | `/files/{id}.mp4` | pública* | o vídeo pronto |
| POST | `/assets` | `X-API-Key` | `{url}` → baixa uma imagem e devolve uma URL permanente (pra fotos geradas que expiram) |
| GET | `/assets/{id}.jpg` | pública | a imagem guardada |

\* Pública de propósito: a API de publicação do Instagram baixa o vídeo por URL. O id é um UUID aleatório.

## Variáveis de ambiente

| Variável | Obrigatória | Exemplo |
|---|---|---|
| `API_KEY` | sim | uma string longa aleatória |
| `PUBLIC_URL` | sim (produção) | `https://render.seudominio.com` |
| `ELEVENLABS_API_KEY` | só se usar `tts` | `sk_...` |
| `TTS_MODEL` | não | `eleven_v3` (padrão) |
| `PROFILE_HANDLE`, `PROFILE_NAME`, `PROFILE_BIO`, `CTA_TITLE` | não | sobrescrevem os textos do perfil |
| `KEEP_DAYS` | não | `7` |

## O JSON

```json
{
  "ref": "post-2026-12-03-automacao",
  "tts": { "voice_id": "SEU_VOICE_ID", "text": "Roteiro completo..." },
  "keywords": ["automação", "gatilho"],
  "scenes": [ { "type": "chat", "start": "s0", "end": "e1+0.2", "...": "..." } ],
  "cta": { "at": "s-1" },
  "caption": "Legenda do post",
  "callback_url": "https://n8n.../webhook/render-pronto"
}
```

**Formato só música** (sem narração): `"captions": false`, `"duration": 14`, `"audio_url"` = a música (corta e faz fade sozinho; `"music_start"`: segundos ou `"auto"` (padrão), que pula a introdução calma), tempos em segundos.

**Áudio**, escolha um:
- `tts`: o serviço gera a voz no ElevenLabs **com timestamps**, e a legenda sai sincronizada palavra por palavra (recomendado)
- `audio_url` ou `audio_base64` + `alignment` (formato do ElevenLabs `/with-timestamps`)
- `audio_url` ou `audio_base64` + `script`: o serviço corta nas pausas e casa cada trecho do roteiro (aproximado)

### Tempos: segundos ou âncoras

Qualquer campo de tempo (`start`, `end`, `at`, `rail_at`, `handoff_at`, `winner_at`, `strike_at`...) aceita:

| Valor | Significa |
|---|---|
| `12.4` | segundo 12,4 |
| `"s3"` / `"e3"` | início / fim da **frase 3** (base 0; frase termina em `.` `!` `?`) |
| `"s-1"` | início da última frase |
| `"w:gatilho"` | quando a palavra "gatilho" é dita (1ª vez) |
| `"w:tênis#2"` | 2ª vez que "tênis" aparece |
| `"s3+0.4"`, `"w:leilão-0.2"` | com deslocamento |

As âncoras permitem que a IA monte o roteiro **sem saber os tempos do áudio**.

### Cenas

| type | Campos |
|---|---|
| `headline` | `kicker?`, `lines[]`, `strike_at?` (risca a 1ª linha), `pill{text,at}?`, `label{text,at}?` |
| `stamp` | `text`, `at?`, `sub{text,at}?` (carimbo inclinado) |
| `list` | `kicker?`, `title`, `items[{title, sub?, at}]` (até 4) |
| `compare` | `kicker?`, `title?`, `rows[{name, sub?, value 0..1, at?}]`, `winner`, `winner_at?`, `winner_text?`, `note?` |
| `chat` | `clock?`, `clock_sub?`, `contact`, `messages[{text, from: me\|them, at}]` (até 4), `typing[t0,t1]?`, `badge{text,at}?` |
| `flow` | `titles[{text,at}]`, `nodes[{title, sub?, icon: bolt\|ai\|db\|check, at, chips[{text,at}]?}]` (até 4), `rail_at?`, `badge{text,at}?` |
| `target` | `text`, `at?`, `label{text,at}?` (mira travando) |
| `handoff` | `kicker?`, `title?`, `message{text,at}?`, `handoff_at`, `badge{text,at}?` (IA → humano) |
| `photo` | `image` (URL/caminho), `mode`: `full`\|`card`, `focus`[x,y], `zoom_from`, `zoom_to`, `kicker?`, `lines[]?`, `accent_line?`, `label{text,at}?`, `target{x,y,at}?` |
| `lista` | formato estético: `image`, `focus`, `blur` (padrão 3), `grain` (0.06), `dark` (0.42), `kicker?`, `hook[]` (1-3 linhas grandes), `accent_line`, `items[{text, sub?, at}]` (até 5, numerados) |
| `meme` | humor estilo tweet: `beats[{tag?, text, image, focus?, at}]` (texto em cima, foto embaixo, troca em batidas) |
| `cortes` | fotos em cortes rápidos: `kicker?`, `beats[{image, focus?, text, sub?, accent?, at}]`, `blur`, `grain` |
| `counter` | `from`, `to`, `decimals?`, `prefix?`, `suffix?`, `label?` |

Toda cena tem `start` e `end`. Exemplos completos estão em `examples/`.

## n8n

1. **HTTP Request** `POST {PUBLIC_URL}/render`, header `X-API-Key`, body = JSON acima
2. Espere pelo `callback_url` (Webhook) **ou** faça polling em `GET /jobs/{id}` a cada 10s
3. Com `status = done`, use o `video_url` no Instagram Graph API (`media_type=REELS`, `video_url`) → `media_publish`

## Rodar localmente

```bash
docker build -t securato-render .
docker run -p 8000:8000 -e API_KEY=teste -e PUBLIC_URL=http://localhost:8000 -v $PWD/data:/data securato-render
```

Fontes: Inter e DejaVu Sans Mono (licença OFL / livre), incluídas em `assets/fonts`.
