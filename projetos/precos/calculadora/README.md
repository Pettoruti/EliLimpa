# Calculadora de preço por canal

A planilha é `projetos/precos/Calculadora_Precos_por_Canal.xlsx`. Abra no Excel ou no Google Planilhas:

- **Simulador:** um produto; mostra preço mínimo, preço alvo, lucro e margem em cada canal, e testa um preço.
- **Lista:** vários produtos; preço mínimo e alvo por canal e o canal com o menor preço alvo.
- **Tarifas:** comissões, tarifas fixas, frete grátis por peso, imposto, margens e embalagem (tudo editável).

Canais: Mercado Livre Clássico e Premium, Shopee, Amazon DBA, Magalu e TikTok Shop.

Para regerar a planilha depois de mudar as tarifas em `calculadora.py`:

    python3 projetos/precos/calculadora/gerar_planilha.py

Testes (comparam a planilha recalculada no LibreOffice com a conta do código):

    python3 -m pytest projetos/precos/calculadora -q
