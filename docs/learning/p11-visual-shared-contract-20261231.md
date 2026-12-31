# Aprendizado P11 — contrato compartilhado visual

Prova isolada e sintética, 26/26 testes Windows, seis blobs FOTON de origem própria e um adaptador manual derivado previamente pinado. Árvore de origem FOTON: 2bafbb919d19bc0ca5bde178f5cbbccb7c8e9eef. Nenhum runtime instalado/modificado. Nenhum ativo real, perfil, projeto ou código de terceiros incluído nesta nota.

- Reutilizar ajustes.pincel para traço com pressão e seleção; não duplicar motor.
- Reutilizar fotografia.aplicar_lut com transformação sRGB → luz linear → ganho EV → sRGB. EV +1 dobra intensidade antes da saturação; testar clipping e não inferir perfil ICC.
- Reutilizar máscara manual alfa sem ampliar alfa original. Não confundir isso com segmentação geral.
- camadas.Projeto.renderizar para comparar a composição normal. A prévia achatada não autoriza substituição do projeto editável.
- Prévia vinculada a entrada/saída, aprovação explícita, invalidação de proposta obsoleta, histórico reversível e recibos imutáveis.
- Se o adaptador específico não foi demonstrado (vetor, borracha, textura gerada, integração nativa de múltiplos hosts), produzir abstenção em vez de fabricar execução. Diferença de bordas é diagnóstico, não aprovação de repetição visual.
- Próximo passo: integrar o contrato nas mesas existentes preservando modelos editáveis, sem criar um aplicativo por especialista. Exigir prova no runtime real e controles de cor/perfil antes de adoção.

O código candidato permanece reservado ao responsável. Este registro não publica o programa nem estabelece licença para redistribuir o host.
