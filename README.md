# agente-estoque

Servidor MCP e agente com modelo aberto (Ollama) para o
[controle de estoque](https://controle-de-estoque-demo.onrender.com), com
consultas e **ações seguras** (prévia + confirmação humana).

> Em construção. O README completo (arquitetura, desenho de segurança, como
> rodar e resultados da avaliação) chega no passo 8 do `PLANO.md`.

## O que quebrou e como resolvi (anotações ao longo dos passos)

- **Passo 0 — `respx` × `httpx2`:** os SDKs `mcp` e `openai` já usam o
  `httpx2`, mas o `respx` (biblioteca para simular respostas HTTP nos testes)
  só intercepta o `httpx` antigo: a chamada escapava para a rede. Solução: usar
  o `httpx2` no projeto todo e simular respostas com o `httpx2.MockTransport`,
  que já vem com ele.
