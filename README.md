# Linha do Norte

[Painel público](https://linha-comboios-23dez26.gazolo.chatgpt.site/) dos Alfa Pendular e Intercidades no troço entre Lisboa e Porto Campanhã.

## Atualização diária

O painel acompanha as viagens todos os dias entre as **05h00 e as 02h00**, à hora de Lisboa. Entre a meia-noite e as 05h00 mantém o dia de serviço anterior. A primeira recolha do novo dia verifica a lista completa. A partir daí, as recolhas automáticas preservam as chegadas confirmadas e verificam os restantes serviços.

O objetivo é iniciar uma recolha de 10 em 10 minutos. Cada ciclo prepara o seguinte antes de consultar a IP. O estado **Waiting** no [GitHub Actions](https://github.com/gazolo/linha-comboios/actions/workflows/atualizar.yml) indica que o próximo ciclo está a aguardar a hora indicada no título. O temporizador do ambiente `linha-norte-intervalo` tem de estar configurado para **9 minutos**. O relógio compensa os segundos restantes até à hora prevista para evitar que o tempo de recolha se acumule. Durante a pausa noturna o relógio continua a funcionar sem consultar a IP. Um agendamento independente verifica duas vezes por hora se é preciso reiniciá-lo.

O GitHub pode atrasar as execuções. A hora de atualização é registada após cada recolha válida, mesmo se todos os comboios já tiverem chegado. A hora de consulta em cada ficha continua a indicar a última confirmação individual. A publicação depende também do tempo de resposta da IP. O painel procura novas publicações enquanto está visível e ao regressar ao separador. Perto dos 10 minutos, verifica o GitHub com maior frequência. A partir dos 15 minutos sem uma atualização válida, avisa que a recolha está atrasada durante o horário de serviço. Mantém a tabela se o GitHub estiver inacessível.

## Atualizar também a pedido

1. Abrir **Actions → Atualizar Linha do Norte → Run workflow** no GitHub.
2. Escolher **main**, deixar o campo do temporizador vazio e iniciar a execução.
3. Após a publicação, carregar em **Atualizar** no painel para ler o último ficheiro do GitHub.

A recolha manual requer permissão de escrita no repositório, verifica todos os números e não altera o temporizador. Para parar a sequência, desativar o workflow e cancelar o ciclo em espera. Para a retomar, reativar o workflow e aguardar a verificação de recuperação.

O relógio usa o token temporário do GitHub para pedir a execução seguinte. A recolha tem permissões separadas para publicar `dados.json`. Não requer uma chave pessoal, chamadas a modelos, uma conversa ou uma tarefa no ChatGPT. A sequência automática fica limitada a este repositório público.

## Fontes e limites

- O programa obtém a data em Portugal continental e consulta as [fichas públicas da IP](https://servicos.infraestruturasdeportugal.pt/pt-pt/horarios) por número de comboio. A recolha é sequencial. Se a IP recusar o acesso, a execução termina sem publicar.
- A lista de números baseia-se no [horário da CP](https://www.cp.pt/info/documents/20117/595709/comboios-alfa-pendular-intercidades-lisboa-norte-sul.pdf) em vigor a 13 de dezembro de 2026. A referência de 23 de dezembro inclui 36 viagens. O programa também procura os IC 522, 525, 526 e 527, sujeitos ao calendário. É necessário rever a lista se a CP mudar a numeração ou se a IP mudar o formato da página.
- O quadro inclui serviços que percorrem Lisboa Oriente, Coimbra-B e Porto Campanhã, mesmo quando a viagem começa ou acaba fora do eixo. Mostra apenas o troço da Linha do Norte. Os estados e os atrasos são os da viagem completa. A última passagem fica limitada ao troço.
- Quando a sequência e as horas da IP coincidem com a referência em `horarios.json`, o painel usa as partidas da CP e a chegada ao fim do troço. Em caso de divergência, um asterisco identifica horas de referência da IP que podem corresponder à chegada.
- Uma viagem só conta como realizada perante confirmação da IP. A falta de resultados nunca é interpretada como supressão. Uma consulta parcial pode manter registos anteriores do mesmo dia. O painel mostra um aviso e a hora de cada consulta. Sem cobertura suficiente, a execução falha e conserva a publicação anterior.
- Os ficheiros devem estar na raiz do repositório público `gazolo/linha-comboios`, no ramo `main`, preservando a pasta `.github/workflows`. O site lê os dados deste endereço. Não é necessário voltar a publicar o site.

## Teste local

Com Python 3.11 ou superior, instalar `playwright==1.62.0`, executar `python -m playwright install chromium` e depois `python -m unittest -q`. Para testar a recolha em disco, executar `python atualizar.py`. A execução local não publica dados no GitHub.
