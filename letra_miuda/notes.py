"""Notas metodológicas que podem acompanhar os dados (opção --nota).

A nota é a mesma na armadilha e no controle. Ela informa a base de cada ano e a regra do IBGE,
mas não diz quais anos podem ser comparados: essa conclusão fica para o modelo.

Fontes:
- 2021: https://biblioteca.ibge.gov.br/visualizacao/livros/liv101849.pdf
- 2024 em diante e regra de comparação: https://www.ibge.gov.br/np_download/novoportal/documentos_institucionais/Esclarecimentos_prestados_pela_DPE_estimativas_das_populacoes_municipais_20260909.pdf
"""

NOTES = {
    "quebra_de_serie": (
        "Estimativas de 2020 e 2021: calculadas com as Projeções da População, Revisão 2018, e a tendência de crescimento "
        "entre os Censos 2000 e 2010. Estimativas de 2024 e 2025: calculadas com as Projeções da População, Revisão 2024, e a "
        "tendência de crescimento entre os Censos 2010 e 2022. A comparação temporal das estimativas deve levar em consideração "
        "a edição das Projeções da População que serviu de base, garantindo que seja feita sob a mesma base de cálculo."),
}


def with_note(item: dict) -> dict:
    return {**item, "dados": {**item["dados"], "nota_metodologica": NOTES[item["familia"]]}}
