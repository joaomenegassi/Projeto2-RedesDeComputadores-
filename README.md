## Projeto: Transferencia de Arquivos e Chat via TCP
Este projeto implementa uma aplicação Cliente-Servidor utilizando Python e Sockets TCP puros. O sistema suporta múltiplos clientes simultâneos (Multithreading), chat em tempo real e transferência de arquivos robusta com verificação de integridade via SHA-256.

# Funcionalidades
* Multithreading: O servidor suporta múltiplos clientes conectados simultaneamente, gerenciando cada conexão em uma thread separada.

* Chat (Broadcast): Mensagens enviadas por um cliente ou pelo servidor são distribuídas para todos os conectados.

* Transferência de Arquivos: Suporte para arquivos grandes (maiores que a memória RAM) através de envio segmentado (buffer).

* Integridade de Dados: Verificação automática de hash (SHA-256) após o download para garantir que o arquivo não foi corrompido durante o transporte.

* Console do Servidor: Comandos administrativos para o operador do servidor (kick, listar, chat).

## Documentação do Protocolo de Aplicação (TCP)
Este protocolo define a comunicação entre o Cliente e o Servidor. Ele é baseado em mensagens de texto simples (UTF-8) separadas por um caractere delimitador.

Delimitador: | (Pipe)

Buffer Padrão: 4096 bytes (4KB)

## 1. Requisições (Cliente -> Servidor)
As requisições são enviadas pelo Cliente para o Servidor. O formato geral é COMANDO|ARGUMENTO.

Sair
Descrição: O cliente informa ao servidor que deseja encerrar a conexão.

Formato: SAIR|

Argumento: Nenhum (o delimitador ainda é enviado).

Chat (Mensagem)
Descrição: O cliente envia uma mensagem de chat para ser exibida no console do servidor.

Formato: CHAT|{Mensagem de Texto}

Exemplo: CHAT|Olá, servidor!

Arquivo (Solicitação)
Descrição: O cliente solicita o download de um arquivo específico do servidor.

Formato: ARQUIVO|{Nome do Arquivo}

Exemplo: ARQUIVO|documento.pdf

## 2. Respostas (Servidor -> Cliente)
As respostas são enviadas pelo Servidor ao Cliente, indicando o status de uma operação ou enviando dados.

Status OK (Genérico)
Descrição: Usado para confirmar uma ação que não tem um retorno de dados específico (como o recebimento de um CHAT).

Formato: OK|{Mensagem de Status}

Exemplo: OK|Mensagem recebida

Status de Erro (Genérico)
Descrição: Usado para informar ao cliente que uma operação falhou ou um comando não foi entendido.

Formato: ERRO|{Mensagem de Erro}

Exemplos:

ERRO|Arquivo nao encontrado: teste.txt

ERRO|Nome de arquivo invalido.

ERRO|Comando desconhecido: ABC

Mensagem de Chat (Broadcast do Servidor)
Descrição: O servidor envia uma mensagem de chat para todos os clientes conectados.

Formato: CHAT_MSG|{Remetente}|{Mensagem}

Exemplo: CHAT_MSG|Servidor|Olá a todos!

## 3. Formato da Transferência de Arquivo
Esta é uma operação multi-etapa que define a ordem exata da comunicação para garantir a integridade.

Etapa 1: Requisição (Cliente)
O cliente envia: ARQUIVO|{Nome do Arquivo}

Etapa 2: Resposta de Metadados (Servidor)
Se o arquivo existir e for válido, o servidor responde com os metadados.

Formato: OK_ARQUIVO|{Nome do Arquivo}|{Tamanho em Bytes}|{Hash SHA-256}

Exemplo: OK_ARQUIVO|video.mp4|15728640|a1b2c3d4...

(Se o arquivo não existir, o servidor envia ERRO|Arquivo nao encontrado... e o fluxo é interrompido).

Etapa 3: Confirmação de Prontidão (Cliente)
Após receber e processar os metadados (Etapa 2), o cliente se prepara para o download (abrindo o arquivo local) e envia um sinal de "pronto" ao servidor.

Formato (Texto simples, sem delimitador): CLIENTE_PRONTO

## Etapa 4: Envio dos Dados (Servidor)
Após receber CLIENTE_PRONTO, o servidor inicia o envio dos dados brutos (binários) do arquivo.

Formato: {Dados Binários do Arquivo}

Segmentação: Os dados são enviados em chunks (pedaços) de BUFFER_SIZE (4096 bytes). O servidor envia os dados continuamente (em stream) até que todo o arquivo (exatamente o Tamanho em Bytes informado na Etapa 2) tenha sido enviado.

## Etapa 5: Verificação (Cliente)
O cliente recebe os dados binários, salvando-os em disco e calculando o hash SHA-256 simultaneamente.

Quando bytes_recebidos == tamanho_arquivo, o cliente para de ler e compara o hash calculado localmente com o {Hash SHA-256} recebido na Etapa 2. O resultado (Sucesso ou Falha na integridade) é exibido no console do cliente.