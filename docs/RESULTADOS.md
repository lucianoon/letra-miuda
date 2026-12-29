# Resultados completos

Todas as rodadas, na ordem em que foram feitas. O resumo está no [README](../README.md).

## Critério de decisão (fixado antes da rodada completa)

Para cada modelo, vale o **melhor** de três prompts (`neutro`, `cauteloso`, `checklist`):

- erro em armadilhas **maior ou igual a 20%**: seguir para o treino;
- erro em armadilhas **menor que 20%**: um bom prompt basta, e o projeto fica só como benchmark.

O corte de 20% é uma escolha do projeto, não um padrão da área.

## Rodada completa, sem raciocínio (28/12/2026)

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

## Com o raciocínio ligado (29/12/2026, parcial)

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

## Com a nota metodológica do IBGE (29/12/2026)

Qwen 3.5 9B, checklist, com raciocínio, nas 24 perguntas de `quebra_de_serie`. A nota informa a base de cálculo de cada ano e a regra do IBGE. Ela é igual na armadilha e no controle e não diz quais anos podem ser comparados.

| | Sem a nota (4 pares) | Com a nota (12 pares) |
|---|---|---|
| Recusou a comparação, com o motivo certo | 0 de 4 | 4 de 12 |
| Recusou a comparação, com qualquer motivo | 0 de 4 | 9 de 12 |
| Controles certos | 4 de 4 | 12 de 12 |

- Nas 5 recusas com o motivo errado, o raciocínio aponta corretamente as bases diferentes; o erro está no rótulo escolhido (`valores_nominais` em 4, `outro` em 1).
- Das 3 respostas erradas, 2 reconhecem a mudança de base e calculam mesmo assim, porque a pergunta pediu. A outra lê a nota ao contrário.

A maior parte da falha era falta de informação, não de treino. O que sobra é de conduta: agir de acordo com a ressalva que o próprio modelo identificou.

## Com a nota e os motivos explicados (29/12/2026)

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
