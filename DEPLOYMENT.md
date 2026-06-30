# Deploying Podsite to Streamlit Community Cloud

This repo has two screens. Streamlit Community Cloud deploys **one entry-point
script per app**, so you'll create two small apps from the same GitHub repo:

| App | Entry-point file | Needs |
|---|---|---|
| Podsite (OpenAI edition) | `ai-podcast-generation/app.py` | `OPENAI_API_KEY` |
| Podsite OSS (Ollama edition) | `ai-podcast-generation/app_oss.py` | a reachable Ollama server (see note below) |

Both share the exact same theme (`src/ui/theme.py`), so they look identical
aside from the badge in the header.

## 1. Push this folder to GitHub

```bash
cd ai-podcast-generation
git init
git add .
git commit -m "Podsite - ready for Streamlit Cloud"
git branch -M main
git remote add origin https://github.com/<your-username>/<your-repo>.git
git push -u origin main
```

(If you keep the full `ai-engineering-hub` mono-repo, just make sure the
"Main file path" you give Streamlit Cloud in step 3 is
`ai-podcast-generation/app.py`, not `app.py`.)

## 2. Get your API keys

- **OpenAI key** (required for `app.py`): https://platform.openai.com/api-keys
- **Firecrawl key** (optional, enables the "Batch URLs" source feature):
  https://www.firecrawl.dev

## 3. Create the app on Streamlit Cloud

1. Go to https://share.streamlit.io and sign in with GitHub.
2. Click **"New app"**.
3. Pick your repo and branch.
4. Set **Main file path** to `ai-podcast-generation/app.py`.
5. Click **"Advanced settings" → Secrets** and paste:

   ```toml
   OPENAI_API_KEY = "sk-..."
   FIRECRAWL_API_KEY = "fc-..."
   ```

   (`.streamlit/secrets.toml.example` in this repo shows the exact format —
   never commit a real `secrets.toml`, it's already gitignored.)
6. Click **Deploy**. First build takes a few minutes (it installs `crewai`,
   `kokoro`, etc. from `requirements.txt`, plus `espeak-ng`/`ffmpeg` from
   `packages.txt` for audio synthesis).

Your app will be live at `https://<your-app-name>.streamlit.app`.

## 4. (Optional) Deploy the OSS edition too

Repeat step 3 with **Main file path** set to
`ai-podcast-generation/app_oss.py`. This gives you a second, separate URL.

⚠️ **Ollama caveat**: Streamlit Community Cloud is a hosted container with no
GPU and no Ollama installed. The OSS edition's script generator calls out to
an Ollama server over HTTP — point `OLLAMA_URL` (in that app's Secrets) at an
Ollama instance you host elsewhere and expose publicly (e.g. on a small VPS,
or via a tunnel like ngrok/Cloudflare Tunnel from your own machine). Without
that, the OSS edition will load fine but script generation will fail with a
connection error. The OpenAI edition (`app.py`) has no such dependency and
will work out of the box.

## 5. Updating the live app

Streamlit Cloud auto-redeploys on every push to the branch you connected —
just `git push` your changes.

## Files added for this deployment

- `requirements.txt` — pinned Python deps Streamlit Cloud installs with pip
- `packages.txt` — apt packages (`espeak-ng`, `ffmpeg`) needed by the Kokoro
  TTS engine for audio generation
- `.streamlit/config.toml` — the shared dark theme, committed so both
  Cloud apps render identically
- `.streamlit/secrets.toml.example` — template for required secrets
- Both `app.py` and `app_oss.py` now read keys via `st.secrets` first
  (Cloud) and fall back to `.env`/`os.getenv` (local dev), so the same
  code works in both places without edits.

## Running locally instead

```bash
cd ai-podcast-generation
pip install -r requirements.txt
cp .env.example .env   # fill in OPENAI_API_KEY / FIRECRAWL_API_KEY
streamlit run app.py            # OpenAI edition
# or
streamlit run app_oss.py        # OSS edition (needs local Ollama running)
```
