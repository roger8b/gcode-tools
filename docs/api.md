API de Backend
==============

Base: `http://127.0.0.1:8000`

HTML
- `GET /` — página principal (UI).
- `GET /config_popup` — modal de Configurações.
- `GET /generator_popup` — modal de Geração.

Configuração
- `GET /api/config` — retorna configuração atual.
- `POST /api/config` — atualiza campos como `klipper_url`, `klipper_api_key`, `home_macro`, `presets`, `renderer`, `generator_defaults`.

Pastas e Arquivos
- `GET /api/folders` — lista pastas conhecidas e se estão habilitadas.
- `POST /api/folders` — adiciona uma pasta (habilitada por padrão). Body: `{ path }`.
- `POST /api/folders/toggle` — habilita/desabilita. Body: `{ path, enabled }`.
- `DELETE /api/folders` — remove. Body: `{ path }`.
- `GET /api/files` — lista arquivos encontrados nas pastas habilitadas (ordenados por mtime).

Visualização
- `GET /api/segments` — retorna traços para renderização 3D.
  - Parâmetros: `path` (obrig.), `decimate` (1,4,8), `travel` (0/1), `max_layers` (opcional).
  - Retorna bins de extrusão, travel, estatísticas e metadados do arquivo.

Klipper / Moonraker
- `POST /api/send` — upload do arquivo selecionado. Body: `{ path, start? }`.
- `POST /api/heat` — presets de aquecimento. Body: `{ tool?, bed?, wait? }`.
- `POST /api/home` — envia macro configurada (ex.: `HOME`).
- `GET /api/status` — estado da impressora (temperaturas, progresso, ETA) ou `{ configured:false }`.
- `POST /api/print/cancel` | `/api/print/pause` | `/api/print/resume` — controle de impressão.
- `GET /api/keepwarm` — status do Keep Warm.
- `POST /api/keepwarm` — ativa/desativa Keep Warm. Body: `{ enable, minutes, tool?, bed? }`.

Geração (MD → G-code)
- `POST /api/generator` — executa pipeline de geração.
  - Body:
    - `points_md` (string; caminho absoluto ou conteúdo inline)
    - `segments_md` (string; caminho absoluto ou conteúdo inline)
    - `printer_config` (string; caminho YAML ou conteúdo inline)
    - `target_folder` (string; precisa estar em `enabled_folders`)
    - `output_name` (string; `[A-Za-z0-9_.-]+`)
    - `first_layer_only` (bool)
    - `advanced_flow` (bool)
  - Resposta: `{ ok, file: { path, name, size, mtime } }`

Erros comuns
- 400: parâmetros ausentes/invalidos.
- 403: pasta de destino não habilitada.
- 404: arquivo não encontrado.
- 500/502: falhas de geração ou Moonraker.

