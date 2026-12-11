import pytest
from pydantic import ValidationError

from agente_estoque.config import (
    URL_DEMO,
    Configuracoes,
    ErroDeConfiguracao,
    carregar_configuracoes,
)

SENHA = 'senha-123'
CHAVE = 'chave-falsa-456'

@pytest.fixture(autouse=True)
def ambiente_limpo(monkeypatch, tmp_path):
    for campo in Configuracoes.model_fields:
        monkeypatch.delenv(campo.upper(), raising=False)

    monkeypatch.chdir(tmp_path)

# -- Padroes de Leitura ---
def test_padores_sem_nenhuma_variavel():
    config = Configuracoes()

    assert config.estoque_url == URL_DEMO
    assert config.estoque_usuario is None
    assert config.estoque_senha is None
    assert config.estoque_timeout_s == 90
    assert config.agente_limite_quantidade == 50
    assert config.agente_validade_confirmacao_s == 300
    assert config.agente_max_iteracoes == 8
    assert config.llm_base_url == "http://localhost:11434/v1"
    assert config.llm_chave.get_secret_value() == "ollama"
    assert config.llm_temperatura == 0
    assert config.log_nivel == "INFO"

def test_le_as_variaveis_de_ambiente(monkeypatch):
    monkeypatch.setenv("ESTOQUE_TIMEOUT_S", "30")
    monkeypatch.setenv("AGENTE_LIMITE_QUANTIDADE", "10")
    monkeypatch.setenv("LOG_NIVEL", "DEBUG")

    config = Configuracoes()

    assert config.estoque_timeout_s == 30
    assert config.agente_limite_quantidade == 10
    assert config.log_nivel == "DEBUG"


def test_le_o_arquivo_env(tmp_path):
    (tmp_path / ".env").write_text("AGENTE_MAX_ITERACOES=3\n", encoding="utf-8")

    assert Configuracoes().agente_max_iteracoes == 3


def test_tira_a_barra_do_fim_da_url(monkeypatch):
    monkeypatch.setenv("ESTOQUE_URL", "http://localhost:8000/")

    assert Configuracoes().estoque_url == "http://localhost:8000"


def test_variavel_vazia_conta_como_nao_informada(monkeypatch):
    monkeypatch.setenv("ESTOQUE_USUARIO", "")
    monkeypatch.setenv("ESTOQUE_SENHA", "")

    config = Configuracoes()

    assert config.estoque_usuario is None
    assert config.estoque_senha is None


def test_senha_fica_escondida_em_repr_e_str(monkeypatch):
    monkeypatch.setenv("ESTOQUE_USUARIO", "admin")
    monkeypatch.setenv("ESTOQUE_SENHA", SENHA)

    config = Configuracoes()

    assert SENHA not in repr(config)
    assert SENHA not in str(config)
    assert config.estoque_senha.get_secret_value() == SENHA


def test_valor_invalido_nao_aparece_no_erro(monkeypatch):
    # Alguém colou a senha no campo errado: o erro não pode repeti-la.
    monkeypatch.setenv("ESTOQUE_TIMEOUT_S", SENHA)

    with pytest.raises(ValidationError) as erro:
        Configuracoes()

    assert SENHA not in str(erro.value)


@pytest.mark.parametrize(
    ("variavel", "valor"),
    [
        ("ESTOQUE_TIMEOUT_S", "0"),
        ("AGENTE_LIMITE_QUANTIDADE", "0"),
        ("AGENTE_LIMITE_QUANTIDADE", "1000001"),
        ("AGENTE_MAX_ITERACOES", "0"),
        ("LLM_TEMPERATURA", "-1"),
        ("LOG_NIVEL", "BARULHENTO"),
        ("ESTOQUE_TIMEOUT_S", "inf"),
        ("ESTOQUE_TIMEOUT_S", "nan"),
        ("AGENTE_VALIDADE_CONFIRMACAO_S", "0"),
        ("LLM_TEMPERATURA", "3"),
        ("ESTOQUE_URL", "controle-de-estoque-demo.onrender.com"),
        ("ESTOQUE_URL", "///"),
        ("ESTOQUE_URL", "http://"),
        ("LLM_BASE_URL", "localhost:11434"),
    ],
)
def test_recusa_valores_fora_da_faixa(monkeypatch, variavel, valor):
    monkeypatch.setenv(variavel, valor)

    with pytest.raises(ValidationError):
        Configuracoes()

def test_aceita_usuario_e_senha_juntos(monkeypatch):
    monkeypatch.setenv("ESTOQUE_USUARIO", "admin")
    monkeypatch.setenv("ESTOQUE_SENHA", SENHA)

    config = Configuracoes()

    assert config.estoque_usuario == "admin"
    assert config.estoque_senha.get_secret_value() == SENHA


def test_recusa_usuario_sem_senha(monkeypatch):
    monkeypatch.setenv("ESTOQUE_USUARIO", "admin")

    with pytest.raises(ValidationError) as erro:
        Configuracoes()

    mensagem = str(erro.value)
    assert "ESTOQUE_USUARIO" in mensagem
    assert "ESTOQUE_SENHA" in mensagem


def test_recusa_senha_sem_usuario_e_nao_mostra_a_senha(monkeypatch):
    monkeypatch.setenv("ESTOQUE_SENHA", SENHA)

    with pytest.raises(ValidationError) as erro:
        Configuracoes()

    mensagem = str(erro.value)
    assert "ESTOQUE_USUARIO" in mensagem
    assert "ESTOQUE_SENHA" in mensagem
    assert SENHA not in mensagem
    assert SENHA not in repr(erro.value)

def test_escrita_ligada_por_padrao_na_demo():
    assert Configuracoes().agente_permitir_escrita is True


def test_escrita_ligada_na_demo_mesmo_com_barra_no_fim(monkeypatch):
    monkeypatch.setenv("ESTOQUE_URL", URL_DEMO + "/")

    assert Configuracoes().agente_permitir_escrita is True


@pytest.mark.parametrize(
    "url",
    [
        "http://localhost:8000",
        "https://controle-de-estoque.onrender.com",
        "https://controle-de-estoque-demo.onrender.com.golpe.com",
        "http://controle-de-estoque-demo.onrender.com",
    ],
)
def test_escrita_desligada_por_padrao_fora_da_demo(monkeypatch, url):
    monkeypatch.setenv("ESTOQUE_URL", url)

    assert Configuracoes().agente_permitir_escrita is False


def test_desligar_a_escrita_na_demo_e_respeitado(monkeypatch):
    monkeypatch.setenv("AGENTE_PERMITIR_ESCRITA", "false")

    assert Configuracoes().agente_permitir_escrita is False


def test_ligar_a_escrita_fora_da_demo_e_respeitado(monkeypatch):
    # O autor pode querer testar a escrita no estoque rodando no computador.
    monkeypatch.setenv("ESTOQUE_URL", "http://localhost:8000")
    monkeypatch.setenv("AGENTE_PERMITIR_ESCRITA", "true")

    assert Configuracoes().agente_permitir_escrita is True

def test_chave_do_llm_fica_escondida_em_repr_e_str(monkeypatch):
    monkeypatch.setenv("LLM_CHAVE", CHAVE)

    config = Configuracoes()

    assert CHAVE not in repr(config)
    assert CHAVE not in str(config)
    assert config.llm_chave.get_secret_value() == CHAVE


def test_carregar_devolve_as_configuracoes():
    assert carregar_configuracoes().estoque_url == URL_DEMO


def test_carregar_diz_qual_variavel_esta_errada(monkeypatch):
    monkeypatch.setenv("ESTOQUE_TIMEOUT_S", "abc")

    with pytest.raises(ErroDeConfiguracao) as erro:
        carregar_configuracoes()

    assert "ESTOQUE_TIMEOUT_S" in str(erro.value)


def test_carregar_mostra_a_mensagem_das_nossas_regras(monkeypatch):
    monkeypatch.setenv("ESTOQUE_URL", "localhost:8000")

    with pytest.raises(ErroDeConfiguracao) as erro:
        carregar_configuracoes()

    assert "ESTOQUE_URL" in str(erro.value)
    assert "http://" in str(erro.value)


def test_erro_de_carregar_nunca_mostra_segredos(monkeypatch):
    # O caso exato que o Codex achou: senha sem usuário, com a chave do LLM junto.
    monkeypatch.setenv("ESTOQUE_SENHA", SENHA)
    monkeypatch.setenv("LLM_CHAVE", CHAVE)

    with pytest.raises(ErroDeConfiguracao) as erro:
        carregar_configuracoes()

    for texto in (str(erro.value), repr(erro.value)):
        assert SENHA not in texto
        assert CHAVE not in texto
    assert "ESTOQUE_USUARIO" in str(erro.value)
    assert erro.value.__cause__ is None
