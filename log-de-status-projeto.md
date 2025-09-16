# Log de Status do Projeto — GCode Tools (Web)

## Visão Geral
- Objetivo: Aplicação web em FastAPI para visualizar G-code em 3D (WebGL/Plotly), gerenciar arquivos locais e integrar com Klipper/Moonraker (upload/impressão). Inclui pipeline genérico para gerar G‑code a partir de arquivos Markdown.
- Entradas CLI: `gcode-tools` (CLI) e `gcode-tools-web` (servidor) via `pyproject.toml`.
- Documentação: pasta `docs/` cobre instalação, uso, API, configuração e pipeline de geração.

## Arquitetura
- Backend (`src/gcode_tools/`):
  - `web_app.py`: FastAPI + Jinja2; endpoints de UI e API; relay de WebSocket com Moonraker; cache de status; gerência de “Keep Warm”.
  - `moonraker_client.py`: cliente HTTP para upload, iniciar/pausar/retomar/cancelar impressão, ajustar temperaturas e consultar status.
  - `gcode_parser.py`: parser de G-code e cálculo de estatísticas/segmentos para visualização.
  - `generator/`: pipeline de geração MD→G‑code (`pipeline.py`, conversores e utilitários).
- UI (`templates/`): `main.html` (viewer + sidebar + configurações). Modal de gerador removido; fluxo consolidado na sidebar.
- Configuração: `.gcode-tools.json` na raiz armazena pastas, estado habilitado, `klipper_url`, `klipper_api_key`, `home_macro`, `presets`, `renderer`, `generator_defaults`.

## Fluxos Principais
- Visualização 3D: extrusão colorida por velocidade, travels em cinza; WebGL padrão (Plotly opcional); qualidade (decimation), limite de camadas e toggle de travel.
- Gestão de arquivos: múltiplas pastas, habilitação por pasta, listagem por data (recentes primeiro).
- Envio/Impressão (Moonraker): upload para `gcodes/`, iniciar impressão, presets de aquecimento (M10x/M19x), macro HOME.
- Geração MD→G‑code: endpoint `POST /api/generator`; inputs por caminho de arquivo para `points_md` e `segments_md`; opções “Primeira camada apenas” e “Fluxo avançado”; destino e nome conforme `generator_defaults`.
- Status em tempo real: backend assina WS do Moonraker, mescla notificações parciais e retransmite para clientes em `/ws/status`; `/api/status` usa snapshot em cache.
- Keep Warm: painel inline para aplicar/encerrar aquecimento por minutos; status integrado ao `/ws/status` e `/api/status`.

## Histórico Recente de Commits (resumo)
- 6f4637f: keepwarm(ws): inclui status do keepwarm em `/ws/status` e `/api/status`; remove polling; UI atualiza via WS e tick local quando ativo.
- 26e62bc: ws(relay): merge de updates parciais para preservar temperaturas/alvos; payload a partir do snapshot mesclado.
- 3a84578: ws(relay): remove `extra_headers` para compatibilidade; nota sobre API key.
- f7c5459: ws(relay): logging e aceitação de TLS autoassinado para `wss` do Moonraker.
- c94c01d: ws(relay): backend assina WS e transmite `/ws/status`; `/api/status` usa cache; frontend não acessa Moonraker diretamente.
- dd38c03: ux(keep-warm): painel inline (tool/bed/minutos) com Apply/Stop.
- 5b61028, 3c49671: poc(ws): adiciona indicativo de modo de status; cliente WS com fallback em polling.
- 8a65a09, 6339ff0, 6438a64: docs e README atualizados para fluxo de gerador na sidebar e layout adaptativo.
- 93071f8, d2e764f, 2e71cf7: remove POCs/rotas de WebGL e modal do gerador; consolidação na UI principal.
- d180ac9, 5e6d92a, 82b99f8: unifica configurações; `renderer`, Moonraker e presets salvos via `/api/config`.
- 384ceb0: refactor: generaliza pipeline (remove “Rhino” do naming); endpoint `/api/generator`.
- d2a371b: feat(generator): integra pipeline “Rhino” internamente; endpoint inicial `/api/generator/rhino` e modal.
- 41ee331 → 3786000: introduz WebGL, controles de câmera, correções e torna padrão.
- f4ee65e, 8f325ea, 19def68: melhorias de render, centragem e troca de renderer.
- 8f1aff5: migração para FastAPI/Jinja2; remoção de Streamlit; integração Moonraker; modal de configurações.

## Tendências e Boas Práticas
- Consolidação da UI: remoção de POCs e modais após amadurecimento; gerador unificado na sidebar.
- Robustez do status: adoção de WS com snapshot em cache e merge de parciais para consistência e menor carga.
- Configuração centralizada: único modal/endpoint para renderer, Moonraker e presets.
- Documentação alinhada: `docs/` e README atualizados conforme mudanças.

## Pontos de Atenção
- TLS (WS do Moonraker): aceitação de certificados autoassinados é útil em LAN, mas avaliar toggle para produção (verificação opcional via env/config).
- `pyproject.toml`: `description` está placeholder; sugerido ajustar para melhor distribuição.
- Testes automatizados: não há suíte visível; considerar smoke tests para parser, pipeline e endpoints críticos.
- Validações do gerador: reforçar mensagens e limites (tamanho/paths) nas entradas de arquivos Markdown.

## Próximos Passos Sugeridos
- Adicionar flag/variável de ambiente para controlar verificação de TLS no WS do Moonraker.
- Documentar Keep Warm em `docs/uso.md`/`docs/api.md` (parâmetros e status via WS/API), se ainda não detalhado.
- Criar `CHANGELOG.md` com releases lógicas (ex.: migração WS, gerador na sidebar, WebGL default).
- Introduzir testes mínimos: parsing de G-code, `/api/segments`, `/api/generator` com fixtures simples e `/api/config` round‑trip.

## Referências
- Backend: `src/gcode_tools/web_app.py`, `src/gcode_tools/moonraker_client.py`, `src/gcode_tools/gcode_parser.py`, `src/gcode_tools/generator/`.
- UI: `templates/main.html`.
- Docs: `docs/instalacao.md`, `docs/uso.md`, `docs/configuracao.md`, `docs/api.md`, `docs/pipeline_geracao.md`, `docs/troubleshooting.md`.
- Execução: `uv run gcode-tools-web` → `http://127.0.0.1:8000/`.

## Comandos Úteis
```bash
# Instalação
uv sync

# Rodar servidor com reload
echo "Abrir em http://127.0.0.1:8000/" && uv run gcode-tools-web

# Ver últimos commits
git log --oneline -n 20
```
