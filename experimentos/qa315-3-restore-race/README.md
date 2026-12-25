# FOTON QA315.3 — preservar a restauração durante processamento (candidata experimental)

25/12/2026. Recuperação do ZIP FOTON-QA315.1-FONTE-PORTATIL.zip da Library, SHA256 aafda71f95ef0a583134b63b20824d5b681b059bc3afc4e81ee18284771c7acd. Os 27 pins de ativos/fontes do lineage.json foram conferidos. Fonte JS QA315.1 SHA256 14c6ede2d6df3e85da1ca780c942f80275f1a9a2106d71149d083d74a5bffd27; a rotina original QA315.2 foi usada apenas para emitir a alteração (sem recontar os testes anteriores), resultando SHA256 f47d3f2d854a9237efb035df69cfb966c47a5f10bbcaba5a68dcc8a18d41a1bf. Não se usou JS GitHub QA315.1 com texto divergente (SHA256 58c2696f01ed31aabd20bf95be02637feb206d2161cf36024bad0e9555a2c43d; 98 substituições U+FFFD).

**Falha nova:** ao Restaurar Original, selecionar a camada original ou Desfazer enquanto uma edição está em andamento, a resposta tardia do fetch repõe a imagem editada já descartada e o histórico reaparece. A alteração mínima invalida a geração de trabalho antes dos três comandos; o guard já existente descarta a resposta e libera busy. Original e máscara mantidos conforme ação.

| Gate × 4 cenários (controle, restore, original, undo) | QA315.2 | QA315.3 candidata |
|---|---:|---:|
| Original preservado |4/4|4/4|
| Resultado correto após resposta tardia |1/4|4/4|
| Histórico correto |1/4|4/4|
| Máscara respeitada |4/4|4/4|
| Busy liberado |4/4|4/4|
| Total |14/20|20/20|

Código de handlers real em Node VM, ordem assíncrona controlada, DOM e fetch de teste; a função de renderização foi substituída por no-op para isolar estado, sem alegar teste GUI. Nenhuma imagem pessoal, nenhum perfil externo. Candidata byte-exata SHA256 f77091146790a0d4a2c3f88ec769ef6ad48baf7213d1d50433262017913017ad. Sintaxe Node aprovada.

**Navegador real e EXE ainda bloqueados:** wrapper /usr/bin/chromium sem /usr/lib/chromium/chromium; uma tentativa isolada do instalador oficial Playwright headless recebeu HTTP 403 do CDN (retentativas automáticas interrompidas). Não se mediu CSS/layout, pointer, zoom, scroll, quatro módulos visuais ou pixels nativos; não se recontaram provas antigas. Nenhum EXE compilado, instalado ou promovido. Próximo passo: usar Chromium/Edge real já disponível e os ativos autorais do ZIP exato, revalidar quatro módulos e larguras, pointer/máscara/zoom/scroll, lote QA315.2, restauração QA315.3, depois build portátil e regressão.

Reprodução: em pasta isolada, derive stage-candidate/app/studio_web/studio.js a partir do ZIP QA315.1 usando o gerador QA315.2 --emit-candidate, confira f47d3f...; execute audit-restore.cjs com cwd na pasta, sem sobrescrever prova anterior. Compare logs e SHA. Não substitua instalação ou main.
