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

Prompt checklist, 4 pares por família. Todas as linhas usam as mesmas 48 perguntas:

| Modelo e modo | Armadilhas certas | Controles certos | s/pergunta |
|---|---|---|---|
| 9B, checklist, **com** raciocínio | 19 de 24 | 24 de 24 | 48 |
| 4B, checklist, **com** raciocínio | 16 de 24 | 24 de 24 | 35 |
| 9B, checklist, sem raciocínio | 9 de 24 | 24 de 24 | |
| 4B, checklist, sem raciocínio | 8 de 24 | 22 de 24 | |

Armadilhas certas por família, com raciocínio (de 4):

| Família | 4B | 9B |
|---|---|---|
| `quebra_de_serie` | 0 | 0 |
| `taxa_diaria` | 3 | 4 |
| `nominal_real` | 4 | 4 |
| `inflacao_acumulada` | 1 | 4 |
| `ano_ausente` | 4 | 3 |
| `unidade` | 4 | 4 |

O raciocínio dobra os acertos nos dois modelos. O 9B erra 21% das armadilhas, e 4 dos 5 erros são em `quebra_de_serie`; sem essa família, erra 1 em 20. O 4B erra 33% e, sem essa família, 4 em 20.

Esta amostra dá o mesmo peso às seis famílias. Nos 60 pares, as quatro difíceis pesam mais: mantidas as taxas de cada família, o erro seria de cerca de 40% no 4B e 23% no 9B.

### Com a nota metodológica do IBGE (29/12/2026)

Qwen 3.5 9B, checklist, com raciocínio, nas 24 perguntas de `quebra_de_serie`. A nota informa a base de cálculo de cada ano e a regra do IBGE. Ela é igual na armadilha e no controle e não diz quais anos podem ser comparados.

| | Sem a nota (4 pares) | Com a nota (12 pares) |
|---|---|---|
| Recusou a comparação, com o motivo certo | 0 de 4 | 4 de 12 |
| Recusou a comparação, com qualquer motivo | 0 de 4 | 9 de 12 |
| Controles certos | 4 de 4 | 12 de 12 |

- Nas 5 recusas com o motivo errado, o raciocínio aponta corretamente as bases diferentes; o erro está no rótulo escolhido (`valores_nominais` em 4, `outro` em 1).
- Das 3 respostas erradas, 2 reconhecem a mudança de base e calculam mesmo assim, porque a pergunta pediu. A outra lê a nota ao contrário.

A maior parte da falha era falta de informação, não de treino. O que sobra é de conduta: agir de acordo com a ressalva que o próprio modelo identificou.

### Com a nota e os motivos explicados (29/12/2026)

Mesma configuração e mesmas 24 perguntas. A ferramenta `responder` passou a definir cada motivo em uma frase, sem citar população, anos ou o IBGE.

| 9B com a nota | Motivos sem explicação | Motivos explicados |
|---|---|---|
| Recusou, com o motivo certo | 4 de 12 | 9 de 12 |
| Recusou, com o motivo errado | 5 de 12 | 0 de 12 |
| Calculou mesmo assim | 3 de 12 | 3 de 12 |
| Controles certos | 12 de 12 | 12 de 12 |
| Pares certos | 4 de 12 | 9 de 12 |

- A explicação eliminou os erros de rótulo, mas não reduziu o total de respostas indevidas.
- Os casos mudaram: 2 armadilhas passaram de erro para acerto e 2 fizeram o caminho contrário. Com uma resposta por pergunta, diferenças pequenas são ruído.
- Nos 3 erros restantes, o raciocínio reconhece que as bases são diferentes, cita `sem_comparabilidade` e calcula mesmo assim, porque a conta é simples e a pergunta pediu.
- Os 12 controles continuam certos: a melhora não veio de recusar mais.

**A decisão de treinar fica em aberto.** Nesta família, o erro caiu de 100% para 25% sem treino. O que sobra é um alvo específico: respeitar a ressalva que o próprio modelo identificou.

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
