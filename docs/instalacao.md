Instalação e Execução
=====================

Requisitos
- Python 3.12+
- uv (gerenciador de pacotes)

Instalar dependências
1) Entre na pasta `gcode-tools`.
2) Execute: `uv sync`

Executar o servidor web
- Com reload para desenvolvimento: `uv run gcode-tools-web`
- URL: `http://127.0.0.1:8000/`

Primeiros passos
- Abra as Configurações (ícone de engrenagem no topo).
- Adicione uma pasta de G-code e habilite-a.
- (Opcional) Preencha `klipper_url` e `klipper_api_key` para habilitar upload/impressão.

CLI
- `uv run gcode-tools` exibe instruções de uso da linha de comando.

