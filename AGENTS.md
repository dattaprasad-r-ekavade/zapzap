# Guia para agentes de manutenção

Antes de alterar o ZapZap, leia `docs/README.md`, `docs/architecture.md`,
`docs/maintenance.md` e a seção pertinente de `docs/testing.md`.

- Preserve comportamento, chaves e valores persistidos; migre explicitamente
  quando uma mudança for inevitável.
- Prefira domínios em `zapzap/core/config/settings/`, componentes
  compartilhados, paleta Qt, `QFont` e `Typography`.
- Mantenha IDs persistidos separados de rótulos traduzidos.
- Audite páginas, backends e plataformas irmãs quando a mudança for transversal.
- Não considere `offscreen` prova de foco, cursor, compositor ou aparência real.
- Não conclua uma alteração estrutural sem atualizar a documentação técnica e
  seus inventários marcados no mesmo conjunto de mudanças.

Antes da entrega, execute:

```bash
python -m unittest discover -s tests -q
python tests/check_unused_code.py --packages-only
python tests/test_documentation_structure.py -v
python -m compileall -q zapzap tests tools run.py
git diff --check
```

Se uma validação não puder ser executada, registre claramente qual foi e por
quê. Consulte `docs/maintenance.md` para validadores específicos de tradução,
AppStream, Flatpak e empacotamento.

## Cursor Cloud specific instructions

Ambiente já provisionado (o update script instala as dependências Python via
`pip`; as bibliotecas de sistema do Qt/WebEngine e o alias `python`→`python3`
ficam no snapshot da VM). Comandos padrão de teste/validação estão acima e em
`docs/testing.md`.

- Rodar o app em desenvolvimento: `python -m zapzap` a partir da raiz. NÃO use
  `python run.py` aqui — ele é o runner Flatpak (`flatpak`/`org.flatpak.Builder`)
  e não se aplica ao checkout local.
- Modo headless (testes/smoke sem tela): prefixe com `QT_QPA_PLATFORM=offscreen`.
  A suíte já força `offscreen` via `tests/qt_test_case.py`.
- Não há GPU na VM. Mensagens do QtWebEngine/Chromium como `WebGL1 blocklisted`,
  `Failed to send GpuControl.CreateCommandBuffer`, `QVulkanInstance: Failed to
  initialize Vulkan` e o aviso de dicionários de spellcheck ausentes são
  esperadas e não indicam falha.
- Para validação gráfica real (foco/cursor/tray/aparência), existe um display X
  em `DISPLAY=:1`; rode `DISPLAY=:1 python -m zapzap`. O app embute o
  `web.whatsapp.com` (tela de QR) e suporta múltiplas contas isoladas — criar uma
  conta em Configurações → Contas não exige login no WhatsApp.

