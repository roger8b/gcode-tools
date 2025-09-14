Pipeline de Geração (MD → G-code)
=================================

Visão geral
- O pipeline integrado converte arquivos Markdown de pontos e segmentos em G-code. É acessível pela UI (modal “Gerar G-code”) e pelo endpoint `POST /api/generator`.

Entradas
- `points_md`: caminho de arquivo MD de pontos (obrigatório; não aceita conteúdo inline).
- `segments_md`: caminho de arquivo MD de segmentos (obrigatório; não aceita conteúdo inline).
- `printer_config`: YAML com parâmetros da impressora (caminho ou conteúdo inline).
- `target_folder`: pasta destino (precisa estar habilitada nas Configurações).
- `output_name`: nome do `.gcode` a ser gerado.
- `first_layer_only`: se verdadeiro, limita a primeira camada.
- `advanced_flow`: ativa o fluxo avançado (suavização/lookahead/ajustes).

Comportamento
1) Normalização: caminhos relativos são resolvidos a partir da raiz do projeto. Para `printer_config`, conteúdo inline pode ser materializado em arquivo temporário.
2) Conversão: MD → CSV (interno). Validações para CSV vazio e contagens inconsistentes.
3) Configuração: YAML parseado com PyYAML; defaults aplicados quando necessário.
4) Geração: escreve G-code com comandos de inicialização, extrusão relativa (M83) e ajustes conforme config.
5) Limpeza: temporários são removidos ao final.

Saída
- Arquivo `.gcode` em `target_folder/output_name`, com metadados retornados na resposta da API. A UI atualiza a lista e seleciona o novo arquivo.

Defaults
- `generator_defaults` em `.gcode-tools.json` preenche o modal com caminhos/flags padrão. Ajuste-os nas Configurações ou edite o JSON.

Erros comuns
- Caminhos inválidos ou pastas de destino não habilitadas ⇒ 400/403.
- YAML inválido ⇒ use um YAML simples válido, sem âncoras/refs.
- CSV vazio após conversão ⇒ verifique se os MDs têm dados e formato esperado.

Referência interna
- Código do pipeline: `src/gcode_tools/generator/` (converter, config_printer, basic_generator, advanced_flow_control, pipeline).
- Documento de integração: `INTEGRATION_RHINO_PIPELINE.md` (resumo arquitetural e decisões de integração).
