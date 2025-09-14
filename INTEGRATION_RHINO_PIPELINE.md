Integração Completa: Rhino G‑Code Processor → gcode-tools (absorção)
===============================================================

Objetivo
- Absorver as funcionalidades do Rhino G‑Code Processor dentro do gcode-tools, permitindo que o usuário:
  - Carregue arquivos MD exportados do Grasshopper (pontos/segmentos) ou envie conteúdo inline.
  - Converta MD → CSV → G-code com controle de fluxo (básico/avançado) e validação.
  - Salve o .gcode diretamente nas pastas habilitadas do gcode-tools.
  - Visualize (Plotly/WebGL), envie e imprima via Moonraker a partir da mesma UI.

Resumo de Arquitetura Alvo
- Backend (FastAPI):
  - Novo submódulo: `gcode_tools.generator` com:
    - `converter.py` (MD → CSV): conversão dos arquivos do Grasshopper.
    - `config_printer.py`: leitura/valid. de `printer_config.yaml` (PyYAML).
    - `flow_advanced.py`: suavização/planejamento/lookahead de fluxo (port do algoritmo atual).
    - `generator.py`: geração de G-code (básico + integração com fluxo avançado) e validação.
  - Endpoints REST:
    - `POST /api/generator/rhino`: executa pipeline e escreve o .gcode na pasta de destino.
    - Opcional: `GET /api/generator/jobs/:id` (assíncrono), `GET /api/generator/presets`.
- Configuração:
  - `./.gcode-tools.json` mantém runtime (pastas, Moonraker, UI). 
  - `printer_config.yaml` continua como fonte da geração (parâmetros de impressão/material/flow/klipper). 
  - UI permite escolher/editar o caminho do `printer_config.yaml` (ou fazer upload) e alternar “Fluxo avançado”.
- UI (Jinja + Tailwind):
  - Modal “Gerar G-code (Grasshopper)” com seleção de arquivos MD (pontos/segmentos), destino (pasta habilitada), flags (primeira camada, fluxo avançado), config YAML.
  - Após gerar, força refresh da lista e seleciona o novo arquivo.

Dependências
- Backend: adicionar `numpy` e `PyYAML` ao `pyproject.toml` do gcode-tools.
  - numpy: cálculos/array; PyYAML: leitura de `printer_config.yaml`.
  - (Opcional) pytest para testes básicos do pipeline integrado.

Modelo de Dados (entrada/saída)
- Input (JSON `POST /api/generator/rhino`):
  - `points_md`: caminho absoluto válido OU conteúdo inline (string) do MD de pontos.
  - `segments_md`: caminho absoluto válido OU conteúdo inline (string) do MD de segmentos.
  - `printer_config`: caminho YAML opcional; se ausente, usar padrão configurado no app.
  - `output_name`: nome do arquivo .gcode de saída.
  - `target_folder`: pasta de destino (deve estar em `enabled_folders`).
  - `first_layer_only` (bool), `advanced_flow` (bool).
- Output (JSON): `{ ok, file: { path, name, size, mtime }, logs? }`.

Fluxo do Pipeline Integrado
1) Normalizar entradas: gravar conteúdos inline (se houver) em temporários; validar paths e extensões.
2) Converter MD → CSV: replicar lógica do conversor (regex para pontos e numeração para segmentos) sem dependências externas.
3) Carregar config da impressora (YAML): validar faixas e preencher defaults.
4) Gerar G-code:
   - Modo básico: cálculo de extrusão a partir de `layer_height`, `line_width`, etc.
   - Modo avançado: aplicar `flow_advanced` (suavização/lookahead/ajustes por cantos/velocidade dinâmica).
   - Incluir cabeçalho e comandos Klipper (M83, SET_PRESSURE_ADVANCE, SET_VELOCITY_LIMIT, macros START/END).
5) Validar G-code: checagens simples (comentário de geração, limites, extrusão por movimento, build area).
6) Escrever em `target_folder/output_name.gcode`. Retornar metadados.

Endpoints (detalhe)
- `POST /api/generator/rhino`
  - Auth: não aplicável (local). Sanitizar paths e limitar tamanho (ex.: 8–16 MB).
  - Timeout: 120s síncrono; se exceder, cair para tarefa assíncrona (futuro).
  - Erros: 400 (input inválido), 403 (pasta não habilitada), 500 (falha na geração); mensagens claras.

UI (detalhe)
- Modal:
  - Inputs: file pickers (ou textareas) para pontos/segmentos MD, seletor de pasta (das `enabled_folders`), nome do arquivo, checkbox “Primeira camada”, toggle “Fluxo avançado”, campo para caminho do `printer_config.yaml` (ou escolha via file picker/upload simples).
  - Botões: “Gerar”, “Cancelar”. Durante execução, spinner e logs curtos.
  - Ao concluir: toast de sucesso, seleciona arquivo gerado e chama `renderCurrent()`.

Validações & Segurança
- Paths: permitir somente dentro do usuário e negar `..`. 
- Folders: verificar `target_folder ∈ enabled_folders`.
- Upload: limitar tamanho e extensões .md/.yaml; remover temporários.
- Sanitizar `output_name` (somente `[A-Za-z0-9_.-]`).

Desempenho & Escalonamento
- MVP síncrono: suficiente para entradas típicas.
- Futuro: mover execução para thread/queue e expor `/api/jobs` com progresso (etapas 1–4) e logs.

Plano de Entrega (fases)
1) Base (MVP)
   - Adicionar dependências (numpy, PyYAML).
   - Implementar `gcode_tools/generator/{converter.py, config_printer.py, generator.py, flow_advanced.py}` (port do necessário).
   - Endpoint `POST /api/generator/rhino` (síncrono).
   - UI: modal simples para inputs e gatilho do endpoint.
2) UX & Robustez
   - Barra de progresso/logs; validações extras; presets de config rapidamente reutilizáveis.
   - Testes unitários para conversor e blocos de geração (cobrir casos simples).
3) Jobs Assíncronos (opcional)
   - Executor em thread/queue, polling e cancelamento.

Mapeamento de Configurações (unificação)
- `printer_config.yaml` permanece como fonte dos parâmetros de geração do G‑code.
- `.gcode-tools.json` mantém runtime (pastas, Moonraker, presets, renderer, etc.).
- UI pode oferecer campo “Caminho do YAML” + botão “Testar/Validar” que mostra um sumário (nozzle, bed, PA, etc.).

Riscos / Pontos de Atenção
- Diferenças de versão (numpy/PyYAML) — simples de atender no pyproject do gcode-tools.
- macro START/END do Klipper devem existir; documentar na UI.
- Dados MD inconsistentes (contagens diferentes) — já há validações e mensagens.

Checklist Técnico
- [ ] Adicionar deps no `pyproject.toml` do gcode-tools.
- [ ] Criar submódulo `gcode_tools.generator` com as 4 unidades citadas.
- [ ] Implementar endpoint e validações.
- [ ] Criar modal UI e integrar ao fluxo atual.
- [ ] Smoke test com `pontos_amostra.md` e `segmentos_amostra.md`.

Conclusão
- Absorver o pipeline no gcode-tools centraliza a experiência: geração, visualização e impressão no mesmo app. O MVP proposto é simples de implementar e evolui facilmente para um modelo assíncrono com melhor UX.

