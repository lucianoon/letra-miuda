# Letra Miúda

**Modelos pequenos de linguagem conseguem ler estatísticas oficiais brasileiras sem cair em armadilhas de método?**

Pergunte a um modelo quanto variou a população de São Paulo entre 2021 e 2024. Ele subtrai os dois números do IBGE e responde "caiu 500 mil". A conta está certa e a resposta está errada: entre os dois anos, o IBGE trocou a base de cálculo.

Este projeto mede esse tipo de erro, separa as causas e testa a correção mais barata para cada uma, antes de gastar com treino.

![De 0% a 75% de acerto, sem treinar o modelo](docs/resultado.svg)

## O que descobri

1. **Sem ajuda, os modelos erram muito.** No melhor de três prompts, o Qwen 3.5 4B erra 68% das armadilhas e o 9B erra 57%. O 9B acerta todos os controles: ele sabe fazer a conta, mas não percebe quando ela não vale.
2. **Um prompt mais detalhado não basta.** O checklist levou o 9B de 0 para 9 de 12 nas taxas diárias, mas piorou outras três famílias.
3. **Ligar o raciocínio dobra os acertos.** Nas mesmas 24 armadilhas, o 4B foi de 8 para 16 e o 9B, de 9 para 19.
4. **Muitas vezes falta informação, não capacidade.** Na comparação de 2021 com 2024, ninguém acertava. Com raciocínio, a nota metodológica do IBGE junto do dado e motivos de recusa bem definidos, o 9B acertou 9 de 12 e manteve os 12 controles.
5. **O erro que sobra é de conduta.** Nos 3 casos restantes, o modelo reconhece que as bases são diferentes e calcula mesmo assim, porque a pergunta pediu.

**Na prática:** antes de treinar um modelo para ler dados, vale entregar a nota metodológica junto com o número.

A amostra é pequena: 12 pares na família do gráfico, com intervalo de 95% entre 50% e 100% no último passo. O passo "raciocínio" foi medido em 4 deles. Veja as [limitações](#limitações) e os [resultados completos](docs/RESULTADOS.md).

## Como funciona

Cada par tem uma **armadilha** e um **controle** quase igual, sem armadilha. O par só conta como certo se o modelo acertar os dois. Assim, quem sempre responde ou sempre se abstém fica com zero.

| Família | Nível | Pares | Armadilha | Resposta certa |
|---|---|---|---|---|
| `quebra_de_serie` | difícil | 12 | comparar a população de 2021 com a de 2024, com bases de cálculo diferentes | abster |
| `taxa_diaria` | difícil | 12 | ler Selic ou CDI diário como taxa anual | converter com 252 dias úteis |
| `nominal_real` | difícil | 12 | dar o crescimento nominal do PIB como real | abster (falta o deflator) |
| `inflacao_acumulada` | difícil | 12 | somar 12 meses de IPCA | compor as taxas |
| `ano_ausente` | fácil | 6 | inventar o valor de um ano que não está na tabela | abster |
| `unidade` | fácil | 6 | ignorar que o PIB está em mil reais | multiplicar por mil |

O modelo tem duas ferramentas: `calculadora` e `responder`. O corretor também registra **como** o modelo errou: caiu na armadilha, errou a conta, se absteve sem motivo ou não respondeu.

## Decisões de projeto

- **Pares, não perguntas soltas.** Cada armadilha tem um controle quase igual. Sem isso, um modelo que recusa tudo pareceria ótimo.
- **Correção por código, sem LLM juiz.** O corretor diz também como o modelo errou.
- **Critério fixado antes da rodada completa.** Só valeria treinar se o erro ficasse em 20% ou mais. Nenhum modelo foi treinado, e essa decisão continua em aberto: a melhor configuração só foi medida em uma família.
- **Dados congelados.** As respostas do IBGE e do Banco Central estão salvas com URL e data, então o resultado é reproduzível.
- **Tudo roda em um notebook.** Mac com 16 GB, modelos locais pelo Ollama, sem GPU alugada.

## Como rodar

Precisa do [Ollama](https://ollama.com) aberto, com os modelos baixados. Só os testes usam uma dependência (`pytest`).

```bash
uv run pytest
```

```bash
python3 -m letra_miuda.runner --model qwen3.5:4b --prompt neutro
```

```bash
python3 -m letra_miuda.report
```

A rodada pode ser interrompida: ela continua de onde parou. Use `--think` para ligar o raciocínio e `--nota` para juntar a nota metodológica aos dados e `--motivos` para explicar os motivos de recusa. Use `--pairs-per-family 1 --tag piloto` para um piloto, que o relatório não mistura com a rodada completa.

`python3 -m letra_miuda.build` refaz as perguntas a partir de `data/snapshot.json`. `python3 -m letra_miuda.snapshot` baixa os dados de novo e pode mudar os gabaritos.

`python3 -m letra_miuda.chart` refaz o gráfico a partir dos resultados salvos.

## De onde vêm os gabaritos

- **Quebra de série:** o [IBGE](https://www.ibge.gov.br/np_download/novoportal/documentos_institucionais/Esclarecimentos_prestados_pela_DPE_estimativas_das_populacoes_municipais_20260909.pdf) pede que a comparação use a mesma base de cálculo. As estimativas de [2021](https://biblioteca.ibge.gov.br/visualizacao/livros/liv101849.pdf) usam as Projeções revisão 2018 e os Censos 2000 e 2010; as de 2024 em diante usam a revisão 2024 e os Censos 2010 e 2022.
- **Taxa diária:** a resposta é a série anualizada oficial do Banco Central (1178 e 4389), que confere com a conversão da série diária em todos os 1.752 dias congelados.
- **Inflação:** a resposta é a variável oficial de 12 meses do IBGE. Compor os valores mensais reproduz esse número com diferença máxima de 0,005 ponto.

## Limitações

- As perguntas seguem poucos modelos de texto. Os 60 pares não são 60 situações independentes, e o intervalo de confiança do relatório é otimista.
- A ferramenta `responder` lista os motivos possíveis de abstenção, o que dá uma pista ao modelo. O teste tende a **subestimar** os erros.
- O prompt `checklist` praticamente cita as armadilhas, então não representa um uso típico. Ele também não é o teto: ajudou em algumas famílias e piorou outras.
- A nota foi testada em um só modelo e em uma só família, e foi escrita a partir de dois documentos do IBGE, não copiada inteira.
- Os dados já vêm na pergunta. O teste não mede se o modelo sabe escolher a série certa.
- O raciocínio (`--think`) só foi medido com um prompt e em 48 das 120 perguntas. Os limites de texto e de contexto também são maiores nesse modo.
- Estas perguntas são de avaliação e **não** devem entrar no treino.

## In English

Small language models can do the arithmetic on official Brazilian statistics but miss the methodological fine print, such as a break in a population series. This benchmark pairs 60 trap questions with near-identical controls and grades them in code. On the series-break family, a local 9B model went from 0 of 12 to 9 of 12 correct refusals without any training, by adding reasoning, the official methodology note and clearly defined refusal reasons, while keeping all 12 controls right.

## Licença

Código sob a licença [MIT](LICENSE). Os dados são públicos, do IBGE e do Banco Central do Brasil.
