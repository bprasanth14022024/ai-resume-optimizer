from typing import Optional


class LLMHandler:
    """
    Unified interface for Ollama (local) and Groq (cloud, free) LLM providers.
    Supports Llama, Qwen, Gemma, and Mistral model families.
    """

    def __init__(
        self,
        provider: str,                            # "ollama" | "groq"
        model: str,
        api_key: Optional[str] = None,
        ollama_url: str = "http://localhost:11434",
    ):
        self.provider = provider.lower()
        self.model = model
        self.api_key = api_key
        self.ollama_url = ollama_url
        self._client = None
        self._init_client()

    # ------------------------------------------------------------------
    # Initialisation
    # ------------------------------------------------------------------

    def _init_client(self):
        if self.provider == "ollama":
            try:
                import ollama
                self._client = ollama.Client(host=self.ollama_url)
            except ImportError:
                raise ImportError("Install Ollama SDK:  pip install ollama")

        elif self.provider == "groq":
            if not self.api_key:
                raise ValueError("A Groq API key is required. Get one free at https://console.groq.com")
            try:
                from groq import Groq
                self._client = Groq(api_key=self.api_key)
            except ImportError:
                raise ImportError("Install Groq SDK:  pip install groq")

        else:
            raise ValueError(f"Unknown provider '{self.provider}'. Choose 'ollama' or 'groq'.")

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def generate(self, system_prompt: str, user_prompt: str, temperature: float = 0.3) -> str:
        """Send a chat request and return the model's text response."""
        if self.provider == "ollama":
            return self._ollama_generate(system_prompt, user_prompt, temperature)
        return self._groq_generate(system_prompt, user_prompt, temperature)

    # ------------------------------------------------------------------
    # Provider implementations
    # ------------------------------------------------------------------

    def _ollama_generate(self, system_prompt: str, user_prompt: str, temperature: float) -> str:
        try:
            response = self._client.chat(
                model=self.model,
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user",   "content": user_prompt},
                ],
                options={"temperature": temperature},
            )
            return response["message"]["content"]
        except Exception as exc:
            msg = str(exc).lower()
            if "connection" in msg or "refused" in msg or "connect" in msg:
                raise ConnectionError(
                    f"Cannot reach Ollama at {self.ollama_url}.\n"
                    "Make sure Ollama is running (`ollama serve`) and the model is pulled "
                    f"(`ollama pull {self.model}`)."
                )
            raise

    def _groq_generate(self, system_prompt: str, user_prompt: str, temperature: float) -> str:
        try:
            resp = self._client.chat.completions.create(
                model=self.model,
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user",   "content": user_prompt},
                ],
                temperature=temperature,
                max_tokens=4096,
            )
            return resp.choices[0].message.content
        except Exception as exc:
            msg = str(exc).lower()
            if "api_key" in msg or "auth" in msg or "invalid" in msg:
                raise ValueError("Invalid Groq API key. Check https://console.groq.com")
            raise
