"""
Gemini adapter

Responsibilities:
- Implement the provider-neutral ModelClient.
- Convert the logical prompt/config into a Gemini request.
- Invoke Gemini.
- Extract generated text and available usage/finish metadata.
- Normalize provider errors into application-level errors.

"""
