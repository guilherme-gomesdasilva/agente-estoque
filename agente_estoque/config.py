from typing import Literal, Self

from pydantic import Field, SecretStr, ValidationError, field_validator, model_validator 
from pydantic_settings import BaseSettings, SettingsConfigDict

URL_DEMO = "https://controle-de-estoque-demo.onrender.com"

class Configuracoes(BaseSettings):
    model_config = SettingsConfigDict(
        env_file='.env',
        env_file_encoding='utf-8',
        extra='ignore',
        env_ignore_empty=True,
        # Nas mensagens de erro, o pydantic mostra o valor recebido. Aqui ele
        # não mostra: o valor errado pode ser uma senha colada no lugar errado.
        hide_input_in_errors=True,
    )
    # --- ESTOQUE ---
    estoque_url: str = URL_DEMO
    estoque_usuario: str | None = None
    estoque_senha: SecretStr | None = None
    estoque_timeout_s: float = Field(default=90, gt=0, allow_inf_nan=False)
    
    # --- Travas ---
    # None = "não informado". O _conferir_regras decide pela URL.
    agente_permitir_escrita: bool | None = None
    agente_limite_quantidade: int = Field(default=50, gt=0, le=1_000_000)
    agente_validade_confirmacao_s: int = Field(default=300, gt=0)
    agente_max_iteracoes: int = Field(default=8, gt=0)

    # --- Modelo ---
    llm_base_url: str = 'http://localhost:11434/v1'
    llm_modelo: str = 'qwen3:8b'
    llm_chave: SecretStr = SecretStr('ollama')
    llm_temperatura: float = Field(default=0, ge=0, le=2, allow_inf_nan=False)

    # --- Logs ---
    log_nivel: Literal['DEBUG', 'INFO', 'WARNING', 'ERROR'] = 'INFO'

    @field_validator('estoque_url', 'llm_base_url')
    @classmethod
    def _conferir_url(cls, url: str) -> str:
        url = url.rstrip('/')
        if not url.startswith(('http://', 'https://')):
            raise ValueError('a URL precisa começar com http:// ou https://')
        return url

    @model_validator(mode='after')
    def _conferir_regras(self) -> Self:
        usuario_veio = self.estoque_usuario is not None
        senha_veio = self.estoque_senha is not None

        if usuario_veio and not senha_veio:
            raise ValueError("ESTOQUE_USUARIO veio sem ESTOQUE_SENHA. Informe os dois, ou nenhum.")

        if senha_veio and not usuario_veio:
            raise ValueError("ESTOQUE_SENHA veio sem ESTOQUE_USUARIO. Informe os dois, ou nenhum.")

        if self.agente_permitir_escrita is None:
            self.agente_permitir_escrita = self.estoque_url == URL_DEMO

        return self


class ErroDeConfiguracao(Exception):
    """Configuração inválida. A mensagem cita as variáveis, nunca os valores."""


def carregar_configuracoes() -> Configuracoes:
    try:
        return Configuracoes()
    except ValidationError as erro:
        problemas = []
        # include_input=False: o erro não carrega o valor digitado, que
        # pode ser uma senha. É isso que fecha o vazamento achado pelo Codex.
        for detalhe in erro.errors(include_input=False, include_url=False):
            if detalhe['loc']:
                variavel = str(detalhe['loc'][0]).upper() + ': '
            else:
                variavel = ''

            if detalhe['type'] == 'value_error':
                # Erro das nossas regras: a mensagem já está em português.
                motivo = str(detalhe['ctx']['error'])
            else:
                motivo = 'valor inválido (veja os valores aceitos no .env.example)'

            problemas.append(f'- {variavel}{motivo}')

        mensagem = 'Configuração inválida. Confira o arquivo .env:\n' + '\n'.join(problemas)
        # "from None" não anexa o erro original do pydantic a este.
        raise ErroDeConfiguracao(mensagem) from None




