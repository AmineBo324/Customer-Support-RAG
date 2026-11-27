import ollama


class LLMService:

    def __init__(self, model_name="qwen2.5:3b"):
        self.model_name = model_name

    def generate(
        self,
        system_prompt: str,
        user_prompt: str,
    ):
        response = ollama.chat(
            model=self.model_name,
            messages=[
                {
                    "role": "system",
                    "content": system_prompt,
                },
                {
                    "role": "user",
                    "content": user_prompt,
                },
            ],
            options={
                "temperature": 0,
            },
        )

        return response["message"]["content"].strip()

    def chat(
        self,
        messages: list,
        tools: list | None = None,
    ):
        """
        Chat with the LLM and optionally provide tools.
        """

        kwargs = {
            "model": self.model_name,
            "messages": messages,
            "options": {
                "temperature": 0,
            },
        }

        if tools:
            kwargs["tools"] = tools

        return ollama.chat(**kwargs)