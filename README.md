# Linha do Norte

[Painel público](https://linha-comboios-23dez26.gazolo.chatgpt.site/) dos Alfa Pendular e Intercidades no troço entre Lisboa e Porto Campanhã.

## Atualizar a pedido

1. Abrir **Actions → Atualizar Linha do Norte → Run workflow** no GitHub.
2. Escolher **main**, iniciar a execução e aguardar a conclusão.
3. No painel, carregar em **Atualizar**. O botão consulta o último ficheiro publicado no GitHub. O endereço público pode demorar alguns minutos a refletir uma alteração.

A recolha só é iniciada por quem tem permissão de escrita no repositório. O workflow usa o token temporário do GitHub para publicar exclusivamente `dados.json`. Não requer uma chave pessoal, chamadas a modelos, uma conversa ou uma tarefa no ChatGPT. Não há execução periódica.

## Fontes e limites

- O programa obtém a data em Portugal continental e consulta as [fichas públicas da IP](https://servicos.infraestruturasdeportugal.pt/pt-pt/horarios) por número de comboio. A recolha é sequencial. Se a IP recusar o acesso, a execução termina sem publicar.
- A lista de números baseia-se no [horário da CP](https://www.cp.pt/info/documents/20117/595709/comboios-alfa-pendular-intercidades-lisboa-norte-sul.pdf) em vigor a 13 de dezembro de 2026. A referência de 23 de dezembro inclui 36 viagens. O programa também procura os IC 522, 525, 526 e 527, sujeitos ao calendário. É necessário rever a lista se a CP mudar a numeração ou se a IP mudar o formato da página.
- O quadro inclui serviços que percorrem Lisboa Oriente, Coimbra-B e Porto Campanhã, mesmo quando a viagem começa ou acaba fora do eixo. Mostra apenas o troço da Linha do Norte. Os estados e os atrasos são os da viagem completa. A última passagem fica limitada ao troço.
- Quando a sequência e as horas da IP coincidem com a referência em `horarios.json`, o painel usa as partidas da CP e a chegada ao fim do troço. Em caso de divergência, um asterisco identifica horas de referência da IP que podem corresponder à chegada.
- Uma viagem só conta como realizada perante confirmação da IP. A falta de resultados nunca é interpretada como supressão. Uma consulta parcial pode manter registos anteriores do mesmo dia. O painel mostra um aviso e a hora de cada consulta. Sem cobertura suficiente, a execução falha e conserva a publicação anterior.
- Os ficheiros devem estar na raiz do repositório público `gazolo/linha-comboios`, no ramo `main`, preservando a pasta `.github/workflows`. O site lê os dados deste endereço. Não é necessário voltar a publicar o site.

## Teste local

Com Python 3.11 ou superior, instalar `playwright==1.62.0`, executar `python -m playwright install chromium` e depois `python -m unittest -q`. Para testar a recolha em disco, executar `python atualizar.py`. A execução local não publica dados no GitHub.
