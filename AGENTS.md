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

Environment is already provisioned (the update script installs the Python
dependencies via `pip`; the Qt/WebEngine system libraries and the
`python`→`python3` alias live in the VM snapshot). Standard test/validation
commands are listed above and in `docs/testing.md`.

- Run the app in development: `python -m zapzap` from the repo root. Do NOT use
  `python run.py` here — it is the Flatpak runner (`flatpak`/`org.flatpak.Builder`)
  and does not apply to the local checkout.
- Headless mode (tests/smoke without a display): prefix with
  `QT_QPA_PLATFORM=offscreen`. The suite already forces `offscreen` via
  `tests/qt_test_case.py`.
- There is no GPU in the VM. QtWebEngine/Chromium messages such as
  `WebGL1 blocklisted`, `Failed to send GpuControl.CreateCommandBuffer`,
  `QVulkanInstance: Failed to initialize Vulkan`, and the missing spellcheck
  dictionaries warning are expected and do not indicate a failure.
- For real graphical validation (focus/cursor/tray/appearance) there is an X
  display at `DISPLAY=:1`; run `DISPLAY=:1 python -m zapzap`. The app embeds
  `web.whatsapp.com` (QR screen) and supports multiple isolated accounts —
  creating an account under Settings → Accounts does not require a WhatsApp
  login.

