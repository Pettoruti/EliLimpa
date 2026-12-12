"""Gera a planilha Calculadora_Precos_por_Canal.xlsx.

Uso:
    python3 projetos/precos/calculadora/gerar_planilha.py [saida.xlsx]

As tarifas vêm de calculadora.py. Depois de gerada, a planilha é
independente: tudo nela é fórmula, e as tarifas podem ser trocadas na aba
"Tarifas" sem rodar nada de novo.
"""

from __future__ import annotations

import sys
from pathlib import Path

from openpyxl import Workbook
from openpyxl.formatting.rule import CellIsRule
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter as col
from openpyxl.worksheet.datavalidation import DataValidation

from calculadora import CANAIS, FRETE, FRETE_COLUNAS, MAX_FAIXAS, PREMISSAS

AQUI = Path(__file__).resolve().parent
SAIDA_PADRAO = AQUI.parent / "Calculadora_Precos_por_Canal.xlsx"

# Produtos de exemplo: código, produto, custo, peso (kg).
# Custos e pesos da planilha de viabilidade da Amazon (consulta de 19/11/2026).
PRODUTOS_EXEMPLO = [
    ("7898925601000", "Limpa Fossa Enzmax 500g", 34.98, 0.6),
    ("16714", "Papel Higiênico Cai-Cai Baby 10.000 folhas", 58.81, 3.3),
    ("15347", "Copo 500ml PP Ultra tira 50 un", 7.225, 0.4),
    ("11632", "Papel Interfolha Ouropel 2000 fls", 43.64, 1.9),
    ("16285", "Papel Toalha Interfolha Toppel 22x21", 8.55, 0.6),
    ("17115", "Kit 10 Esponjas Scotch-Brite", 12.00, 0.16),
    ("10470", "Cera Brilho Fácil Incolor 750ml", 19.18, 0.85),
    ("18174", "Sabão em Pó Assim Triplação 800g", 8.18, 0.88),
    ("15744", "Espanador de Penas Nomo Color N30", 12.41, 0.155),
    ("15745", "Espanador de Penas Nomo Color N40", 13.04, 0.171),
    ("15745-15744-KIT", "Kit 2 Espanadores N40 + N30", 25.45, 0.283),
    ("972351", "Rodo Limpa Vidros 2 em 1 Cabo Extensível", 23.40, 0.35),
    ("13835", "Gel Adesivo Sanitário Leve Brisa 6 aplicações", 8.61, 0.06),
    ("74468763609", "Percarbonato de Sódio Calisul 500g", 13.38, 0.55),
    ("13321", "Cera Líquida Tacolac Autobrilho 500ml", 18.78, 0.59),
    ("972369", "Pulverizador Perfect 1 Litro", 10.37, 0.25),
    ("14494", "Copo Descartável 180ml PP 100 un", 4.28, 0.21),
    ("LEAL040FPT", "Saco de Lixo Leal 40L Preto Fino 100 un", 24.75, 1.33),
    ("10939", "Bobina Picotada AltaPlast 20x30 700 sacos", 41.28, 1.6),
    ("19779", "Papel Higiênico Ness FD 4 rolos 30m", 4.52, 0.48),
    ("972258-K2", "Kit 2 Panos de Chão Microfibra 50x60 Perfect Pro", 11.78, 0.27),
    ("10017", "Balde 20L Arqplast Reforçado", 11.94, 0.564),
]

LINHAS_LISTA = 150  # linhas prontas na aba Lista

# ---- layout da aba Tarifas ----
P_IMPOSTO, P_ALVO, P_MIN, P_EMB1, P_EMB2, P_PESO = (f"Tarifas!$B${r}" for r in range(4, 10))
LINHA_CAB_CANAIS = 12
LINHA_CANAL0 = 13
LINHA_CAB_FRETE = LINHA_CANAL0 + MAX_FAIXAS * len(CANAIS) + 2
LINHA_FRETE0 = LINHA_CAB_FRETE + 1
LINHA_FRETE_FIM = LINHA_FRETE0 + len(FRETE) - 1

# ---- layout da aba Cálculo ----
# A custo | B embalagem | C peso | depois, por canal: frete, mínimo, alvo | ajudantes
N = len(CANAIS)
C_FRETE0 = 4
C_MIN0 = C_FRETE0 + N
C_ALVO0 = C_MIN0 + N
C_AJUDA0 = C_ALVO0 + N

AMARELO = PatternFill("solid", fgColor="FFF2CC")
CINZA = PatternFill("solid", fgColor="D9D9D9")
AZUL = PatternFill("solid", fgColor="DDEBF7")
VERMELHO = PatternFill("solid", fgColor="F8CBAD")
VERDE = PatternFill("solid", fgColor="C6EFCE")
NEGRITO = Font(bold=True)
TITULO = Font(bold=True, size=14)
FINA = Side(style="thin", color="BFBFBF")
BORDA = Border(left=FINA, right=FINA, top=FINA, bottom=FINA)
REAIS = '"R$" #,##0.00'
PCT = "0.0%"


def linha_canal(c: int, t: int = 0) -> int:
    return LINHA_CANAL0 + c * MAX_FAIXAS + t


def faixa_ref(c: int, coluna: str) -> str:
    """Intervalo absoluto de uma coluna das faixas do canal c na aba Tarifas."""
    return f"Tarifas!${coluna}${linha_canal(c)}:${coluna}${linha_canal(c, MAX_FAIXAS - 1)}"


def cabecalho(ws, linha: int, textos: list[str], fill=CINZA):
    for i, t in enumerate(textos, start=1):
        cel = ws.cell(linha, i, t)
        cel.font = NEGRITO
        cel.fill = fill
        cel.border = BORDA
        cel.alignment = Alignment(wrap_text=True, vertical="center", horizontal="center")


def aba_tarifas(wb):
    ws = wb.create_sheet("Tarifas")
    ws["A1"] = "TARIFAS E PREMISSAS (células amarelas podem ser editadas)"
    ws["A1"].font = TITULO
    ws["A2"] = ("Conferidas em 12/12/2026. As tarifas mudam: quando um canal avisar mudança, "
                "troque aqui e a planilha toda se atualiza.")

    premissas = [
        ("Imposto (Simples Nacional)", PREMISSAS["imposto"], PCT),
        ("Margem alvo", PREMISSAS["margem_alvo"], PCT),
        ("Margem mínima", PREMISSAS["margem_minima"], PCT),
        ("Embalagem até o peso limite (R$)", PREMISSAS["embalagem_ate_limite"], REAIS),
        ("Embalagem acima do peso limite (R$)", PREMISSAS["embalagem_acima_limite"], REAIS),
        ("Peso limite da embalagem (kg)", PREMISSAS["peso_limite_embalagem"], "0.00"),
    ]
    for i, (rotulo, valor, fmt) in enumerate(premissas):
        r = 4 + i
        ws.cell(r, 1, rotulo)
        cel = ws.cell(r, 2, valor)
        cel.fill = AMARELO
        cel.number_format = fmt
        cel.border = BORDA

    cabecalho(ws, LINHA_CAB_CANAIS, [
        "Canal", "Ads/afiliados (% do preço)", "Faixa de preço: de (R$)",
        "até, sem incluir (R$)", "Comissão (% do preço)", "Tarifa fixa por item (R$)",
        "Vendedor paga frete grátis? (S/N)", "Coluna da tabela de frete", "Observação",
    ])
    validacao_sn = DataValidation(type="list", formula1='"S,N"', allow_blank=True)
    ws.add_data_validation(validacao_sn)
    for c, canal in enumerate(CANAIS):
        r0 = linha_canal(c)
        ws.cell(r0, 1, canal.nome).font = NEGRITO
        cel = ws.cell(r0, 2, canal.extra)
        cel.fill, cel.number_format = AMARELO, PCT
        ws.cell(r0, 8, canal.coluna_frete or "")
        ws.cell(r0, 9, canal.obs)
        for t in range(MAX_FAIXAS):
            r = r0 + t
            f = canal.faixas[t] if t < len(canal.faixas) else None
            valores = [f.de, f.ate, f.comissao, f.fixo, "S" if f.soma_frete else "N"] if f else [None] * 5
            fmts = [REAIS, REAIS, PCT, REAIS, "@"]
            for k, (v, fmt) in enumerate(zip(valores, fmts)):
                cel = ws.cell(r, 3 + k, v)
                cel.fill, cel.number_format, cel.border = AMARELO, fmt, BORDA
            validacao_sn.add(ws.cell(r, 7))
            if f and f.obs:
                ws.cell(r, 9, f.obs) if t else ws.cell(r, 9, f"{canal.obs} {f.obs}".strip())
            for k in (1, 2, 8):
                ws.cell(r, k).border = BORDA
        # faixa de cor alternada para separar os canais
        if c % 2:
            for t in range(MAX_FAIXAS):
                for k in (1, 8, 9):
                    ws.cell(r0 + t, k).fill = AZUL

    ws.cell(LINHA_CAB_FRETE - 1, 1, "FRETE GRÁTIS PAGO PELO VENDEDOR (pedidos a partir de R$ 79), por peso. "
            "Valores de referência: confira no painel de cada canal.").font = NEGRITO
    cabecalho(ws, LINHA_CAB_FRETE, ["Peso a partir de (kg)"] + FRETE_COLUNAS)
    for i, linha in enumerate(FRETE):
        for k, v in enumerate(linha):
            cel = ws.cell(LINHA_FRETE0 + i, 1 + k, v)
            cel.fill, cel.border = AMARELO, BORDA
            cel.number_format = "0.00" if k == 0 else REAIS

    r = LINHA_FRETE_FIM + 3
    ws.cell(r, 1, "FONTES E RESSALVAS").font = NEGRITO
    fontes = [
        "Mercado Livre: comissão Clássico 12-14% e Premium 17-19% em Casa; custo fixo abaixo de R$ 79 "
        "(até 2 kg) R$ 6,25 / 7,45 / 8,75 por faixa, no máximo metade do preço (vendedorix.com.br, 2026). "
        "Acima de 2 kg o custo fixo é maior. Frete grátis a partir de R$ 79; reputação verde tem até 50% de desconto.",
        "Shopee (CNPJ): até R$ 79,99 20% + R$ 4,50 (desde 01/10/2026); R$ 80-99,99 14% + R$ 16; "
        "R$ 100-199,99 14% + R$ 20; a partir de R$ 200 14% + R$ 26; abaixo de R$ 8 a tarifa fixa é metade do preço "
        "(kntria.com.br, 14/11/2026).",
        "Amazon: Casa 12% com mínimo de R$ 2; Mais Vantagens 2,5% a partir de R$ 40; DBA R$ 4,50 / 6,50 / 6,75 "
        "abaixo de R$ 79 (oficial); acima de R$ 79 o DBA é provisório (planilha Viabilidade_Amazon, 19/11/2026).",
        "Magalu: comissão de referência 18% + R$ 5 por item; coparticipação no frete acima de R$ 79 "
        "(cowimi.com.br, 03/10/2026). Novos vendedores: 9,9% por 90 dias. A grade por categoria fica no Portal do Seller.",
        "TikTok Shop: abaixo de R$ 50 10% + R$ 4; a partir de R$ 50 6% + R$ 6 (desde 15/07/2026); "
        "Programa de Taxas de Envio 6% com teto de R$ 50 (CADERNO-tiktok.md, 11/12/2026).",
        "Tabela de frete: estimativas para produtos pequenos; troque pelos valores do seu painel.",
    ]
    for i, t in enumerate(fontes, start=1):
        ws.cell(r + i, 1, "• " + t)

    for letra, largura in zip("ABCDEFGHI", [34, 14, 14, 14, 14, 14, 16, 16, 70]):
        ws.column_dimensions[letra].width = largura
    ws.freeze_panes = f"A{LINHA_CAB_CANAIS + 1}"
    return ws


def formulas_calculo(ws, r: int, custo: str, peso: str, emb: str):
    """Escreve a linha r da aba Cálculo a partir das células de origem."""
    ws.cell(r, 1, f'=IF({custo}="","",{custo})')
    ws.cell(r, 2, f'=IF({emb}<>"",{emb},IF(N({peso})<={P_PESO},{P_EMB1},{P_EMB2}))')
    ws.cell(r, 3, f"=N({peso})")
    a, b, cp = f"$A{r}", f"$B{r}", f"$C{r}"
    ajuda = C_AJUDA0
    tabela_frete = f"Tarifas!$A${LINHA_FRETE0}:${col(len(FRETE_COLUNAS) + 1)}${LINHA_FRETE_FIM}"
    cab_frete = f"Tarifas!$A${LINHA_CAB_FRETE}:${col(len(FRETE_COLUNAS) + 1)}${LINHA_CAB_FRETE}"
    for c in range(N):
        r0 = linha_canal(c)
        col_frete = f"Tarifas!$H${r0}"
        extra = f"Tarifas!$B${r0}"
        ws.cell(r, C_FRETE0 + c,
                f'=IF({col_frete}="",0,VLOOKUP({cp},{tabela_frete},MATCH({col_frete},{cab_frete},0),TRUE))')
        frete = f"${col(C_FRETE0 + c)}{r}"
        for alvo_idx, margem in enumerate((P_MIN, P_ALVO)):
            inicio = ajuda
            for t in range(MAX_FAIXAS):
                rt = linha_canal(c, t)
                de, ate, pct, fixo, flag = (f"Tarifas!${k}${rt}" for k in "CDEFG")
                divisor = f"(1-{pct}-{extra}-{P_IMPOSTO}-{margem})"
                preco = f'({a}+{b}+{fixo}+IF({flag}="S",{frete},0))/{divisor}'
                candidato = f"MAX(0.9,ROUNDUP(ROUND(MAX({preco},{de})-0.9,6),0)+0.9)"
                ws.cell(r, ajuda,
                        f'=IF(OR({de}="",{a}=""),"",IF({divisor}<=0,"",'
                        f'IF({candidato}<IF({ate}="",1E+15,{ate}),{candidato},"")))')
                ajuda += 1
            faixa = f"{col(inicio)}{r}:{col(ajuda - 1)}{r}"
            destino = (C_MIN0 if alvo_idx == 0 else C_ALVO0) + c
            ws.cell(r, destino, f'=IF({a}="","",IF(COUNT({faixa})=0,"não fecha",MIN({faixa})))')


def aba_calculo(wb):
    ws = wb.create_sheet("Cálculo")
    ws.cell(1, 1, "Custo")
    ws.cell(1, 2, "Embalagem")
    ws.cell(1, 3, "Peso")
    for c, canal in enumerate(CANAIS):
        ws.cell(1, C_FRETE0 + c, f"Frete {canal.nome}")
        ws.cell(1, C_MIN0 + c, f"Mín. {canal.nome}")
        ws.cell(1, C_ALVO0 + c, canal.nome)  # nome limpo: usado em "menor preço alvo em"
    ws.cell(1, C_AJUDA0, "Ajudantes: preço candidato por canal, margem e faixa")
    # linha 2 = Simulador; linhas 3.. = Lista
    formulas_calculo(ws, 2, "Simulador!$B$5", "Simulador!$B$6", "Simulador!$B$7")
    for i in range(LINHAS_LISTA):
        rl = 6 + i
        formulas_calculo(ws, 3 + i, f"Lista!$C${rl}", f"Lista!$D${rl}", f"Lista!$E${rl}")
    ws.sheet_state = "hidden"
    return ws


def aba_lista(wb):
    ws = wb.create_sheet("Lista")
    ws["A1"] = "PREÇO MÍNIMO E PREÇO ALVO POR CANAL"
    ws["A1"].font = TITULO
    ws["A2"] = ("Preencha as colunas amarelas. Preço mínimo dá a margem mínima e preço alvo dá a margem alvo "
                "(aba Tarifas), já terminando em ,90. 'não fecha' = nenhum preço dá essa margem no canal.")
    ws["A3"] = ("Exemplos: custos e pesos da planilha de viabilidade da Amazon (19/11/2026). "
                "Confira o custo no Bling antes de usar.")
    ws["A3"].font = Font(italic=True, color="7F7F7F")
    cab = ["Código Bling", "Produto", "Custo (R$, com DIFAL)", "Peso (kg)", "Embalagem (R$, opcional)"]
    for canal in CANAIS:
        cab += [f"{canal.nome}\nmínimo", f"{canal.nome}\nalvo"]
    cab += ["Menor preço alvo em"]
    cabecalho(ws, 5, cab)
    ws.row_dimensions[5].height = 48
    for i in range(LINHAS_LISTA):
        r = 6 + i
        rc = 3 + i
        if i < len(PRODUTOS_EXEMPLO):
            for k, v in enumerate(PRODUTOS_EXEMPLO[i]):
                ws.cell(r, 1 + k, v)
        for k in range(1, 6):
            cel = ws.cell(r, k)
            cel.fill, cel.border = AMARELO, BORDA
        ws.cell(r, 3).number_format = REAIS
        ws.cell(r, 4).number_format = "0.000"
        ws.cell(r, 5).number_format = REAIS
        for c in range(N):
            for j, origem in enumerate((C_MIN0, C_ALVO0)):
                cel = ws.cell(r, 6 + 2 * c + j, f"=Cálculo!{col(origem + c)}{rc}")
                cel.number_format, cel.border = REAIS, BORDA
                if j == 1:
                    cel.font = NEGRITO
        alvos = f"Cálculo!${col(C_ALVO0)}{rc}:${col(C_ALVO0 + N - 1)}{rc}"
        nomes = f"Cálculo!${col(C_ALVO0)}$1:${col(C_ALVO0 + N - 1)}$1"
        cel = ws.cell(r, 6 + 2 * N,
                      f'=IF($C{r}="","",IF(COUNT({alvos})=0,"—",INDEX({nomes},1,MATCH(MIN({alvos}),{alvos},0))))')
        cel.border = BORDA
    ws.column_dimensions["A"].width = 16
    ws.column_dimensions["B"].width = 42
    for k in range(3, 6):
        ws.column_dimensions[col(k)].width = 12
    for k in range(6, 6 + 2 * N):
        ws.column_dimensions[col(k)].width = 13
    ws.column_dimensions[col(6 + 2 * N)].width = 22
    ws.freeze_panes = "C6"
    return ws


def aba_simulador(wb):
    ws = wb.create_sheet("Simulador", 0)
    ws["A1"] = "SIMULADOR DE PREÇO POR CANAL"
    ws["A1"].font = TITULO
    ws["A2"] = ("Preencha as células amarelas. Para testar um preço, escreva na coluna 'Preço para testar'; "
                "em branco, a conta usa o preço alvo.")
    entradas = [
        ("Produto", "Limpa Fossa Enzmax 500g", None),
        ("Custo (R$, com DIFAL)", 34.98, REAIS),
        ("Peso (kg)", 0.6, "0.000"),
        ("Embalagem (R$, opcional)", None, REAIS),
    ]
    for i, (rot, val, fmt) in enumerate(entradas):
        r = 4 + i
        ws.cell(r, 1, rot).font = NEGRITO
        cel = ws.cell(r, 2, val)
        cel.fill, cel.border = AMARELO, BORDA
        if fmt:
            cel.number_format = fmt
    ws["C7"] = "=\"em branco: \"&TEXT(Cálculo!B2,\"0.00\")&\" pela regra de peso\""
    ws["C7"].font = Font(italic=True, color="7F7F7F")
    ws["A8"] = "=\"Margem mínima \"&TEXT(" + P_MIN + ",\"0%\")&\" e margem alvo \"&TEXT(" + P_ALVO + ",\"0%\")&\" (aba Tarifas).\""

    cab = ["Canal", "Preço mínimo", "Preço alvo", "Preço para testar", "Preço usado na conta",
           "Comissão e ads", "Tarifa fixa", "Frete grátis", "Imposto", "Embalagem", "Custo",
           "Lucro", "Margem", "Situação"]
    cabecalho(ws, 10, cab)
    ws.row_dimensions[10].height = 32
    for c, canal in enumerate(CANAIS):
        r = 11 + c
        r0, r1 = linha_canal(c), linha_canal(c, MAX_FAIXAS - 1)
        ws.cell(r, 1, canal.nome).font = NEGRITO
        ws.cell(r, 2, f"=Cálculo!{col(C_MIN0 + c)}2")
        ws.cell(r, 3, f"=Cálculo!{col(C_ALVO0 + c)}2")
        ws.cell(r, 4).fill = AMARELO
        ws.cell(r, 5, f'=IF(D{r}<>"",D{r},IF(ISNUMBER(C{r}),C{r},""))')
        na_faixa = (f"(Tarifas!$C${r0}:$C${r1}<>\"\")*(Tarifas!$C${r0}:$C${r1}<=E{r})"
                    f"*(Tarifas!$D${r0}:$D${r1}>E{r})")
        ws.cell(r, 6, f'=IF(E{r}="","",E{r}*(SUMPRODUCT({na_faixa}*Tarifas!$E${r0}:$E${r1})+Tarifas!$B${r0}))')
        ws.cell(r, 7, f'=IF(E{r}="","",SUMPRODUCT({na_faixa}*Tarifas!$F${r0}:$F${r1}))')
        ws.cell(r, 8, f'=IF(E{r}="","",SUMPRODUCT({na_faixa}*(Tarifas!$G${r0}:$G${r1}="S"))*Cálculo!{col(C_FRETE0 + c)}2)')
        ws.cell(r, 9, f'=IF(E{r}="","",E{r}*{P_IMPOSTO})')
        ws.cell(r, 10, f'=IF(E{r}="","",Cálculo!$B$2)')
        ws.cell(r, 11, f'=IF(E{r}="","",$B$5)')
        ws.cell(r, 12, f'=IF(E{r}="","",E{r}-F{r}-G{r}-H{r}-I{r}-J{r}-K{r})')
        ws.cell(r, 13, f'=IF(E{r}="","",L{r}/E{r})')
        ws.cell(r, 14, f'=IF(E{r}="","",IF(M{r}<{P_MIN}-0.00001,"Abaixo da mínima",'
                       f'IF(M{r}<{P_ALVO}-0.00001,"Entre a mínima e o alvo","Na meta")))')
        for k in range(1, 15):
            cel = ws.cell(r, k)
            cel.border = BORDA
            if 2 <= k <= 12:
                cel.number_format = REAIS
        ws.cell(r, 13).number_format = PCT
        ws.cell(r, 3).font = NEGRITO

    faixa_margem = f"M11:M{10 + N}"
    ws.conditional_formatting.add(faixa_margem, CellIsRule(operator="lessThan", formula=[P_MIN], fill=VERMELHO))
    ws.conditional_formatting.add(faixa_margem, CellIsRule(operator="lessThan", formula=[P_ALVO], fill=AMARELO))
    ws.conditional_formatting.add(faixa_margem, CellIsRule(operator="greaterThanOrEqual", formula=[P_ALVO], fill=VERDE))

    r = 12 + N
    ws.cell(r, 1, "Lucro = preço − comissão e ads − tarifa fixa − frete grátis − imposto − embalagem − custo. "
                  "Margem = lucro ÷ preço.")
    ws.cell(r + 1, 1, "Os preços mínimo e alvo já pulam faixas ruins: se subir para R$ 79 faz o frete grátis "
                      "entrar, o preço sugerido considera isso.")
    larguras = [24, 13, 13, 13, 13, 13, 11, 11, 11, 11, 11, 12, 10, 22]
    for k, w in enumerate(larguras, start=1):
        ws.column_dimensions[col(k)].width = w
    return ws


def aba_como_usar(wb):
    ws = wb.create_sheet("Como usar")
    linhas = [
        ("COMO USAR A CALCULADORA", TITULO),
        ("", None),
        ("1. Simulador: um produto por vez. Ponha custo e peso e veja, para cada canal, o preço mínimo, "
         "o preço alvo e o lucro. Escreva um preço em 'Preço para testar' para ver a margem dele.", None),
        ("2. Lista: vários produtos de uma vez. Cada linha mostra o preço mínimo e o alvo em cada canal "
         "e o canal onde o preço alvo fica mais baixo.", None),
        ("3. Tarifas: comissões, tarifas fixas, frete grátis por peso, imposto, margens e embalagem. "
         "Tudo amarelo pode ser trocado.", None),
        ("", None),
        ("Regras da conta", NEGRITO),
        ("• Custo: use o custo do Bling, que já costuma ter o DIFAL de 6% das compras de fora de SP.", None),
        ("• Imposto: 4% do Simples Nacional sobre o preço.", None),
        ("• Embalagem: R$ 1,50 até 1 kg e R$ 3,00 acima, se a coluna de embalagem ficar em branco.", None),
        ("• Preço mínimo e alvo terminam em ,90 e são o menor preço que dá a margem, olhando todas as "
         "faixas de tarifa do canal.", None),
        ("• Frete grátis: entra só nas faixas marcadas com S (Mercado Livre, Magalu e Amazon DBA a partir "
         "de R$ 79), pelo peso do produto.", None),
        ("• Ads e afiliados: ponha a % na aba Tarifas (coluna B) para o canal onde paga anúncio ou afiliado.", None),
        ("", None),
        ("Cuidados", NEGRITO),
        ("• A tabela de frete e o DBA acima de R$ 79 são estimativas: confira no painel do canal.", None),
        ("• No Mercado Livre, acima de 2 kg o custo fixo abaixo de R$ 79 é maior do que o da tabela.", None),
        ("• Magalu: 18% é a referência; confirme a comissão da categoria no Portal do Seller.", None),
        ("• Para regerar a planilha com tarifas novas pelo código: "
         "python3 projetos/precos/calculadora/gerar_planilha.py", None),
    ]
    for i, (t, fonte) in enumerate(linhas, start=1):
        cel = ws.cell(i, 1, t)
        if fonte:
            cel.font = fonte
    ws.column_dimensions["A"].width = 130
    return ws


def gerar(saida: Path = SAIDA_PADRAO) -> Path:
    wb = Workbook()
    wb.remove(wb.active)
    aba_simulador(wb)
    aba_lista(wb)
    aba_tarifas(wb)
    aba_como_usar(wb)
    aba_calculo(wb)
    wb.active = 0
    saida.parent.mkdir(parents=True, exist_ok=True)
    wb.save(saida)
    return saida


if __name__ == "__main__":
    destino = Path(sys.argv[1]) if len(sys.argv) > 1 else SAIDA_PADRAO
    print(gerar(destino))
