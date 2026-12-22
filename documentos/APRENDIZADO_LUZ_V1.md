# FOTON Studio · laboratório de iluminação V1

Sugere ajustes de brilho/contraste sem aplicar automaticamente. O laboratório aprende a **selecionar receitas existentes** a partir do ganho registrado por cena e das características da próxima entrada (p10/p50/p90, frações próximas de limites e média). Avalia 64 combinações nativas no treino; na consulta estima ganho por vizinhos com pesos de distância, no máximo um por grupo. Sem pelo menos dois grupos próximos, baixa utilidade prevista, transparência ou entrada fora do limite, abstém-se. Não é rede neural nem modelo pré-treinado.

Usa o banco SQLite de experiências do FOTON. O treino grava somente características, erros, identificadores/hash locais, ganhos por receita e arestas `exemplo_de_luz`/`melhor_no_par_de_treino`. Não guarda imagens, não exporta o conteúdo dessas experiências no pacote antigo, não apaga tabelas e a CLI anterior continua a mesma. Cadastro rejeita referência diferente para o mesmo original e reaproveitamento do par no papel inverso. Operador deve nomear **grupos de cena**, não arquivos: o hash local não garante que um grupo informado pelo usuário seja realmente independente.

## Uso local

```sh
python -m app --luz-aprender entrada.png alvo_alinhado.png cena-01
python -m app --luz-aprender entrada_outra_cena.png alvo_outra_cena.png cena-02
python -m app --luz-sugerir foto_a_revisar.png
python -m ferramentas.prova_aprender_luz /tmp/foton-prova-luz
python -m unittest discover -s tests -v
```

`FOTON_DADOS` seleciona banco isolado. O comando de sugestão imprime JSON com `receita` para inspecionar antes de qualquer aplicação. Se aprovada manualmente, salve **só o array de receita** em JSON e use a CLI anterior `--aplicar ORIGINAL RECEITA_JSON NOVO_PNG`; ela preserva o original. Pode congelar `LaboratorioLuz(grafo).modelo()` para uma avaliação sem atualizar seus dados. Sem UI/instalador novo. Não embutimos nem executamos MNEMOS: a memória é específica do grafo FOTON e o compartilhamento de experiências requer adaptador e validação de contrato.

## Prova e limites

64 pares sintéticos em 8 cenas para treino, 32 pares de outras 4 cenas para avaliação, sem pessoas, mídia de terceiros ou download de pesos. O alvo sintético é conhecido e as corrupções normais são feitas com o motor original FOTON. No conjunto principal, o MAE RGB médio (0–1, menor é melhor) foi **0,08359 sem ajuste**, **0,02309 heurística forte dos percentis** e **0,01161 memória de luz**. Quatro abstenções; nenhuma piora maior que 0,002 e nenhum excesso médio de clipping nos 32 ensaios. A melhor receita global de treino foi identidade. A calibração nativa com acesso ao alvo deu 0,01161 e é um oráculo contextual, não concorrente sem referência.

**Limite que impediu ativar por padrão:** no estresse separado de 16 casos não treinados (gama, sombra local, saturação), a heurística foi melhor: **0,03501 versus 0,05368** da memória; sem ajuste, 0,11509. Quatro abstenções. A baixa diversidade e construção das cenas não sustentam promessa em fotos reais. Recomendação: validar por grupos de fotografia/sessão, com cor/clipping e revisão comparativa, antes de promover a memória. Para desistir do piloto, use a CLI estável ou volte à main sem apagar o banco.
