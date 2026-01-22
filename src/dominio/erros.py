class ErroClima(Exception):
    """Erro base do domínio."""


class ErroProvedor(ErroClima):
    """Erro ao coletar dados no provedor (site/API)."""


class ErroParse(ErroClima):
    """Erro ao interpretar/normalizar o conteúdo retornado."""
