# Archived assets

- **`target_face.svg`** — Static 10-zone target used previously on session and pass pages.
- **`target_face.jinja.html`** — Jinja macro version (with optional “last shot” caption). If you restore the feature, copy the macro back under `templates/macros/` and wire `{% include %}` / `render_template` as before.

Flask does not serve this folder by default; these files are for version control and manual reuse only.
