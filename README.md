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
- O prompt `checklist` praticamente cita as armadilhas. Ele mede o teto do que um prompt consegue, não um uso típico.
- Os dados já vêm na pergunta. O teste não mede se o modelo sabe escolher a série certa.
- O raciocínio fica desligado por padrão, porque é lento no Mac. Ligá-lo (`--think`) pode reduzir os erros e deve ser medido antes de gastar com treino.
- Estas perguntas são de avaliação e **não** devem entrar no treino.
