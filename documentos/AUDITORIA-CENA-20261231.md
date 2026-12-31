# FOTON — auditoria de recriação semântica, 31/12/2026

Base funcional 61770b4 (candidato MOTRIZ visual FOTON 0.12.1). Os branches de aprendizado MIRAGEM, P16 e P11 não foram modificados.

A bancada de recriação antes tratava o `all()` dos bastões emissores como aprovação do resultado. Isso não avalia a lâmpada, a parede ou a preservação da composição inteira. Agora o laboratório:
- confere identidade SHA-256 do recorte original, geometria, máscara parcial e tipo RGB8;
- mede preservação exata fora da máscara e bloqueia exportação se houver alteração indevida, mesmo em modo experimental;
- mantém os gates de picos discretos dos dois bastões;
- acrescenta medida independente de suporte cromático quente, deslocamento axial/lateral e cobertura da lâmpada; se a referência não der suporte, abstém;
- identifica parede e material como não avaliados e exige confirmação para exportação experimental; não afirma fotorealismo, recuperação de textura perdida ou identidade semântica.

Testes em nuvem: 58/58 da suíte com visão opcional ativada, incluindo cinco casos novos de auditoria, render real na fixture sintética, retirada de lâmpada, alteração fora de máscara, identidade e guardas de recorte/máscara. Não se usou imagem do usuário nem se gravou original; UI gráfica Windows e resultado visual real aguardam PC.
