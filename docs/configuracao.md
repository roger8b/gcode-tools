Configuração
============

Arquivo `.gcode-tools.json`
- Gerado na raiz de `gcode-tools` após salvar configurações pela UI.
- Campos principais:
  - `version` (int): versão do schema.
  - `folders` (string[]): pastas conhecidas de G-code.
  - `enabled_folders` (string[]): subconjunto de `folders` visível na UI.
  - `klipper_url` (string): endereço do Moonraker, ex.: `http://192.168.0.122:4040`.
  - `klipper_api_key` (string): API key (opcional), conforme configuração do Moonraker.
  - `home_macro` (string): macro de homing (ex.: `HOME`).
  - `presets` (array): lista de presets `{label, tool?, bed?, wait?}`.
  - `renderer` (string): `webgl` (padrão) ou `plotly`.
  - `generator_defaults` (objeto): defaults para o modal de geração.

Exemplo
```
{
  "version": 1,
  "folders": ["/caminho/um", "/caminho/dois"],
  "enabled_folders": ["/caminho/um"],
  "klipper_url": "http://192.168.0.122:4040",
  "klipper_api_key": "opcional",
  "home_macro": "HOME",
  "presets": [{"label":"PLA 220/60","tool":220,"bed":60,"wait":false}],
  "renderer": "webgl",
  "generator_defaults": {
    "points_md": "../rhino_gcode_processor/data/samples/pontos_amostra.md",
    "segments_md": "../rhino_gcode_processor/data/samples/segmentos_amostra.md",
    "printer_config": "../rhino_gcode_processor/printer_config.yaml",
    "output_name": "sample_output.gcode",
    "first_layer_only": false,
    "advanced_flow": true
  }
}
```

Menu de Configurações (unificado)
- A janela de configurações reúne Visualização (renderer), Klipper, Diretórios, Ajustes (HOME e presets) e agora os defaults do Gerador.
- Um único botão Salvar persiste tudo em `.gcode-tools.json`.

Renderizador
- O app suporta dois renderizadores no visualizador 3D:
  - `webgl` (padrão): alto desempenho, câmera com órbita/pan/zoom.
  - `plotly`: versão Plotly com traços 3D e câmera integrada.
- A seleção é feita em Configurações e persistida em `renderer`.

Moonraker (Klipper)
- `klipper_url` e `klipper_api_key` são usados para upload e controle de impressão.
- Presets de temperatura enviam M104/M140 (ou M109/M190 se `wait=true`).
- `home_macro` define o comando enviado pelo botão “Origem”.

Generator Defaults
- Padrões usados para pré-preencher o modal “Gerar G-code” e o gerador rápido da sidebar.
- Campos: `points_md`, `segments_md` (caminhos), `printer_config` (caminho ou YAML inline), `output_name`, `first_layer_only`, `advanced_flow`.
