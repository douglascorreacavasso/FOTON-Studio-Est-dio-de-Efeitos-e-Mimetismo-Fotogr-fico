# FOTON QA315.3 — homologação localizada: Edge Windows / restauração durante edição

25/12/2026. **Candidata**, sem substituir EXE instalado, versão estável ou main.

## Prova real

[Execução GitHub Actions 51766837375](https://github.com/douglascorreacavasso/FOTON-Studio-Est-dio-de-Efeitos-e-Mimetismo-Fotogr-fico/actions/runs/51766837375), job 160034711382, commit testado `ccedcbc65e34968dca477a404fe284299736923e`; Windows Server 2022; Edge 159.0.4402.55, Pillow 12.3.0, NumPy 2.5.5, Playwright 1.66.1. Runner standard público; nenhum serviço instalado no computador físico.

A cópia original portátil autorizada foi recuperada com SHA256 `aafda71f95ef0a583134b63b20824d5b681b059bc3afc4e81ee18284771c7acd`, 27/27 pins de fontes/ativos conferidos. Somente o subconjunto de 14 arquivos necessário à aplicação HTTP local foi preservado nesta pasta com pins byte-exatos. Os PNGs distribuídos são cartas sintéticas autorais sem fotos, metadados pessoais ou credenciais. JS candidata SHA256 `f77091146790a0d4a2c3f88ec769ef6ad48baf7213d1d50433262017913017ad`. A inversão estrita dos dois pontos corrigidos gera o baseline QA315.2 SHA256 `f47d3f2d854a9237efb035df69cfb966c47a5f10bbcaba5a68dcc8a18d41a1bf`. Nenhuma recomposição por texto corrompido.

## Método

Com a interface nativa em Edge, importa imagem sintética inédita 256×160, aplica exposição real pelo HTTP Python de FOTON, seleciona máscara por interação de ponteiro, solicita segunda edição com exposição distinta. O backend real calcula a resposta; a rota Playwright somente segura e libera a entrega ao navegador após a ação do usuário. As três ações (Restaurar Original, Fundo Original, Desfazer) e controle (sem intervenção) são feitas em larguras 1440 e 390. Compara SHA256 dos pixels RGBA reais: DOM renderizado em imagem lida pelo canvas real, projeto JSON baixado, PNG exportado; também original, histórico, máscara, busy liberado, erros JS.

| Braço | Casos | Verificações aprovadas |
|---|---:|---:|
| QA315.2 baseline | 8 | 40/64 |
| QA315.3 candidata | 8 | 64/64 |

Em **todos os seis casos** de restauração/original/desfazer no baseline, pixels visíveis, pixels do projeto, pixels PNG exportados e histórico ficaram incorretos após a resposta tardia. A candidata preserva todos os quatro aspectos em todos os seis casos. Ambos os controles passam (a resposta deve ser aceita, não descartada). Máscara, original, busy e erros JS estão corretos em todos os casos. Zero tentativas externas no navegador. São oito verificações por caso, **não oito funcionalidades diferentes**.

O [recibo JSON completo](evidence/proof.json) contém hashes de pixels, histórico e estado de máscara dos 16 casos. As 16 capturas reais (8/8 por braço), mais a imagem sintética de entrada, estão em `evidence/`. Exemplos: [baseline desktop](evidence/baseline-1440-restore.png) / [candidata desktop](evidence/candidate-1440-restore.png); [baseline móvel](evidence/baseline-390-restore.png) / [candidata móvel](evidence/candidate-390-restore.png). Não são mockups. O navegador foi executado em headless, viewports CSS; não afirmamos uso de smartphone físico.

**Limites:** somente bancada Editar, corrida de resposta, exportação/projeto, máscara por ponteiro nos dois viewports. Não homologado EXE, outras três bancadas, todas as larguras, zoom/scroll completo, lote ou fidelidade estética. O processamento foi feito em API local real, não a partir de resultado em cache. Próxima etapa independente: prova por UI das outras bancadas e integração Windows física; não repetir este teste sem alteração ou novo cenário necessário.

Reprodução: workflow `.github/workflows/foton-qa3153-edge.yml` e `test_edge.py`; o harness recusa saída existente e valida os pins antes de iniciar. Nenhum peso, banco ou arquivo do usuário modificado.
