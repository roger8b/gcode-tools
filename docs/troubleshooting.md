Solução de Problemas
====================

Visualização não aparece ou falha
- Verifique se o arquivo G-code é válido e foi carregado com sucesso (chips/metadata na UI).
- Troque o renderizador em Configurações (Plotly ↔ WebGL) e tente novamente.
- Reduza a qualidade (decimação) para grandes arquivos.

Moonraker offline ou erro 502
- Confirme `klipper_url` e `klipper_api_key` em Configurações.
- Acesse o Moonraker no navegador para checar disponibilidade.
- Mensagens de erro da API são propagadas no toast da UI.

Geração falha (500)
- Revise se `points_md` e `segments_md` existem ou se o conteúdo inline está completo.
- Confira `printer_config` (YAML válido). Simplifique para chaves/valores básicos.
- Garanta que `target_folder` esteja habilitada em Configurações.

CSV vazio após conversão
- Revise o formato dos arquivos MD (pontos/segmentos). Use os samples de `rhino_gcode_processor/data/samples` como referência.

Nome de arquivo inválido
- `output_name` aceita apenas `[A-Za-z0-9_.-]`.

Renderer “centralizado” incorretamente
- Use as vistas rápidas (Topo/Frente/Isométrico) após carregar o arquivo.
- Ajuste a escala Z para facilitar inspeção.

