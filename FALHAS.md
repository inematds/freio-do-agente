# Falhas corrigidas

| Data | O que quebrou | Menor correção | Tipo |
|---|---|---|---|
| 20/12/2026 | A bancada esperava evento bruto de um movimento que reposicionava o cursor. O vigia esperava uma linha de inicialização emitida somente após atividade e o formato da tecla bruta podia vir sem a linha de flags. | Injetar movimento relativo XTEST, esperar a listagem de dispositivos mestres e acompanhar pressão e soltura de Esc. A bancada isolada passou. | infra |
