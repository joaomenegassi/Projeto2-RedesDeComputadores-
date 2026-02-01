import socket
import threading
import os
import hashlib
import sys

BUFFER_SIZE = 4096
PASTA_DOWNLOADS = "downloads_cliente"

def lidar_recebimento_arquivo(cliente_socket, args_protocolo):
    try:
        nome_arquivo, tamanho_str, hash_servidor = args_protocolo.split("|", 2)
        tamanho_arquivo = int(tamanho_str)
        
        print(f"\n[ARQUIVO] Recebendo '{nome_arquivo}' ({tamanho_arquivo} bytes)...")
        print(f"  > Hash informado pelo Servidor: {hash_servidor}")
        
        if not os.path.exists(PASTA_DOWNLOADS):
            os.makedirs(PASTA_DOWNLOADS)
        
        path_arquivo = os.path.join(PASTA_DOWNLOADS, os.path.basename(nome_arquivo))
        
        cliente_socket.sendall("CLIENTE_PRONTO".encode('utf-8'))
        
        sha256_cliente = hashlib.sha256()
        bytes_recebidos = 0
        
        with open(path_arquivo, 'wb') as f:
            while bytes_recebidos < tamanho_arquivo:
                bytes_a_ler = min(BUFFER_SIZE, tamanho_arquivo - bytes_recebidos)
                dados = cliente_socket.recv(bytes_a_ler)
                if not dados:
                    raise Exception("Conexão perdida durante a transferência.")
                
                f.write(dados)
                sha256_cliente.update(dados)
                bytes_recebidos += len(dados)
        
        print(f"[ARQUIVO] Download concluído. Salvo em '{path_arquivo}'.")
        
        hash_cliente = sha256_cliente.hexdigest()
        print(f"  > Hash calculado pelo Cliente:  {hash_cliente}")
        
        if hash_cliente == hash_servidor:
            print("[INTEGRIDADE] SUCESSO!")
        else:
            print("[INTEGRIDADE] FALHA! O arquivo está corrompido.")
            
    except Exception as e:
        print(f"\n[ERRO ARQUIVO] Falha ao receber/processar arquivo: {e}")

def receber_mensagens(cliente_socket, evento_parar):
    try:
        while True:
            try:
                dados = cliente_socket.recv(BUFFER_SIZE)
                
                if not dados:
                    print("\n\n[CONEXÃO] Você foi desconectado pelo servidor.")
                    print("[FIM] Encerrando programa imediatamente.")
                    os._exit(0)
                
                mensagem = dados.decode('utf-8')
            except OSError:
                break 
            except UnicodeDecodeError:
                continue
                
            try:
                if not mensagem: continue

                partes = mensagem.split("|", 1)
                comando = partes[0].upper().strip()
                argumento = partes[1].strip() if len(partes) > 1 else ""

                if comando == "CHAT_MSG":
                    remetente, msg_chat = argumento.split("|", 1)
                    print(f"\n[CHAT de {remetente}] {msg_chat}")
                
                elif comando == "OK":
                    print(f"\n[INFO] Servidor: {argumento}")
                
                elif comando == "ERRO":
                    print(f"\n[ERRO] Servidor: {argumento}")
                    if "desconectado" in argumento.lower():
                        print("\n[FIM] Conexão encerrada.")
                        os._exit(0)
                
                elif comando == "OK_ARQUIVO":
                    lidar_recebimento_arquivo(cliente_socket, argumento)

                else:
                    pass

            except ValueError:
                pass
            
            print("Digite seu comando: ", end='', flush=True)

    except (ConnectionResetError, ConnectionAbortedError):
        print("\n\n[CONEXÃO] A conexão com o servidor foi perdida.")
        os._exit(0)
    except Exception as e:
        print(f"\n[ERRO CRÍTICO] {e}")
        os._exit(1)

def iniciar_cliente():
    try:
        host_input = input("Digite o IP do Servidor (Padrão: 127.0.0.1): ")
        porta_input = input("Digite a Porta do Servidor (Padrão: 11111): ")
        
        HOST = host_input.strip() or '127.0.0.1'
        try:
            PORTA = int(porta_input.strip()) if porta_input.strip() else 11111
        except ValueError:
            PORTA = 11111
            
    except KeyboardInterrupt:
        return

    cliente_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    
    try:
        cliente_socket.connect((HOST, PORTA))
        print(f"[CONECTADO] Conectado ao servidor em {HOST}:{PORTA}")
        print("Bem-vindo! Comandos: arquivo <nome> | chat <msg> | sair")
        
        if not os.path.exists(PASTA_DOWNLOADS):
            os.makedirs(PASTA_DOWNLOADS)
        
        thread_recv = threading.Thread(target=receber_mensagens,args=(cliente_socket, None),daemon=True)
        thread_recv.start()
        
        while True:
            try:
                msg_usuario = input("Digite seu comando: ")
                
                if not msg_usuario:
                    continue

                partes = msg_usuario.split(None, 1)
                comando_usr = partes[0].lower()
                
                msg_para_servidor = ""

                if comando_usr == "sair":
                    try:
                        cliente_socket.sendall("SAIR|".encode('utf-8'))
                    except:
                        pass
                    print("[INFO] Saindo...")
                    break 
                
                elif comando_usr == "chat":
                    if len(partes) > 1:
                        msg_para_servidor = f"CHAT|{partes[1]}"
                        cliente_socket.sendall(msg_para_servidor.encode('utf-8'))
                    else:
                        print("[ERRO] Use: chat <mensagem>")
                        
                elif comando_usr == "arquivo":
                    if len(partes) > 1:
                        msg_para_servidor = f"ARQUIVO|{partes[1]}"
                        print(f"[INFO] Solicitando arquivo '{partes[1]}'...")
                        cliente_socket.sendall(msg_para_servidor.encode('utf-8'))
                    else:
                        print("[ERRO] Use: arquivo <nome_arquivo>")
                
                else:
                    print(f"[ERRO] Comando desconhecido.")

            except KeyboardInterrupt:
                try:
                    cliente_socket.sendall("SAIR|".encode('utf-8'))
                except:
                    pass
                break
            except OSError:
                print("\n[ERRO] Não foi possível enviar (desconectado).")
                break
            except Exception as e:
                print(f"[ERRO ENVIO] {e}")
                break

    except ConnectionRefusedError:
        print(f"[ERRO] Não foi possível conectar a {HOST}:{PORTA}.")
    finally:
        cliente_socket.close()
        os._exit(0)

if __name__ == "__main__":
    iniciar_cliente()