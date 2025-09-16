# Changelog

Todas as mudanças notáveis deste projeto serão documentadas aqui.

O formato segue "Keep a Changelog" e o projeto pretende aderir ao SemVer.

## [Unreleased]
Nada por enquanto.

## [0.2.0] - 2025-09-16
### Adicionado
- Relay de WebSocket no backend assinando o Moonraker e retransmitindo `/ws/status` para clientes.
- Cache de snapshot de status; `/api/status` servindo a partir do cache.
- Logs do relay WS e suporte a TLS autoassinado para facilitar uso em LAN.
- Painel inline de Keep Warm (tool/bed/minutos) com Apply/Stop.
- Status do Keep Warm integrado em `/ws/status` e `/api/status`.
- “Gerar (rápido)” na sidebar com caminhos de `points_md`/`segments_md` e opções “Primeira camada apenas” e “Fluxo avançado”.
- Responsividade do viewer (altura dinâmica) e ajustes de layout da sidebar.

### Alterado
- WebGL definido como renderer padrão (Plotly permanece opcional).
- Modal de Configurações unificado: salva renderer, Klipper, macro HOME, presets e generator_defaults em um único fluxo.
- Fluxo de geração consolidado na sidebar; inputs exigem caminhos de arquivos (sem colagem inline).
- Merge de notificações parciais do Moonraker para preservar temperaturas e alvos.
- Melhorias de câmera/centragem no renderer WebGL; correções ao alternar renderers.

### Removido
- Página/endpoint POC de WebGL.
- Template/endpoint do modal do gerador (substituído pelo gerador na sidebar).
- Acesso direto do frontend ao Moonraker para status (agora via backend WS/cache).

### Notas de Migração
- Caso scripts/UI dependessem do modal de geração, migrar para o gerador na sidebar e/ou o endpoint `POST /api/generator`.
- Para status em tempo real, consumir `/ws/status` do backend; `/api/status` fornece snapshot consistente.

## [0.1.0]
### Adicionado
- Migração para FastAPI + Jinja2 (saindo de Streamlit) com visualização 3D do G-code.
- Integração Moonraker (upload, iniciar/pausar/retomar/cancelar impressão, presets de aquecimento e macro HOME).
- Parser de G-code com estatísticas, decimação, limite de camadas e toggle de travels; cache de segmentos.
- Renderer WebGL (beta inicial) e Plotly com controles de câmera; modal de Configurações.
- Arquivo `.gcode-tools.json` para persistir pastas, Klipper, presets e preferências de renderer.
- Documentação inicial em `docs/` e README com instruções de instalação/uso.

[Unreleased]: https://github.com/roger8b/gcode-tools/compare/v0.2.0...HEAD
[0.2.0]: https://github.com/roger8b/gcode-tools/compare/v0.1.0...v0.2.0
