import socket
import threading
import os
import hashlib

HOST = '127.0.0.1'
PORTA = 11111
BUFFER_SIZE = 4096
PASTA_ARQUIVOS = "test_files" 

clientes_conectados = []
lock_clientes = threading.Lock()

def calcular_sha256(nome_arquivo):
    sha256 = hashlib.sha256()
    try:
        with open(nome_arquivo, 'rb') as f:
            while True:
                dados = f.read(BUFFER_SIZE)
                if not dados:
                    break
                sha256.update(dados)
        return sha256.hexdigest()
    except IOError:
        return None

def lidar_com_arquivo(conn, addr, nome_arquivo_solicitado):
    print(f"[{addr}] Requisição de ARQUIVO: {nome_arquivo_solicitado}")
    
    nome_base_arquivo = os.path.basename(nome_arquivo_solicitado)
    path_completo_arquivo = os.path.join(PASTA_ARQUIVOS, nome_base_arquivo)
    
    if not os.path.exists(path_completo_arquivo) or nome_base_arquivo != nome_arquivo_solicitado:
        if nome_base_arquivo != nome_arquivo_solicitado:
            print(f"[{addr}] ERRO: Tentativa de acesso inválida: '{nome_arquivo_solicitado}'")
            msg_erro = "ERRO|Nome de arquivo invalido."
        else:
            print(f"[{addr}] ERRO: Arquivo '{path_completo_arquivo}' não encontrado.")
            msg_erro = f"ERRO|Arquivo nao encontrado: {nome_base_arquivo}"
            
        try:
            conn.sendall(msg_erro.encode('utf-8'))
        except:
            pass
        return

    try:
        tamanho_arquivo = os.path.getsize(path_completo_arquivo)
        hash_sha256 = calcular_sha256(path_completo_arquivo)
        
        if hash_sha256 is None:
            raise IOError("Não foi possível ler o arquivo para calcular o hash.")

        metadados = f"OK_ARQUIVO|{nome_base_arquivo}|{tamanho_arquivo}|{hash_sha256}"
        conn.sendall(metadados.encode('utf-8'))
        
        resposta_cliente = conn.recv(BUFFER_SIZE).decode('utf-8')
        if resposta_cliente != "CLIENTE_PRONTO":
            print(f"[{addr}] Cliente não confirmou (CLIENTE_PRONTO). Abortando envio.")
            return

        print(f"[{addr}] Enviando {path_completo_arquivo} ({tamanho_arquivo} bytes)...")
        with open(path_completo_arquivo, 'rb') as f:
            bytes_enviados = 0
            while True:
                dados = f.read(BUFFER_SIZE)
                if not dados:
                    break
                conn.sendall(dados)
                bytes_enviados += len(dados)
        
        print(f"[{addr}] Envio de {nome_base_arquivo} concluído.")

    except Exception as e:
        print(f"[{addr}] Erro durante envio do arquivo: {e}")
        try:
            msg_erro = f"ERRO|Falha ao processar arquivo no servidor: {e}"
            conn.sendall(msg_erro.encode('utf-8'))
        except socket.error:
            pass 

def lidar_com_cliente(conn, addr):
    print(f"[NOVA CONEXÃO] {addr} conectado.")
    with lock_clientes:
        clientes_conectados.append((conn, addr))
        
    conectado = True
    try:
        while conectado:
            try:
                dados = conn.recv(BUFFER_SIZE)
            except OSError:
                break 
                
            if not dados:
                break
                
            mensagem = dados.decode('utf-8')

            try:
                comando, argumento = mensagem.split("|", 1)
            except ValueError:
                conn.sendall("ERRO|Protocolo inválido.".encode('utf-8'))
                continue
                
            comando = comando.upper().strip()
            argumento = argumento.strip()

            if comando == "SAIR":
                print(f"[{addr}] Solicitou SAIR.")
                conectado = False
            
            elif comando == "CHAT":
                print(f"[CHAT de {addr}] {argumento}")
                conn.sendall("OK|Mensagem recebida".encode('utf-8'))

            elif comando == "ARQUIVO":
                lidar_com_arquivo(conn, addr, argumento)
            
            else:
                conn.sendall(f"ERRO|Comando desconhecido: {comando}".encode('utf-8'))

    except ConnectionResetError:
        pass 
    except ConnectionAbortedError:
        print(f"[{addr}] Conexão abortada.")
    except Exception as e:
        print(f"[ERRO] Erro com {addr}: {e}")
    finally:
        print(f"[CONEXÃO FECHADA] {addr} desconectou.")
        with lock_clientes:
            if (conn, addr) in clientes_conectados:
                clientes_conectados.remove((conn, addr))
        try:
            conn.close()
        except:
            pass

def console_servidor():
    print("\n[CONSOLE] Console iniciado.")
    print("[AJUDA] Comandos disponíveis:")
    print("  chat <mensagem>     -> Envia mensagem para todos")
    print("  listar              -> Lista clientes conectados")
    print("  kick <IP>:<PORTA>   -> Desconecta um cliente específico")
    
    while True:
        try:
            entrada = input()
            partes = entrada.split(None, 1)
            if not partes:
                continue
            
            comando = partes[0].lower()

            if comando == "chat":
                if len(partes) > 1:
                    mensagem = partes[1]
                    msg_para_enviar = f"CHAT_MSG|Servidor|{mensagem}".encode('utf-8')
                    print(f"[BROADCAST] Enviando '{mensagem}'...")
                    with lock_clientes:
                        for conn, addr in clientes_conectados:
                            try:
                                conn.sendall(msg_para_enviar)
                            except:
                                pass
                else:
                    print("[CONSOLE] Use: chat <mensagem>")

            elif comando == "listar":
                with lock_clientes:
                    print(f"--- Clientes Conectados ({len(clientes_conectados)}) ---")
                    for i, (conn, addr) in enumerate(clientes_conectados):
                        print(f"  [{i}] IP: {addr[0]} | Porta: {addr[1]}")
                    print("-----------------------------------")

            elif comando == "kick":
                if len(partes) > 1:
                    alvo_str = partes[1].strip()
                    encontrado = False
                    with lock_clientes:
                        cliente_para_remover = None
                        for conn, addr in clientes_conectados:
                            addr_str = f"{addr[0]}:{addr[1]}"
                            if addr_str == alvo_str:
                                print(f"[CONSOLE] Encerrando conexão de {addr_str}...")
                                try:
                                    conn.sendall("ERRO|Voce foi desconectado pelo servidor.".encode('utf-8'))
                                    conn.close()
                                except:
                                    pass
                                cliente_para_remover = (conn, addr)
                                encontrado = True
                                break
                        if cliente_para_remover:
                            clientes_conectados.remove(cliente_para_remover)
                    if encontrado:
                        print("[CONSOLE] Cliente removido com sucesso.")
                    else:
                        print(f"[CONSOLE] Cliente '{alvo_str}' não encontrado.")
                else:
                    print("[CONSOLE] Use: kick <IP>:<PORTA>")
            else:
                print("[CONSOLE] Comando desconhecido.")
        except EOFError:
            break
        except Exception as e:
            print(f"[ERRO CONSOLE] {e}")

def iniciar_servidor():
    if not os.path.exists(PASTA_ARQUIVOS):
        try:
            os.makedirs(PASTA_ARQUIVOS)
            print(f"[INFO] Pasta '{PASTA_ARQUIVOS}' criada.")
        except OSError as e:
            print(f"[ERRO FATAL] Não foi possível criar a pasta: {e}")
            return
    
    servidor_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    servidor_socket.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    
    try:
        servidor_socket.bind((HOST, PORTA))
        servidor_socket.listen()
        print(f"[ESCUTANDO] Servidor rodando em {HOST}:{PORTA}")
        
        thread_console = threading.Thread(target=console_servidor, daemon=True)
        thread_console.start()
        
        while True:
            conn, addr = servidor_socket.accept()
            thread_cliente = threading.Thread(target=lidar_com_cliente, args=(conn, addr))
            thread_cliente.start()

    except KeyboardInterrupt:
        print("\n[DESLIGANDO] Servidor (Ctrl+C)...")
        os._exit(0)
    finally:
        servidor_socket.close()
        print("[SERVIDOR DESLIGADO]")

if __name__ == "__main__":
    iniciar_servidor()