"""Regras de preço por canal da Eli Limpa.

Este arquivo é a fonte única das tarifas e da conta de preço. Ele é usado de
dois jeitos:

* `gerar_planilha.py` escreve as tarifas daqui na aba "Tarifas" da planilha,
  e a planilha faz a mesma conta com fórmulas (dá para mudar uma tarifa direto
  na planilha, sem rodar nada);
* `test_calculadora.py` confere a conta com exemplos feitos à mão e confere
  que as fórmulas da planilha dão o mesmo resultado que este código.

A conta, para um preço P num canal:

    lucro = P - custo - embalagem - tarifa fixa - frete
            - P x (comissão + ads/afiliados do canal + imposto)
    margem = lucro / P

O preço sugerido é o menor preço terminado em ,90 que dá a margem pedida,
olhando todas as faixas de preço do canal (a tarifa muda com o preço).
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field

SEM_LIMITE = 1_000_000.0  # "até" da última faixa de cada canal

# Premissas comuns (aba Tarifas, células amarelas)
PREMISSAS = {
    "imposto": 0.04,  # Simples Nacional
    "margem_alvo": 0.15,
    "margem_minima": 0.06,
    "embalagem_ate_limite": 1.50,  # R$ por pedido, produto até o peso limite
    "embalagem_acima_limite": 3.00,
    "peso_limite_embalagem": 1.0,  # kg
}


@dataclass
class Faixa:
    de: float  # preço a partir de (inclusive)
    ate: float  # preço até (exclusive)
    comissao: float  # fração do preço
    fixo: float  # R$ por item
    soma_frete: bool  # soma o frete grátis por peso (vendedor paga)
    obs: str = ""


@dataclass
class Canal:
    nome: str
    coluna_frete: str | None  # qual coluna da tabela de frete usar
    faixas: list[Faixa]
    extra: float = 0.0  # ads ou afiliados, fração do preço
    obs: str = ""


# Frete grátis pago pelo vendedor (pedido a partir de R$ 79), por peso.
# "a partir de" (kg) -> R$ por canal. Valores de referência: conferir no
# painel de cada canal e trocar na aba Tarifas.
FRETE_COLUNAS = ["ML", "Magalu", "Amazon DBA"]
FRETE = [
    # kg,  ML,    Magalu, Amazon DBA
    (0.0, 12.00, 12.00, 20.00),
    (0.3, 14.00, 14.00, 20.00),
    (0.5, 19.00, 19.00, 20.00),
    (1.0, 22.00, 22.00, 23.00),
    (2.0, 28.00, 28.00, 27.00),
    (5.0, 40.00, 40.00, 36.00),
    (10.0, 60.00, 60.00, 36.00),
]

CANAIS: list[Canal] = [
    Canal(
        "Mercado Livre Clássico",
        "ML",
        [
            Faixa(0, 12.50, 0.13 + 0.50, 0, False, "Custo fixo limitado à metade do preço"),
            Faixa(12.50, 19, 0.13, 6.25, False, "Custo fixo até 2 kg"),
            Faixa(19, 49, 0.13, 7.45, False, "Custo fixo até 2 kg"),
            Faixa(49, 79, 0.13, 8.75, False, "Custo fixo até 2 kg"),
            Faixa(79, SEM_LIMITE, 0.13, 0, True, "Frete grátis por conta do vendedor"),
        ],
        obs="Comissão de Casa 12% a 14%; confira a categoria no anúncio.",
    ),
    Canal(
        "Mercado Livre Premium",
        "ML",
        [
            Faixa(0, 12.50, 0.18 + 0.50, 0, False, "Custo fixo limitado à metade do preço"),
            Faixa(12.50, 19, 0.18, 6.25, False, "Custo fixo até 2 kg"),
            Faixa(19, 49, 0.18, 7.45, False, "Custo fixo até 2 kg"),
            Faixa(49, 79, 0.18, 8.75, False, "Custo fixo até 2 kg"),
            Faixa(79, SEM_LIMITE, 0.18, 0, True, "Frete grátis por conta do vendedor"),
        ],
        obs="Comissão de Casa 17% a 19%; confira a categoria no anúncio.",
    ),
    Canal(
        "Shopee",
        None,
        [
            Faixa(0, 8, 0.20 + 0.50, 0, False, "Tarifa fixa = metade do preço"),
            Faixa(8, 80, 0.20, 4.50, False, "R$ 4,50 desde 01/10/2026"),
            Faixa(80, 100, 0.14, 16.00, False, ""),
            Faixa(100, 200, 0.14, 20.00, False, ""),
            Faixa(200, SEM_LIMITE, 0.14, 26.00, False, ""),
        ],
        obs="Vendedor CNPJ. Campanhas podem cobrar a mais.",
    ),
    Canal(
        "Amazon DBA",
        "Amazon DBA",
        [
            Faixa(0, 16.67, 0.0, 2.00 + 4.50, False, "Comissão mínima R$ 2 + DBA R$ 4,50"),
            Faixa(16.67, 30, 0.12, 4.50, False, "DBA R$ 4,50"),
            Faixa(30, 40, 0.12, 6.50, False, "DBA R$ 6,50"),
            Faixa(40, 50, 0.12 + 0.025, 6.50, False, "+ Mais Vantagens 2,5%; DBA R$ 6,50"),
            Faixa(50, 79, 0.12 + 0.025, 6.75, False, "+ Mais Vantagens 2,5%; DBA R$ 6,75"),
            Faixa(79, SEM_LIMITE, 0.12 + 0.025, 0, True, "+ Mais Vantagens 2,5%; DBA por peso (provisório)"),
        ],
        obs="Casa 12% (mínimo R$ 2). Mesmas tarifas da planilha de viabilidade da Amazon.",
    ),
    Canal(
        "Magalu",
        "Magalu",
        [
            Faixa(0, 79, 0.18, 5.00, False, "Tarifa de R$ 5 por item"),
            Faixa(79, SEM_LIMITE, 0.18, 5.00, True, "Tarifa de R$ 5 + coparticipação no frete"),
        ],
        obs="18% é a referência; novos vendedores têm 9,9% por 90 dias. Confirmar no Portal do Seller.",
    ),
    Canal(
        "TikTok Shop",
        None,
        [
            Faixa(0, 50, 0.10 + 0.06, 4.00, False, "10% + R$ 4 + taxa de envio 6%"),
            Faixa(50, 833.33, 0.06 + 0.06, 6.00, False, "6% + R$ 6 + taxa de envio 6%"),
            Faixa(833.33, SEM_LIMITE, 0.06, 6.00 + 50.00, False, "Taxa de envio no teto de R$ 50"),
        ],
        obs="Afiliados (5% a 15%) entram em Ads/afiliados.",
    ),
]

MAX_FAIXAS = 6  # linhas reservadas por canal na aba Tarifas


def arredonda_90(valor: float) -> float:
    """Menor preço terminado em ,90 que seja maior ou igual a `valor`."""
    return max(0.90, math.ceil(round(valor - 0.90, 6)) + 0.90)


def embalagem_padrao(peso: float, premissas: dict = PREMISSAS) -> float:
    if peso <= premissas["peso_limite_embalagem"]:
        return premissas["embalagem_ate_limite"]
    return premissas["embalagem_acima_limite"]


def frete_por_peso(peso: float, coluna: str | None, tabela=FRETE) -> float:
    if coluna is None:
        return 0.0
    i = FRETE_COLUNAS.index(coluna) + 1
    valor = tabela[0][i]
    for linha in tabela:
        if peso >= linha[0]:
            valor = linha[i]
    return valor


def faixa_do_preco(canal: Canal, preco: float) -> Faixa:
    for f in canal.faixas:
        if f.de <= preco < f.ate:
            return f
    raise ValueError(f"preço {preco} fora das faixas de {canal.nome}")


@dataclass
class Resultado:
    preco: float
    comissao: float = 0.0
    tarifa_fixa: float = 0.0
    frete: float = 0.0
    imposto: float = 0.0
    embalagem: float = 0.0
    custo: float = 0.0
    lucro: float = 0.0
    margem: float = 0.0
    detalhe: dict = field(default_factory=dict)


def resultado(canal: Canal, preco: float, custo: float, peso: float,
              embalagem: float | None = None, premissas: dict = PREMISSAS) -> Resultado:
    emb = embalagem_padrao(peso, premissas) if embalagem is None else embalagem
    f = faixa_do_preco(canal, preco)
    comissao = preco * (f.comissao + canal.extra)
    frete = frete_por_peso(peso, canal.coluna_frete) if f.soma_frete else 0.0
    imposto = preco * premissas["imposto"]
    lucro = preco - custo - emb - f.fixo - frete - comissao - imposto
    return Resultado(preco, comissao, f.fixo, frete, imposto, emb, custo, lucro,
                     lucro / preco if preco else 0.0)


def preco_para_margem(canal: Canal, custo: float, peso: float, margem: float,
                      embalagem: float | None = None,
                      premissas: dict = PREMISSAS) -> float | None:
    """Menor preço ,90 que dá pelo menos `margem` no canal. None se não fecha."""
    emb = embalagem_padrao(peso, premissas) if embalagem is None else embalagem
    candidatos = []
    for f in canal.faixas:
        divisor = 1 - f.comissao - canal.extra - premissas["imposto"] - margem
        if divisor <= 0:
            continue
        frete = frete_por_peso(peso, canal.coluna_frete) if f.soma_frete else 0.0
        p = (custo + emb + f.fixo + frete) / divisor
        candidato = arredonda_90(max(p, f.de))
        if candidato < f.ate:
            candidatos.append(candidato)
    return min(candidatos) if candidatos else None
