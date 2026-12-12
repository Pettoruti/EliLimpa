"""Testes da calculadora de preço por canal.

Rodar:  python3 -m pytest projetos/precos/calculadora -q

O último teste recalcula a planilha no LibreOffice e compara com o código.
Ele é pulado se o LibreOffice não estiver instalado.
"""

import shutil
import subprocess
from pathlib import Path

import pytest

from calculadora import (CANAIS, arredonda_90, embalagem_padrao, faixa_do_preco,
                         frete_por_peso, preco_para_margem, resultado)

CANAL = {c.nome: c for c in CANAIS}


def test_arredonda_90():
    assert arredonda_90(10.00) == pytest.approx(10.90)
    assert arredonda_90(10.90) == pytest.approx(10.90)
    assert arredonda_90(10.91) == pytest.approx(11.90)
    assert arredonda_90(0.10) == pytest.approx(0.90)


def test_embalagem_por_peso():
    assert embalagem_padrao(1.0) == 1.50
    assert embalagem_padrao(1.01) == 3.00


def test_frete_por_peso():
    assert frete_por_peso(0.6, "ML") == 19.00
    assert frete_por_peso(3.3, "Amazon DBA") == 27.00
    assert frete_por_peso(3.3, None) == 0


def test_faixas_sem_buraco():
    for canal in CANAIS:
        assert canal.faixas[0].de == 0
        for a, b in zip(canal.faixas, canal.faixas[1:]):
            assert a.ate == b.de, canal.nome


def test_shopee_conta_feita_a_mao():
    # custo 20, embalagem 1,50, margem 15%: (20 + 1,50 + 4,50) / (1 - 0,20 - 0,04 - 0,15) = 42,62
    p = preco_para_margem(CANAL["Shopee"], 20, 0.5, 0.15)
    assert p == pytest.approx(42.90)
    r = resultado(CANAL["Shopee"], 42.90, 20, 0.5)
    assert r.lucro == pytest.approx(42.90 - 20 - 1.50 - 4.50 - 42.90 * 0.24)
    assert r.margem >= 0.15


def test_mercado_livre_frete_a_partir_de_79():
    # Enzmax: custo 34,98, 0,6 kg. Abaixo de R$ 79 paga custo fixo; a partir de 79 paga frete.
    canal = CANAL["Mercado Livre Clássico"]
    assert faixa_do_preco(canal, 78.90).fixo == 8.75
    assert faixa_do_preco(canal, 79.00).soma_frete
    p = preco_para_margem(canal, 34.98, 0.6, 0.15)
    # (34,98 + 1,50 + 8,75) / 0,68 = 66,51 -> 66,90
    assert p == pytest.approx(66.90)


def test_preco_pula_para_faixa_seguinte_quando_preciso():
    # Se o preço calculado cai numa faixa onde não cabe, usa a próxima faixa que fecha.
    canal = CANAL["Mercado Livre Clássico"]
    p = preco_para_margem(canal, 48, 0.6, 0.15)
    # faixa 49-79: (48+1,5+8,75)/0,68 = 85,66 (não cabe); faixa >=79: (48+1,5+19)/0,68 = 100,74
    assert p == pytest.approx(100.90)
    assert resultado(canal, p, 48, 0.6).margem >= 0.15


def test_margem_sempre_atingida_e_preco_menor_nao_atinge():
    for canal in CANAIS:
        for custo in (2, 5, 9.9, 15, 34.98, 48, 60, 120, 400):
            for peso in (0.1, 0.6, 1.5, 6):
                for margem in (0.06, 0.15):
                    p = preco_para_margem(canal, custo, peso, margem)
                    assert p is not None
                    assert resultado(canal, p, custo, peso).margem >= margem - 1e-9
                    # nenhum ,90 abaixo dele atinge a margem
                    q = p - 1
                    while q > 0.9:
                        assert resultado(canal, q, custo, peso).margem < margem - 1e-9, (canal.nome, custo, q)
                        q -= 1


@pytest.mark.skipif(shutil.which("soffice") is None, reason="LibreOffice não instalado")
def test_planilha_bate_com_o_codigo(tmp_path):
    import openpyxl

    from gerar_planilha import CANAIS as CANAIS_PLAN, PRODUTOS_EXEMPLO, gerar

    origem = gerar(tmp_path / "calc.xlsx")
    saida = tmp_path / "recalc"
    subprocess.run(["soffice", "--headless", "--calc", "--convert-to", "xlsx", "--outdir", str(saida),
                    str(origem)], check=True, capture_output=True, timeout=180)
    wb = openpyxl.load_workbook(saida / "calc.xlsx", data_only=True)

    lista = wb["Lista"]
    for i, (_, _, custo, peso) in enumerate(PRODUTOS_EXEMPLO):
        r = 6 + i
        for c, canal in enumerate(CANAIS_PLAN):
            minimo = lista.cell(r, 6 + 2 * c).value
            alvo = lista.cell(r, 7 + 2 * c).value
            assert minimo == pytest.approx(preco_para_margem(canal, custo, peso, 0.06)), (r, canal.nome)
            assert alvo == pytest.approx(preco_para_margem(canal, custo, peso, 0.15)), (r, canal.nome)
        menor = min(CANAIS_PLAN, key=lambda k: preco_para_margem(k, custo, peso, 0.15))
        assert lista.cell(r, 6 + 2 * len(CANAIS_PLAN)).value == menor.nome

    sim = wb["Simulador"]
    for c, canal in enumerate(CANAIS_PLAN):
        r = 11 + c
        alvo = preco_para_margem(canal, 34.98, 0.6, 0.15)
        esperado = resultado(canal, alvo, 34.98, 0.6)
        assert sim.cell(r, 3).value == pytest.approx(alvo)
        assert sim.cell(r, 12).value == pytest.approx(esperado.lucro), canal.nome
        assert sim.cell(r, 13).value == pytest.approx(esperado.margem)
        assert sim.cell(r, 14).value == "Na meta"
