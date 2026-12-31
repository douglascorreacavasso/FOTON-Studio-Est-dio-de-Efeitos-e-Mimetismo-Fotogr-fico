# Aprendizado P16 — composição editável e exportação verificável 
31/12/2026. Nota técnica para revisão. **Não contém código ou assets da candidata nem instala ou modifica este programa.**
 
Caderno R3 P16: melhorar bancadas próprias de composição, não clonar Canva/Canvas. Pesquisa de referência publicada: [complemento da rodada 18](https://github.com/douglascorreacavasso/DOCUMENTA-O-BASE/blob/88eb8f86281f2930cf9df1a3e0cb710396998d2b/programas/CROMAVEU/pesquisa-online-20261231/rodada-18-complemento.md).
 
## Observações e critérios transferíveis
- Separar documento editável (ID, geometria, ordem Z, tokens) de saída raster/vetorial. Operações de edição em grupo devem ser atômicas e gerar um único passo de histórico; cancelar arrasto restaura prévia sem persistir alterações. Rejeitar alvos fora da tela, vínculo inválido e base desatualizada.
- No incremento candidato do CROMAVÉU, o modelo e histórico nativos permanecem; seleção temporária de camadas não redefine grupos persistentes. Translação, escala uniforme, alinhamento, distribuição e ordem Z foram exercitados; dois modelos autorais foram inseridos em tela vazia.
- Exportação proporcional por dimensão exige declaração de autoria/autorização, verifica SVG seguro e hashes document/SVG; não implica reflow nem rasterização, não inclui ativos externos ou dados vinculados. Interface candidata preserva editor nativo e não se conecta a conta de terceiros.
- Provas isoladas da frente CROMAVÉU: 21 testes novos (100 cenários determinísticos incluídos), 43 regressões nativas de código, 13 verificações do renderer real em browser headless, zero erros JS; duas provas de referências privadas intencionalmente omitidas. Zero respostas HTTP externas no fixture com tráfego externo bloqueado; tentativas do ambiente de browser ficaram registradas. Não se trata de teste deste programa parceiro, homologação de produção nem transferência automática de aprendizado.
 
## Referências de origem
[Canva Design Editing API](https://www.canva.dev/docs/apps/design-editing/), [WHATWG HTML canvas](https://html.spec.whatwg.org/multipage/canvas.html), [W3C CSS Transforms 1](https://www.w3.org/TR/css-transforms-1/), [W3C Pointer Events](https://www.w3.org/TR/pointerevents/). Documentações consultadas para capacidades e contratos; sem cópia de layout, template, código, marca ou ativo. Licenças de redistribuição não presumidas.

## Aplicação futura no FOTON
O README público documenta projetos em camadas (.foton), máscaras, LUT, efeitos e exportação fotográfica não destrutiva. Essas são responsabilidades existentes, não devem ser duplicadas no editor de composição. Uma eventual ponte opt-in precisa comprovar formato raster suportado, máscara explícita, canal alpha, perfil de cor, dimensões, origem, licença e recibo; o SVG editável permanece com o compositor. Nunca converter automaticamente camada oculta em arte aprovada nem assumir equivalência cromática.
Gates propostos, não executados no FOTON: duas imagens próprias sintéticas, transparência e máscara, erro de perfil/versão/hash, cancelamento, revisão visual e retorno à origem. Testar conversão contra oráculo e fluxo nativo antes de instalar. Nenhum projeto, pixel ou dado pessoal constitui insumo desta nota.
