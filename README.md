GCode Tools (Web)
=================

Aplicação web em FastAPI para visualizar G-code em 3D (Plotly JS), gerenciar diretórios com arquivos, e enviar para Klipper (Moonraker).

Requisitos
- Python 3.12+
- uv (gerenciador de pacotes)

Instalação
- Dentro da pasta `gcode-tools`, as dependências já estão no `pyproject.toml`. Se precisar reinstalar: `uv sync`

Como executar (Web)
- `uv run gcode-tools-web`
- Acesse: `http://127.0.0.1:8000/`

Uso
- Coluna esquerda: lista os arquivos `.gcode`/`.gco`/`.nc` dos diretórios habilitados.
- Coluna direita: toolbar (Atualizar, Enviar, Enviar e Iniciar), nome do arquivo, visualizador 3D e chips de estatísticas.
- Botão de configurações (⚙️) no topo abre o modal de tela inteira:
  - Diretórios: adicionar, habilitar/desabilitar e remover.
  - Klipper: configurar `klipper_url` e `klipper_api_key` (opcional). Salve e feche.
- Footer: barra de ferramentas de ajustes da impressora (presets configuráveis e macro Home).

Configuração local
- Arquivo `./.gcode-tools.json` na raiz do projeto. Exemplo:
  ```json
  {
    "version": 1,
    "folders": ["/caminho/um", "/caminho/dois"],
    "enabled_folders": ["/caminho/um"],
    "klipper_url": "http://192.168.0.122:4040",
    "klipper_api_key": "opcional"
  }
  ```

Integração com Klipper (Moonraker)
- Envio: botão “Enviar” faz upload para `root=gcodes` (`/server/files/upload`).
- Início de impressão: “Enviar e Iniciar” chama `/printer/print/start` com `filename` (faz fallback `gcodes/filename`).
- Pré‑cheque: a UI valida `klipper_url` e abre o modal de configurações se estiver faltando.
- Aquecimento: endpoint `/api/heat` envia script G-code (M104/M140 ou M109/M190 se `wait=true`). A UI cria botões para cada preset configurado.
 - Home: endpoint `/api/home` envia a macro configurada (ex.: `HOME`); UI tem botão “Home”.

Visualização 3D
- Travel (não‑extrusão) em cinza.
- Extrusão por velocidade (bins em mm/s) com paleta Turbo; legenda horizontal mostra as faixas.
- Área adaptativa (≈60% da altura da janela); reage ao resize.

CLI
- `uv run gcode-tools` mostra instruções de uso.

Desenvolvimento
- Servidor com reload: `uv run gcode-tools-web`
- Templates em `templates/` (baseados no mock). Código do servidor em `src/gcode_tools/web_app.py`.

Observação
- Toda a configuração antiga em Streamlit foi removida. A interface segue o mock e roda via FastAPI + Jinja2 + Plotly JS.
