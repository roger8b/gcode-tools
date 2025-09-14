Uso da Interface
================

Layout
- Lado esquerdo: lista de arquivos `.gcode`/`.gco`/`.nc` das pastas habilitadas (com rolagem própria) e um box “Gerar G-code (rápido)”.
- Lado direito: controles, visualizador 3D (altura adaptativa), metadados e chips com estatísticas.
- Topo: botões de Configurações (⚙️) e Gerar (chave inglesa).
- Rodapé: status da impressora e botões de presets e HOME.

Visualizador 3D
- Vistas rápidas: Topo, Frente, Isométrico.
- Qualidade: define amostragem (decimação) para performance.
- Até camada: limita o desenho até determinada altura (aproximado por Z distinto).
- Escala Z: multiplica Z para facilitar análise visual de camadas.
- Cores:
  - Travel (não-extrusão) em cinza.
  - Extrusão colorida por faixas de velocidade (mm/s).

WebGL vs Plotly
- WebGL (padrão):
  - Órbita: arraste com o mouse.
  - Pan: Shift + arraste.
  - Zoom: roda do mouse.
- Plotly: opção alternativa disponível em Configurações.

Envio/Impressão (Moonraker)
- Upload: envia o arquivo selecionado para `gcodes/`.
- Imprimir: faz upload e inicia a impressão.
- Presets: disparam M104/M140 (ou M109/M190 se “Aguardar” estiver marcado no preset) com as temperaturas definidas.
- HOME: envia a macro definida em Configurações (ex.: `HOME`).

Gerar G-code (MD → G-code)
- Abra o modal (chave inglesa) e forneça:
  - Pontos (MD) e Segmentos (MD): caminho de arquivo no sistema.
  - Pasta de destino: deve estar habilitada nas Configurações.
  - Nome do arquivo de saída (.gcode).
  - Primeira camada apenas: limita a geração à primeira camada.
  - Fluxo avançado: ativa heurísticas de suavização/ajuste de fluxo.
  - Config da impressora (YAML): caminho ou conteúdo inline.
- Ao concluir, o arquivo gerado é selecionado automaticamente na lista.

Gerar G-code (rápido, na sidebar)
- Na coluna esquerda, preencha os caminhos de Pontos (MD) e Segmentos (MD).
- Marque/desmarque “Primeira camada apenas” e “Fluxo avançado”.
- Clique em “Gerar”. O app usa a primeira pasta habilitada como destino e `output_name`/`printer_config` de `generator_defaults`.
- Após gerar, a lista é atualizada e o arquivo fica selecionado automaticamente.

Usabilidade em telas menores
- A lista de G-code rola dentro do próprio menu esquerdo; o box rápido permanece visível.
- O visualizador 3D ajusta a altura para evitar rolagem vertical da página.
