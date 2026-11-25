# comum.py -- pecas pequenas usadas por todos os arquivos.


class ParadaSegura(Exception):
    """Falha ou timeout: frear tudo e encerrar."""
    pass


def norm180(angulo):
    """Normaliza um angulo para [-180, 180) (trata a passagem 0/360)."""
    return ((angulo + 180) % 360) - 180


def limitar(valor, minimo, maximo):
    if valor < minimo:
        return minimo
    if valor > maximo:
        return maximo
    return valor
