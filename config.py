"""Settings for the worksheet app.

Each value can be overridden with an environment variable, or you can edit the
defaults below.
"""
import os

# --- LLM server used by the Word Problems module ---------------------------
# Any OpenAI-compatible server works. The default is a local Ollama server;
# Ollama's OpenAI-compatible API lives under /v1.
LLM_BASE_URL = os.environ.get("WORKSHEETS_LLM_URL", "http://localhost:11434/v1")

# The model to ask. It must already be installed on the server
# (for Ollama, run `ollama list` to see what you have).
#LLM_MODEL = os.environ.get("WORKSHEETS_LLM_MODEL", "llama3.2")
LLM_MODEL = os.environ.get("WORKSHEETS_LLM_MODEL", "gemma4:e2b")

# Ollama ignores the key, but the client requires one. Use a real key if you
# point LLM_BASE_URL at a hosted service.
LLM_API_KEY = os.environ.get("WORKSHEETS_LLM_API_KEY", "ollama")

# Seconds to wait for a response (a local model may be slow on its first call).
LLM_TIMEOUT = float(os.environ.get("WORKSHEETS_LLM_TIMEOUT", "180"))
