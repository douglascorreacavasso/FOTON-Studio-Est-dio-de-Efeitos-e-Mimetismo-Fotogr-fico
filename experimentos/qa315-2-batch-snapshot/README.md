# FOTON QA315.2 — snapshot isolado de receita do lote (candidata experimental)

A QA315.1 havia comprovado a preservação da sessão em lote estático, mas não a homogeneidade quando a referência, a intensidade ou a mesa mudavam durante a leitura assíncrona e a sequência de requisições. A auditoria executou o JavaScript exato presente no executável portátil e no stage: SHA256 `14c6ede2d6df3e85da1ca780c942f80275f1a9a2106d71149d083d74a5bffd27`. Nenhuma fotografia pessoal utilizada.

## Resultado no Windows físico, 24/12/2026

| Cinco gates × quatro cenários (controle, alteração antes da leitura, entre arquivos, substituição dos parâmetros/mesa) | Base | Candidata em memória |
| --- | ---: | ---: |
| Receita de início do lote constante | 1/4 | 4/4 |
| Ordem e identificador dos arquivos | 4/4 | 4/4 |
| Alinhamento desativado para lote | 4/4 | 4/4 |
| Nomes de downloads | 4/4 | 4/4 |
| Original e resultado da sessão intactos | 4/4 | 4/4 |
| Total | **17/20** | **20/20** |

A fixação captura a referência `ref:reference` e os valores primitivos de `params` em cópia rasa no instante da seleção, antes do primeiro `await`. Cada requisição sobrescreve esses dois campos do estado vivo, mantendo o arquivo respectivo. Não altera parâmetros da sessão e não relaxa validações. O candidato resultante tem SHA256 `f47d3f2d854a9237efb035df69cfb966c47a5f10bbcaba5a68dcc8a18d41a1bf`.

## Reproduzir

`node audit.cjs <studio.js do stage QA315.1> <studio.js empacotado em _internal/app/studio_web/>`

O script recusa divergência de fonte ou contexto, executa ambos os braços e verifica os totais. `--emit-candidate` escreve o texto da alteração no stdout para eventual materialização **em cópia isolada**; a auditoria padrão não escreve arquivos. Prova em `proof.json`. DOM/FileReader e fetch simulados com agendamento controlado no Node VM; código real do projeto, não navegador ou API Python real nesta rodada. Os 48+17 gates anteriores não foram recontados.

Não houve alteração do PC (modo de leitura), compilação, instalação, promoção, teste de fidelidade visual, nem múltiplos lotes concorrentes. Próxima etapa: build portátil candidato e teste em Edge headless real com referências e fotografias sintéticas distintas, mudança de mesa e parâmetros durante lote, comparação de pixels contra o motor de óptica nativo e preservação de hashes.
