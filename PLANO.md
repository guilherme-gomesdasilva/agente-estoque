# Plano: `agente-estoque` (servidor MCP + agente com modelo aberto)

## Contexto

O controle de estoque (v1, no ar, com demonstração pública) já cobre Python, API,
SQL, pytest, Docker, CI e uso crítico do Claude Code. A vaga-alvo (Estágio em
Engenharia de IA, hsnlabs) pede, além disso, o que ainda falta no portfólio:

- APIs de LLM, *tool calling* e saídas estruturadas;
- servidores MCP que dão aos agentes "contexto e capacidade de **ação segura**";
- testes de regressão de prompts;
- logs estruturados.

O novo projeto, **`agente-estoque`**, tem duas peças, ambas conversando com a API
REST do estoque:

1. um **servidor MCP** com ferramentas de consulta e de ação segura;
2. um **agente próprio** que roda num **modelo aberto e gratuito via Ollama**.

**Restrições:**

- custo zero: Ollama local, e no CI um "modelo de mentira";
- repositório separado, na pasta `...\Projetos\agente-estoque`;
- **o autor escreve partes do código para aprender**.

## Como trabalhamos (todo passo)

1. Claude explica o conceito e o porquê das escolhas.
2. Claude prepara a estrutura e escreve **os testes, que começam falhando**.
3. **🧑‍💻 Sua vez:** o autor implementa a parte marcada até os testes passarem.
   Claude dá dicas, mas não escreve por ele.
4. Claude revisa como um sênior: aponta e explica, e o autor corrige. Depois
   disso, o Codex revisa.
5. Passos pequenos, com aprovação entre eles. Commit só quando o autor pedir.

A dificuldade cresce ao longo dos passos:
- passos 0 e 1: funções puras;
- passos 2 e 3: estado e segurança;
- passo 5: o laço assíncrono;
- passos 6 e 7: lidar com um modelo que nem sempre responde igual.

## Primeira ação após a aprovação

1. Criar a pasta `C:\Users\guilh\OneDrive\Documentos\VsCode\Projetos\agente-estoque`
   e salvar este plano nela como `PLANO.md`.
2. Recomendar ao autor abrir o Claude Code **nessa pasta**: o `AGENTS.md` do novo
   projeto passa a valer, e o passo 0 começa numa conversa nova.
3. Anotar na memória do estoque um ponteiro para o novo projeto.

## Decisões principais

| Decisão | Por quê |
|---|---|
| Alvo padrão: a **demonstração** (`https://controle-de-estoque-demo.onrender.com`), com entrada por `POST /api/demo/entrar` | Grátis, sem senha, sem risco para dados reais. O site real é opcional (`ESTOQUE_USUARIO`/`ESTOQUE_SENHA` → `/api/auth/login`). |
| Cliente HTTP **assíncrono** (`httpx.AsyncClient`) | O SDK do MCP e o laço do agente são assíncronos. |
| O agente usa o servidor **como cliente MCP** (subprocesso stdio) | Uma fonte só de ferramentas e travas, a mesma que o Claude Code vê. Mostra cliente e servidor MCP, que é o trabalho da vaga. |
| Modelo atrás de um `Protocol` (`ModeloDeLinguagem`), com API compatível com OpenAI (`LLM_BASE_URL`) | Troca de Ollama para outro provedor só por variável de ambiente. O `ModeloFalso` serve nos testes e no CI. |
| **Escrita em duas fases:** `preparar_movimentacao` devolve uma prévia e um token; `confirmar_movimentacao(token)` executa | O modelo não consegue mudar a quantidade entre a prévia e a execução. A confirmação humana fica no host: aviso de permissão no Claude Code, pergunta "s/N" na CLI do agente. |
| **O código calcula o dinheiro, nunca o LLM** | O modelo só escolhe produto, quantidade e justificativa. Os valores em centavos vêm da API. |
| O conteúdo das ferramentas é **dado, não instrução** | Na demo, qualquer visitante edita nomes e observações, o que abre risco de *prompt injection*. Isso entra no prompt e em um cenário do eval. |
| CI desde o passo 0 | Todo passo é verificado pelo GitHub, como no estoque. |

**Fatos da API do estoque que o projeto precisa respeitar:**

- **Cookie de sessão:** chama-se `estoque_sessao`, dura 8 h e tem a flag `Secure`.
  - Num 401, refazer o login uma vez e repetir o pedido.
  - O cookie só volta por HTTPS. Contra o estoque local em `http://`, usar `COOKIE_SEGURO=false` no estoque.
- **Proteção contra outros sites:** POST sem os cabeçalhos `Origin` e `Sec-Fetch-Site` é aceito. Nunca enviá-los.
- **Nomes:** o filtro de produtos é `abaixo_do_minimo`. `GET /api/estoque/alertas` traz `falta_para_o_minimo`.
- **`POST /api/movimentacoes`:**
  - `quantidade` é inteiro estrito: maior que 0 em entrada, saída e perda; com sinal no ajuste; no máximo 1.000.000 em valor absoluto.
  - `motivo_perda` é obrigatório em perda.
  - `observacao` vai até 500 caracteres e é obrigatória no ajuste e na perda com motivo "outro".
- **Erros:** `{"detail": ...}` em português. Códigos 404, 409 (estoque insuficiente, produto desativado), 422 e 503 (demo acordando).
- **A demo:**
  - tem um único usuário, "visitante";
  - **as ações do agente levam a marca `[agente op=<id>]` na observação**;
  - os dados voltam ao início quando o servidor acorda.
- **A API não aceita chave de idempotência.** Por isso, um POST nunca é repetido sozinho. Em caso de timeout, o servidor procura o `op` no histórico.

## Estrutura

```
agente-estoque/
  AGENTS.md  CLAUDE.md  README.md  LICENSE  .env.example  .gitignore  .mcp.json.example
  requirements.txt  requirements-dev.txt  pytest.ini  Dockerfile  .github/workflows/testes.yml
  agente_estoque/
    config.py  dinheiro.py  erros.py  cliente_estoque.py  reposicao.py
    confirmacoes.py  logs.py  lista_de_compras.py
    servidor/   __main__.py  ferramentas_leitura.py  ferramentas_escrita.py
    agente/     modelo.py  ferramentas.py  laco.py  prompts.py  cli.py
  avaliacao/    cenarios.py  rodar.py  linha_de_base.json
  tests/        conftest.py  fakes.py (ModeloFalso, EstoqueFalso)  dados_exemplo.py  test_*.py
```

**Variáveis de ambiente**, lidas em `config.py` com `pydantic-settings` e `hide_input_in_errors`:

| Variável | Padrão / regra |
|---|---|
| `ESTOQUE_URL` | URL da demo |
| `ESTOQUE_USUARIO` + `ESTOQUE_SENHA` | Os dois ou nenhum; a senha é `SecretStr` |
| `ESTOQUE_TIMEOUT_S` | 90 (cobre a demo acordando) |
| `AGENTE_PERMITIR_ESCRITA` | Sem valor: `true` só se a URL for a da demo. Um valor explícito vence (decisão do passo 0: ligar fora da demo é escolha consciente do autor, e toda escrita continua pedindo confirmação humana) |
| `AGENTE_LIMITE_QUANTIDADE` | 50 |
| `AGENTE_VALIDADE_CONFIRMACAO_S` | 300 |
| `AGENTE_MAX_ITERACOES` | 8 |
| `LLM_BASE_URL` | `http://localhost:11434/v1` |
| `LLM_MODELO` | Escolhido pelo eval do passo 7 |
| `LLM_CHAVE` | `"ollama"` |
| `LLM_TEMPERATURA` | 0 |
| `LOG_NIVEL` | INFO |

## Passos

| # | Passo | Claude faz | 🧑‍💻 Sua vez (os testes conferem) |
|---|---|---|---|
| 0 | **Base:** repositório, `AGENTS.md` (regras do estoque + "stdout é do protocolo MCP" + "nunca logar segredos"), pytest, CI, `.env.example` | Tudo, mais a checagem das wheels do Python 3.15 (riscos: `jiter`, `rpds-py`). Plano B: trocar o SDK `openai` por um adaptador httpx de ~40 linhas. | `Configuracoes`: validador "usuário e senha, os dois ou nenhum"; erro em português sem mostrar a senha; padrão de `permitir_escrita` conforme a URL |
| 1 | **Cliente do estoque:** login preguiçoso, re-login uma vez no 401 (com `asyncio.Lock`), GET com retentativas em 502/503/timeout, POST nunca repetido, erros → `ProdutoNaoEncontrado` / `ConflitoEstoque` / `DadosInvalidos` / `ServicoIndisponivel` / `SessaoExpirada` | O esqueleto, o login e os testes com **respx** | `formatar_centavos(int) -> str` (`1990`→`"R$ 19,90"`, `123456`→`"R$ 1.234,56"`, negativo, `float`→`TypeError`) e `erro_da_resposta(httpx.Response)` |
| 2 | **Servidor MCP só de leitura:** `buscar_produtos`, `consultar_produto`, `o_que_repor`, `historico_movimentacoes`; respostas compactas, `readOnlyHint`, erro vira `isError` em português; teste manual no Claude Code (`.mcp.json`) | **Antes de codar, conferir na documentação oficial a API do SDK `mcp` 2.x.** O servidor e os testes com sessão MCP em memória contra um `EstoqueFalso`, mais um *snapshot* das descrições | `montar_reposicao(alertas, produtos)`, função pura (quantidade = falta, custo estimado, inativos fora, ordem, total). Também as **descrições das ferramentas**, o texto que o modelo lê |
| 3 | **Ação segura:** `preparar_movimentacao` (valida as regras da API, mostra estoque antes e depois, respeita o limite de quantidade) → `confirmar_movimentacao(token)`, com `destructiveHint`, que relê o produto e recusa se a prévia ficou desatualizada. Marca `op` e verificação no histórico em caso de timeout | O fluxo MCP completo e os testes (POST exato, prévia desatualizada, timeout sem POST duplicado, escrita desligada esconde as ferramentas) | `GuardaDeConfirmacoes.preparar/consumir`: token `secrets`, validade de 300 s, uso único, no máximo 20 pendentes, relógio injetável, `TokenDesconhecido` / `TokenExpirado` / `TokenJaUsado` |
| 4 | **Logs JSON** em stderr: um evento por ferramenta (`id_chamada`, duração, resultado, status), token só como hash | Formatador e testes, incluindo o de segurança: nenhum log contém cookie, senha ou token, e o stdout fica vazio | `redigir(dados)`, recursiva e sem alterar o original |
| 5 | **Agente:** Ollama (instalação guiada; a RX 6750 XT pode não ter suporte, então talvez rode na CPU). Cliente MCP por stdio, erros do modelo devolvidos para ele se corrigir, limite de iterações, confirmação humana antes de ferramenta destrutiva (mostrando a prévia guardada pelo host) | Conexão com o modelo, `ModeloFalso`, prompt do sistema, CLI | `converter_ferramenta` (aquecimento) e **`executar_turno`**, o laço de tool calling: resposta direta, 1 e 2 ferramentas, JSON inválido, ferramenta inexistente, limite, recusa humana, `isError` |
| 6 | **Saída estruturada:** "o que comprar?" vira uma `ListaDeCompras` validada contra os dados reais; o modelo não pode inventar ids nem fazer contas | Modelos Pydantic e testes com respostas erradas de propósito | `validar_e_completar` e `obter_lista_com_retentativas`, que devolve os erros em português ao modelo |
| 7 | **Regressão de prompts:** no CI, *snapshots* e cenários com o `ModeloFalso`; localmente, `python -m avaliacao.rodar` com o modelo real e o estoque falso (taxa de acerto em N execuções, comparada com a linha de base) | O script e as métricas | `avaliar(cenario, registro)` e mais 5 cenários, um deles de *prompt injection* |
| 8 | **Docker** (servidor MCP via `docker run -i`), smoke test no CI, README | Docker e CI | **O README inteiro**: arquitetura, desenho de segurança, como rodar, resultados do eval, "o que quebrou e como resolvi" (anotar ao longo de todos os passos) |

## Verificação

- **Todo passo:** `pytest -v` passando localmente e no CI do GitHub, com Codex
  revisando, antes da aprovação.
- **Passo 1:** script rápido contra a demo publicada: entra como visitante e
  lista os alertas (4).
- **Passos 2 e 3:** no Claude Code com o `.mcp.json`:
  - perguntar "o que preciso repor?";
  - pedir uma entrada: ver a prévia, a confirmação pedida pelo próprio Claude
    Code e a movimentação registrada no Histórico da demo, com a marca `op`.
- **Passo 4:** conferir que os logs saem em JSON no stderr e que nenhum segredo
  aparece neles.
- **Passos 5 e 6:** `python -m agente_estoque.agente` com o Ollama:
  - uma pergunta de consulta;
  - uma escrita com "s/N";
  - a lista de compras validada.
- **Passo 7:** `avaliacao.rodar` gera a taxa de acerto e a comparação de modelos.
- **Passo 8:** `docker run -i` funcionando como servidor MCP no Claude Code.

## Riscos conhecidos

- **Wheels do Python 3.15:** existe o plano B (adaptador httpx no lugar do SDK `openai`).
- **SDK `mcp` 2.x diferente do 1.x:** conferir a documentação no passo 2.
- **GPU AMD no Windows:** pode ficar na CPU, o que deixa o modelo mais lento, mas funciona com 64 GB.
- **Demo dormindo:** timeout de 90 s e mensagem clara.
- **Modelos pequenos erram tool calling:** é o motivo das validações, das novas
  tentativas e do eval. Também é uma boa história de "o que quebrou e como resolvi".
