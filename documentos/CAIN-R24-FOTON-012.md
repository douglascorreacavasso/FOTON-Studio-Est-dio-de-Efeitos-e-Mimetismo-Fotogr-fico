# FOTON Studio 0.12.0 candidato - CAIN R24
Base da versão instalada 0.11.0, commit d3b2a43c3113b79df83289541542da66d7cba996. Executável instalado com SHA256 0909bb9b483100bb7c412dc48b3c5ff1a97c5eea25be44d296850732f3687389 verificado contra recibo anterior. A interface existente não é redesenhada.
 
No botão de variações: baseline de 12 receitas conhecidas; R24 real planeja 12 combinações de parâmetros em 3 famílias; cada plano é replayado independentemente. Usa apenas efeitos globais originais e disponíveis no app, preservando dimensão, alfa e original. R19 continua como gate de segurança finito e fallback explícito, e a sua memória SQLite de preferências por projeto permanece intacta. Sem remoção de marcas, classificação de pessoas, cópia ou inferência estética como verdade. Sem treinamento neural desta versão.
 
Mimetismo: calibrador conhecido primeiro. Somente erro RGB normalizado residual acima de 0.02 aciona R24; candidata aprovada precisa superar resultado conhecido em >0.002, após re-renderização full e confirmação de hash/gate. Se não conseguir, retorna método conhecido. Feedback não é gravado automaticamente na memória CAIN. O grafo do host continua com sua finalidade original, separado.
 
Candidato fonte. Testes sintéticos reproduzíveis; não afirma ganho universal. O guard existente exige 10.5 GiB de RAM livre na construção do pacote local, portanto não construir nem instalar enquanto estiver abaixo desse limite. A versão instalada não foi alterada e o produto antigo está preservado.
