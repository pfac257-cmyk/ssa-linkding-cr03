# Ensaios locais de 11 de dezembro de 2026

## Capturas

| Ficheiro | O que se observa |
|---|---|
| [Coleção do proprietário](colecao-local.png) | Após autenticação, o proprietário vê dois bookmarks. A indicação «Shared» aparece em «Bibliografia partilhada». «Plano de estudo» é privado. |
| [Lista pública](partilha-publica.png) | A mesma base de dados, aberta numa sessão de navegador sem autenticação. A ligação «Login» está visível e a lista apresenta apenas «Bibliografia partilhada». |
| [Resultado do job complementar em Jenkins](jenkins-gate.png) | A execução n.º 2 bloqueou a entrega segundo a política dos quatro controlos. A página mostra as contagens e os dois artefactos arquivados. |

## Aplicação de referência

O servidor de desenvolvimento executou a revisão `f279015767b734c8f9a17c402adaa68bcd9f8d90` em loopback, com Python 3.13.18, Django 6.0.7 e SQLite. Foi usada uma conta comum fictícia com as opções de partilha e de partilha pública ativas no perfil. O ensaio abrangeu login, criação e listagem de dois bookmarks. A recolha de metadados, as tarefas de fundo e os snapshots ficaram desativados durante as operações. O [registo das verificações](linkding.json) contém os códigos HTTP e os resultados observados.

Os três módulos de testes da versão analisada cobrem o estado do serviço, a vista de partilha e as permissões da API. O [relatório JUnit](testes-permissoes.xml) regista 41 testes concluídos, zero falhas, zero erros e zero omissões. O nome da máquina foi retirado dos metadados do XML.

## Pipeline

O [linter declarativo oficial](linter.txt) validou o Jenkinsfile no Jenkins 2.580.3, com os 67 plugins do manifesto ativos. O CLI oficial Docker Compose v5.8.1 aceitou a configuração através de `docker compose config --quiet` e enumerou os serviços `docker` e `jenkins`.

O [registo do job complementar](jenkins.json) inclui o resumo SHA-256 do Jenkinsfile validado, as decisões da política e os artefactos produzidos. O job executou `ci/gates.py` sobre quatro relatórios reais já produzidos. Para o controlo da imagem foi usado o relatório da imagem de referência publicada no registo. O pipeline de entrega analisa a imagem que ele próprio constrói. A execução integral desse fluxo exige um motor Docker com suporte para contentores Linux.
