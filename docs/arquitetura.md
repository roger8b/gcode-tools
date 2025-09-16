# Arquitetura Detalhada do GCode Tools

Este documento aprofunda a arquitetura do GCode Tools, detalhando o design, a interação entre componentes e as decisões tecnológicas.

## 1. Filosofia de Design

A arquitetura do GCode Tools segue três princípios práticos:

1.  **Separação de responsabilidades (SoC):** Componentes com papéis claros. O `gcode_parser` foca em parsing/estatísticas; o `moonraker_client` encapsula chamadas HTTP ao Moonraker; o `web_app` orquestra UI/API/WS; o módulo `generator` concentra a geração de G-code.
2.  **Contratos de API simples e consistentes:** A comunicação frontend↔backend usa JSON direto com validações explícitas e códigos HTTP adequados. O projeto não usa modelos Pydantic neste momento; os contratos são documentados e mantidos por convenção (com possibilidade de adoção futura de `response_model`).
3.  **Assíncrono onde importa:** A aplicação mistura rotas síncronas e assíncronas. O relay WebSocket para status do Moonraker roda em `asyncio`; chamadas HTTP ao Moonraker usam `requests` (síncrono). Essa escolha equilibra simplicidade com responsividade suficiente para o caso de uso atual.

## 2. Diagrama de Interação de Componentes

O diagrama abaixo ilustra como os principais componentes se comunicam:

```
 [ Frontend (Browser) ]
         |
 (HTTP: /api/files, /api/segments, /api/send, /api/generator, ...)
         |
         v
 [ web_app.py (FastAPI: Orquestrador) ]
         |\
         | \--(Parsing G-code)------> [ gcode_parser.py ]
         |  \
         |   \-(Gerar G-code)------> [ generator/pipeline.py ]
         |    \
         |     \-(Config persist.)--> [ config.py ] -> [ .gcode-tools.json ]
         |
         \----(HTTP Moonraker)-----> [ moonraker_client.py ] --HTTP--> [ Moonraker ]

 [ Relay WS (no web_app.py) ] --WebSocket→ [ Moonraker ]
         |                              (subscribe: print_stats, display_status, extruder, heater_bed)
         |-- push JSON → [ /ws/status ] → Frontend (server‑push)
         '-- cache → [ /api/status ] (snapshot)
```

## 3. Aprofundamento dos Componentes

### Backend: orquestração no `web_app.py`

- Roteia UI (Jinja2 templates) e API REST, traduzindo requisições em ações e consolidando respostas JSON. Erros de validação retornam `400/403/404`; falhas em Moonraker retornam `502` com mensagem.
- Implementa cache de segmentos `_SEG_CACHE` para visualização (chaveado por caminho+mtime+parâmetros) e binning por velocidade para colorização.
- Expõe WebSocket `/ws/status` com server‑push de status da impressora via relay (ver seção 4); `/api/status` usa o último snapshot em cache.
- Gerencia Keep Warm via `KeepWarmManager` (thread), expondo `/api/keepwarm` e incluindo o status em `/ws/status`/`/api/status`.

### Frontend: cliente fino (templates + JS)

-   O frontend é intencionalmente simples ("thin client"). Ele não contém lógica de negócio. Seu estado é um reflexo direto das respostas da API do backend.
-   **Fluxo de Estado:**
    1.  Ao carregar, o frontend busca a configuração (`/api/config`) e a lista de arquivos (`/api/files`).
    2.  A UI é renderizada com base nesses dados.
    3.  Qualquer ação do usuário (ex: mudar a qualidade da visualização) dispara uma nova chamada à API.
    4.  A UI é atualizada com a resposta, mantendo o ciclo.
- A lógica de negócio permanece no backend; o frontend consome contratos estáveis. Isso facilita substituição futura do cliente (p. ex., app desktop) sem alterar o servidor.

### Contratos de dados (sem Pydantic por ora)

- As rotas lidam com `dict` diretamente, validando e normalizando campos manualmente. Principais contratos:
  - `GET /api/segments`: retorna `travel`, `bins` (por faixas de velocidade), `bin_edges`, `stats` (comprimento extrusão/deslocamento, camadas, vmin/vmax) e metadados do arquivo.
  - `GET /api/status` e WS `/ws/status`: `configured`, `online`, `state`, `filename`, `progress`, `duration_seconds`, `eta_seconds`, `tool`/`bed` (`actual`/`target`), `keepwarm`.
  - `POST /api/generator`: recebe `points_md`, `segments_md`, `target_folder`, `output_name`, `first_layer_only`, `advanced_flow`, `printer_config` (YAML inline ou caminho). Responde com metadados do arquivo gerado.
  - `GET/POST /api/config`: campos de configuração persistidos (ver seção 5).
  - Adoção de `response_model` Pydantic é um caminho de evolução para endurecer contratos.

## 4. Comunicação assíncrona e relay de status

- O relay de status (`MoonrakerRelay`) conecta‑se ao WebSocket do Moonraker (com `websockets`), assina `printer.objects.subscribe` para `print_stats`, `display_status`, `extruder`, `heater_bed` e:
  - Mescla updates parciais em um snapshot interno.
  - Transmiste o payload normalizado para clientes via `/ws/status` (server‑push).
  - Mantém `last_status` em cache para respostas imediatas e para `GET /api/status` quando disponível.
- TLS: para `wss://` em ambientes LAN, aceita certificados autoassinados (contexto não verificado). Em produção, recomenda‑se um contexto com CA válida ou um toggle de verificação.
- As rotas HTTP permanecem majoritariamente síncronas; chamadas a Moonraker usam `requests`. Isso simplifica a base mantendo boa responsividade graças ao offload do streaming de status para o relay WS.

## 5. Estado e configuração

- `.gcode-tools.json` é a fonte de verdade da configuração. O `config.py` usa um `dataclass` (`Config`) para manipular os campos e persistir como JSON (mesclando `extra` para forward‑compatibility).
- Campos principais: `folders`, `enabled_folders`, `klipper_url`, `klipper_api_key`, `home_macro`, `presets` (label/tool/bed/wait), `renderer` (`webgl`/`plotly`), `generator_defaults` (paths e flags), além de `extra` para chaves desconhecidas.
- `POST /api/config` normaliza presets e generator defaults, valida renderer e salva num único fluxo.

## 6. Visualização 3D e performance
- O endpoint `GET /api/segments` lê e segmenta G-code, com:
  - Decimação configurável (`decimate`), opção de ocultar travels (`travel=0/1`), limite de camadas (`max_layers`).
  - Binning por velocidade para extrusão (10 faixas) e série separada para travels.
  - Cache `_SEG_CACHE` por caminho+mtime+parâmetros para evitar reprocessamento.
- Renderers: WebGL (padrão) e Plotly (opcional), configuráveis via `renderer`.

## 7. Geração de G-code (MD → G‑code)
- Pipeline em `generator/pipeline.py`:
  1) Converte `points_md` e `segments_md` para CSV temporários.
  2) Carrega dados e gera G‑code via `BasicGCodeGenerator` (com ou sem fluxo avançado).
  3) Limpa arquivos temporários e retorna metadados do `.gcode` final.
- `POST /api/generator` aceita caminhos de arquivo para MD; `printer_config` pode ser caminho ou YAML inline (persistido temporariamente quando inline).
- Opções: `first_layer_only` e `advanced_flow` expostas na UI (sidebar) e persistíveis nos defaults.

## 8. Keep Warm
- `KeepWarmManager` roda em thread dedicada com lock/flag. Quando ativo, reforça periodicamente temperaturas (M104/M140) até o tempo expirar.
- API: `GET /api/keepwarm` (status), `POST /api/keepwarm` (ativar/desativar). Status incluído em `/ws/status` e `/api/status`.

## 9. Integração Moonraker
- Cliente HTTP (`moonraker_client.py`): `upload_gcode`, `start_print`, `send_gcode_script`, `cancel_print`, `pause_print`, `resume_print`, `query_printer_objects` (inclui `display_status` para `progress`).
- O frontend nunca acessa o Moonraker diretamente; todo tráfego passa pelo backend (HTTP) e relay (WS) para segurança e simplicidade de CORS.

## 10. Segurança e limites
- API key: enviada via header `X-Api-Key` nas chamadas HTTP ao Moonraker quando configurada. O WS relay atual não injeta cabeçalhos (limitação da lib); cenários que exigem autenticação WS podem demandar ajuste futuro.
- TLS WS: `wss://` aceita certificado autoassinado por padrão para favorecer ambientes LAN; tornar isso configurável é recomendado em produção.
- Validações: nomes de arquivo sanitizados (`output_name`), verificação de paths existentes (MD) e habilitação de pastas de destino.

## 11. Evolução sugerida
- Endurecer contratos com Pydantic (`response_model`) e eventuais `Depends` para validação e normalização.
- Tornar verificação TLS do relay configurável (env/config) e, se necessário, suportar headers/autenticação no WS.
- Testes de fumaça para `/api/segments`, `/api/generator`, `/api/config` e `query_printer_objects` com mocks.
- Métricas/telemetria mínima (contagem de conexões WS, cache hits de segmentos) para observabilidade.
