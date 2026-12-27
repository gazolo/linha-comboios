# Linha do Norte

[Painel público](https://linha-comboios-23dez26.gazolo.chatgpt.site/) dos Alfa Pendular, Intercidades e InterRegionais entre Lisboa, Porto Campanhã, Braga, Guimarães e Valença.

## Atualização diária

O painel acompanha as viagens todos os dias entre as **05h00 e as 02h00**, à hora de Lisboa. Entre a meia-noite e as 05h00 mantém o dia de serviço anterior. A primeira recolha do novo dia verifica a lista completa. A partir daí, as recolhas automáticas preservam as chegadas confirmadas e verificam os restantes serviços.

## Escolher a frequência

Abrir [Actions → Frequência de atualização](https://github.com/gazolo/linha-comboios/actions/workflows/frequencia.yml), escolher **Run workflow**, manter **main**, selecionar o modo e confirmar. A escolha fica guardada em `dados.json` até à próxima alteração.

- **10 minutos** consulta os comboios a cada ciclo do temporizador.
- **60 minutos** consulta os comboios de hora a hora. O GitHub verifica o relógio de 10 em 10 minutos, mas salta a recolha nos ciclos intermédios. Uma mudança de frequência é aplicada até ao próximo ciclo ativo.
- **Parado** suspende as consultas automáticas à IP. As verificações do agendamento continuam a arrancar para ler o modo e terminam sem recolher. Uma consulta já iniciada pode terminar. A tabela continua disponível.

Nos dois modos ativos, o GitHub prepara um ciclo de 10 minutos com o temporizador de 9 minutos no ambiente `linha-norte-intervalo` e ajusta os segundos restantes. Se o relógio falhar, o processo `recuperar` repete a verificação uma vez sem depender desse ambiente. Quando o relógio funciona, é normal ver `recuperar` como ignorado.

Em paralelo, o agendamento dos minutos 03, 13, 23, 33, 43 e 53 verifica o ficheiro por iniciativa própria. Pode recolher dados em atraso mesmo se existir um temporizador pendente. Se não detetar um ciclo recente, volta a iniciar a sequência. Uma verificação pode terminar sem consulta quando o intervalo ainda não passou. O GitHub pode atrasar ou omitir execuções agendadas. A hora no painel é uma previsão do início da recolha e a publicação ocorre alguns minutos depois.

Apenas uma recolha de cada vez pode publicar. Se os dados ou a frequência mudarem enquanto outra execução está em fila, o processo verifica a versão antes de abrir o navegador e novamente antes de gravar.

O intervalo é contado desde o início da última recolha automática publicada (`cycle_at`, em segundos Unix). Se uma recolha falhar, o relógio volta a tentar no ciclo seguinte. O novo dia de serviço tem prioridade sobre o intervalo. A hora de verificação só muda após uma recolha válida. O site sinaliza atrasos de pelo menos cinco minutos sobre o intervalo escolhido.

## Atualizar também a pedido

1. Abrir **Actions → Atualizar Linha do Norte → Run workflow** no GitHub.
2. Escolher **main**, deixar o campo do temporizador vazio e iniciar a execução.
3. Após a publicação, carregar em **Atualizar** no painel para ler o último ficheiro do GitHub.

A recolha manual requer permissão de escrita no repositório, verifica todos os números e não altera o temporizador.

O relógio usa o token temporário do GitHub para pedir a execução seguinte. A recolha tem permissões separadas para publicar `dados.json`. Não requer uma chave pessoal, chamadas a modelos, uma conversa ou uma tarefa no ChatGPT. A sequência automática fica limitada a este repositório público.

## Fontes e limites

- O programa obtém a data em Portugal continental e consulta as [fichas públicas da IP](https://servicos.infraestruturasdeportugal.pt/pt-pt/horarios) por número de comboio. A recolha é sequencial. Se a IP recusar o acesso, a execução termina sem publicar.
- A lista de números baseia-se no [horário da CP](https://www.cp.pt/info/documents/20117/595709/comboios-alfa-pendular-intercidades-lisboa-norte-sul.pdf) em vigor a 13 de dezembro de 2026. A referência de 23 de dezembro inclui 36 viagens. O programa também procura os IC 522, 525, 526 e 527, sujeitos ao calendário. É necessário rever a lista se a CP mudar a numeração ou se a IP mudar o formato da página.
- Para AP e IC, o quadro inclui serviços que percorrem Lisboa Oriente, Coimbra-B e Porto Campanhã, mesmo quando a viagem começa ou acaba fora do eixo. Os AP 140–145 e IC 720–723 incluem Famalicão, Nine e Braga, com horários da CP em `braga.json`. O IC 620 inclui Guimarães, Vizela, Santo Tirso e Trofa antes de Porto Campanhã. O IC 730 de Valença para Lisboa circula de segunda a sábado. Se faltar o registo da IP destes dois IC, o painel apresenta o horário previsto da CP nos respetivos dias de circulação como «Por confirmar». Os restantes percursos são limitados ao eixo Lisboa–Porto. Os estados e os atrasos são os da viagem completa. A última passagem fica limitada ao troço.
- Quando a sequência e as horas da IP coincidem com a referência em `horarios.json`, o painel usa as partidas da CP e a chegada ao fim do troço. Em caso de divergência, um asterisco identifica horas de referência da IP que podem corresponder à chegada.
- Uma viagem só conta como realizada perante confirmação da IP. A falta de resultados nunca é interpretada como supressão. Uma consulta parcial pode manter registos anteriores do mesmo dia. O painel mostra um aviso e a hora de cada consulta. Sem cobertura suficiente, a execução falha e conserva a publicação anterior.
- Os ficheiros devem estar na raiz do repositório público `gazolo/linha-comboios`, no ramo `main`, preservando a pasta `.github/workflows`. O site lê os dados deste endereço. Não é necessário voltar a publicar o site.

## InterRegionais

O ficheiro `ir.json` contém os troços apresentados, por ordem de circulação, com estação, chegada e partida. Quando a CP só indica uma hora, os dois campos são iguais. A IP determina os serviços disponíveis em cada data. As horas do quadro são as partidas da CP e a chegada ao fim do troço se a sequência coincidir e as horas da IP forem compatíveis. Nos outros casos assinalados com * são referências da IP.

- [Linha do Norte](https://www.cp.pt/info/documents/20117/595711/comboios-regionais-lisboa-porto.pdf) — IR 820 Porto Campanhã–Lisboa Santa Apolónia e IR 821 Entroncamento–Porto Campanhã, em dias específicos. O IR 830 faz o percurso Valença–Figueira da Foz e o IR 831 é apresentado de Alfarelos a Nine.
- [Linha do Minho](https://www.cp.pt/info/documents/20117/595711/comboios-regionais-porto-valenca-minho.pdf) e [Linha de Braga](https://www.cp.pt/info/documents/20117/595715/comboios-urbanos-porto-braga.pdf) — a ligação de e para Braga exige transbordo em Nine. O painel indica o horário habitual dos urbanos 15272 e 15213 em separado. A circulação dos urbanos não é monitorizada. Os IR 850, 854 e 856 ligam Valença a Porto Campanhã e o IR 852 segue até Porto São Bento. Estes quatro serviços do Minho e os IR 830 e 831 aparecem com o horário diário da CP e estado por confirmar quando não há dados da IP.
- [Ramal de Tomar](https://www.cp.pt/info/documents/20117/595711/comboios-regionais-lisboa-tomar.pdf) — IR 930 a 933 no troço Lisboa–Entroncamento, nos dias úteis.

Se a CP alterar os percursos, atualizar também a referência IR do site em `dist/dados.js`.

## Teste local

Com Python 3.11 ou superior, instalar `playwright==1.62.0`, executar `python -m playwright install chromium` e depois `python -m unittest -q`. Para testar a recolha em disco, executar `python atualizar.py`. A execução local não publica dados no GitHub.
