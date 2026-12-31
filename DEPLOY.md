# Deploying Platformer to Render

This project is built as a browser-playable WebAssembly app using **pygbag** and deployed as a **Render Static Site** (`build/web/`).

## Controls
- **Move**: `A` / `D` or `←` / `→`
- **Jump / Double Jump**: `Space`, `W`, or `↑` *(release early for a short hop)*
- **Dash**: `Shift`, `J`, `K`, or `X`
- **Shoot**: `F`, `Z`, `E`, `L`, `Enter`, or **Left Click** *(hold to rapid-fire; mouse aims toward cursor)*
- **Drop through upper platforms**: `S` or `↓`
- **Toggle controls bar**: `H` or `Tab`
- **Respawn**: `R`

*(Click the game canvas once after it loads so keyboard controls focus.)*

## Local Development

Run natively on desktop:
```powershell
python main.py
```

Preview in browser with pygbag:
```powershell
python -m pygbag .
```

Rebuild the production static bundle (`build/web/`):
```powershell
python -m pygbag --build .
```

## Deploy to Render

### Option 1: Dashboard (Recommended)
1. Commit and push your changes (including `assets/` and `build/web/`).
2. Open [Render Dashboard](https://dashboard.render.com) → **New +** → **Static Site**.
3. Connect this GitHub repository.
4. Set:
   - **Branch**: `main`
   - **Build Command**: *(leave blank)*
   - **Publish Directory**: `build/web`
   - **Environment Variable** *(optional safety net)*: `SKIP_INSTALL_DEPS` = `true`
5. Click **Create Static Site**.

*(Local dependencies live in `requirements-dev.txt` so Render does not auto-install `pygame` during static deploys.)*

### Option 2: Render Blueprint (`render.yaml`)
1. Push `render.yaml` and `build/web/` to GitHub.
2. In Render Dashboard, click **New +** → **Blueprint** and select this repository.
3. Click **Apply**.
