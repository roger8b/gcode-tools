GCode Tools (Web)
=================

Aplicação web em FastAPI para visualizar G-code em 3D (Plotly/WebGL), gerenciar diretórios com arquivos e enviar para Klipper (Moonraker). Agora inclui um pipeline genérico de geração de G-code a partir de arquivos Markdown (pontos/segmentos) — totalmente integrado à UI.

Principais recursos
- Visualização 3D: Plotly ou WebGL (padrão), com vistas rápidas (Topo/Frente/Isométrico), qualidade ajustável, corte até camada e escala Z.
- Gestão de arquivos: múltiplas pastas, habilitação por pasta e listagem por data de modificação.
- Envio/Impressão: integração com Moonraker (upload, iniciar, pausar, continuar, cancelar), presets de aquecimento, macro de Home e modo Keep Warm.
- Geração de G-code: conversão de MD→CSV→G-code com opções de “Primeira camada apenas” e “Fluxo avançado”, persistindo padrões na configuração.

Requisitos
- Python 3.12+
- uv (gerenciador de pacotes)

Instalação
- Dentro da pasta `gcode-tools`, execute: `uv sync`

Como executar (Web)
- `uv run gcode-tools-web`
- Acesse: `http://127.0.0.1:8000/`

Uso rápido
- Selecione uma pasta de G-code em Configurações (⚙️) e salve.
- Escolha um arquivo na lista esquerda para visualizar em 3D.
- Use os botões Upload/Imprimir para enviar via Moonraker (configure URL/API Key nas Configurações).
- Para gerar G-code a partir de MD: clique na chave inglesa (Gerar), preencha pontos/segmentos e o destino, e clique em Gerar.

Configuração local
- Arquivo `./.gcode-tools.json` na raiz do projeto. Campos principais:
  - `folders`, `enabled_folders`: gerenciamento de diretórios.
  - `klipper_url`, `klipper_api_key`: integração Moonraker.
  - `home_macro`, `presets`: ajustes rápidos (HOME, aquecimento com M104/M109/M140/M190).
  - `renderer`: `webgl` (padrão) ou `plotly`.
  - `generator_defaults`: caminhos/flags padrão para a geração de G-code.

Visualização 3D
- Travel em cinza; extrusão colorida por faixas de velocidade (mm/s).
- WebGL: câmera com órbita (arraste), pan (Shift+arraste) e zoom (roda). Plotly permanece disponível como opção.
- Altura do viewer é adaptativa à janela para evitar rolagem.

Integração com Klipper (Moonraker)
- Upload: `/server/files/upload` (root `gcodes`).
- Imprimir: `/printer/print/start` com fallback `gcodes/filename`.
- Aquecimento: `/api/heat` troca entre M10x/M19x conforme `wait`.
- Home: `/api/home` executa macro configurada (ex.: `HOME`).
- Status: `/api/status` retorna temperaturas, progresso e ETA estimado.

Geração de G-code (MD → G-code)
- Endpoint: `POST /api/generator` e modal “Gerar G-code”.
- Entradas: `points_md`, `segments_md` (caminhos de arquivo MD existentes), `printer_config` (YAML inline ou caminho), `target_folder`, `output_name`, `first_layer_only`, `advanced_flow`.
- Saída: metadados do arquivo gerado e seleção automática na UI.

Gerar (rápido) na sidebar
- Na coluna esquerda, informe os caminhos de Pontos/Segmentos (MD) e ajuste “Primeira camada apenas” e “Fluxo avançado”.
- Usa a primeira pasta habilitada como destino e `output_name`/`printer_config` de `generator_defaults`.

Documentação
- Consulte a pasta `docs/` para guias detalhados:
  - `docs/instalacao.md`: instalação e execução.
  - `docs/configuracao.md`: `.gcode-tools.json`, Moonraker, presets e renderer.
  - `docs/uso.md`: navegação, visualização, aquecimento e geração.
  - `docs/api.md`: endpoints e parâmetros.
  - `docs/pipeline_geracao.md`: fluxo de MD→CSV→G-code e exemplos.
  - `docs/troubleshooting.md`: problemas comuns e soluções.

Desenvolvimento
- Servidor com reload: `uv run gcode-tools-web`
- UI em `templates/`; backend em `src/gcode_tools/web_app.py` e gerador em `src/gcode_tools/generator/`.

Notas
- Renderer padrão é WebGL; altere em Configurações se preferir Plotly.
- A UI e a API não dependem do Rhino/Grasshopper, embora formatos de MD gerados por eles sejam suportados.
