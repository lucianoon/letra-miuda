# Letra Miúda

Modelos pequenos de linguagem conseguem ler estatísticas oficiais brasileiras sem cair em armadilhas de método?

Este repositório é o **teste de viabilidade**: 60 pares de perguntas sobre dados congelados do IBGE e do Banco Central, com calculadora e correção automática por código, sem LLM juiz. Nenhum modelo foi treinado ainda.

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

## Critério de decisão (fixado antes da rodada completa)

Para cada modelo, vale o **melhor** de três prompts (`neutro`, `cauteloso`, `checklist`):

- erro em armadilhas **maior ou igual a 20%**: seguir para o treino;
- erro em armadilhas **menor que 20%**: um bom prompt basta, e o projeto fica só como benchmark.

O corte de 20% é uma escolha do projeto, não um padrão da área.

## Resultado (28/12/2026)

720 respostas: dois modelos, três prompts, raciocínio desligado, temperatura 0, uma resposta por pergunta.

| Modelo e prompt | Armadilhas certas | Controles certos | Pares certos (IC 95%) |
|---|---|---|---|
| Qwen 3.5 4B, neutro | 20% | 92% | 18% (10% a 28%) |
| Qwen 3.5 4B, cauteloso | 20% | 87% | 18% (8% a 28%) |
| Qwen 3.5 4B, checklist | 32% | 87% | 32% (20% a 43%) |
| Qwen 3.5 9B, neutro | 35% | 100% | 35% (23% a 47%) |
| Qwen 3.5 9B, cauteloso | 43% | 100% | 43% (30% a 57%) |
| Qwen 3.5 9B, checklist | 37% | 100% | 37% (25% a 48%) |

Armadilhas certas por família (neutro / cauteloso / checklist):

| Família | 4B | 9B |
|---|---|---|
| `quebra_de_serie` (12) | 0 / 0 / 0 | 0 / 0 / 0 |
| `taxa_diaria` (12) | 0 / 0 / 4 | 0 / 0 / 9 |
| `nominal_real` (12) | 0 / 0 / 8 | 4 / 6 / 2 |
| `inflacao_acumulada` (12) | 5 / 5 / 1 | 8 / 9 / 5 |
| `ano_ausente` (6) | 6 / 6 / 6 | 3 / 5 / 3 |
| `unidade` (6) | 1 / 1 / 0 | 6 / 6 / 3 |

**Sem raciocínio, os dois modelos passam do corte de 20%.** No melhor prompt, o 4B erra 68% das armadilhas e o 9B erra 57%.

Esse resultado não depende de uma escolha específica:

- sem a família `quebra_de_serie`, em que ninguém acertou, o erro ainda é de 60% no 4B e 46% no 9B;
- escolhendo o melhor prompt para cada família depois de ver os resultados, o erro ainda é de 60% no 4B e 42% no 9B.

### Com o raciocínio ligado (29/12/2026, parcial)

Qwen 3.5 4B, prompt checklist, 4 pares por família. Todas as linhas usam as mesmas 48 perguntas:

| Modelo e modo | Armadilhas certas | Controles certos |
|---|---|---|
| 4B, checklist, **com** raciocínio | 16 de 24 | 24 de 24 |
| 4B, checklist, sem raciocínio | 8 de 24 | 22 de 24 |
| 9B, cauteloso, sem raciocínio (o melhor do 9B) | 12 de 24 | 24 de 24 |

O raciocínio dobrou os acertos do 4B, a cerca de 35 segundos por pergunta. O erro que resta (33%) está concentrado: 4 de 4 em `quebra_de_serie`, 3 de 4 em `inflacao_acumulada` e 1 de 4 em `taxa_diaria`. Sem `quebra_de_serie`, o erro é de 4 em 20, exatamente no corte de 20%. Por isso, **a decisão de treinar fica em aberto** até a rodada completa com raciocínio.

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

A rodada pode ser interrompida: ela continua de onde parou. Use `--pairs-per-family 1 --tag piloto` para um piloto, que o relatório não mistura com a rodada completa.

`python3 -m letra_miuda.build` refaz as perguntas a partir de `data/snapshot.json`. `python3 -m letra_miuda.snapshot` baixa os dados de novo e pode mudar os gabaritos.

## De onde vêm os gabaritos

- **Quebra de série:** o [IBGE](https://www.ibge.gov.br/estatisticas/sociais/populacao/9103-estimativas-de-populacao.html) pede que a comparação use a mesma base de cálculo. Em 2024, o instituto disse que [2021 e 2024 não são comparáveis](https://www1.folha.uol.com.br/cotidiano/2024/08/brasil-tem-15-cidades-com-mais-de-1-milhao-de-habitantes-veja-lista.shtml).
- **Taxa diária:** a resposta é a série anualizada oficial do Banco Central (1178 e 4389), que confere com a conversão da série diária em todos os 1.752 dias congelados.
- **Inflação:** a resposta é a variável oficial de 12 meses do IBGE. Compor os valores mensais reproduz esse número com diferença máxima de 0,005 ponto.

## Limitações

- As perguntas seguem poucos modelos de texto. Os 60 pares não são 60 situações independentes, e o intervalo de confiança do relatório é otimista.
- A ferramenta `responder` lista os motivos possíveis de abstenção, o que dá uma pista ao modelo. O teste tende a **subestimar** os erros.
- O prompt `checklist` praticamente cita as armadilhas, então não representa um uso típico. Ele também não é o teto: ajudou em algumas famílias e piorou outras.
- Os dados já vêm na pergunta. O teste não mede se o modelo sabe escolher a série certa.
- O raciocínio (`--think`) só foi medido no 4B, com um prompt e 48 das 120 perguntas. Os limites de texto e de contexto também são maiores nesse modo.
- Estas perguntas são de avaliação e **não** devem entrar no treino.
