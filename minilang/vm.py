

import argparse
import json
import sys
from pathlib import Path


OPERACOES_BINARIAS = (
    "ADD", "SUB", "MUL", "DIV",
    "LT", "LE", "GT", "GE", "EQ", "NE", "AND", "OR",
)


def erro_execucao(mensagem, pc, mapa_origem):
    local = f"instrução {pc}"
    
    if 0 <= pc < len(mapa_origem):
        origem = mapa_origem[pc]
        
        if origem is not None:
            local += f' (linha {origem["linha"]}, coluna {origem["coluna"]})'
            
    return ValueError(f"{local}: {mensagem}")


def validar(bytecode):
    if not isinstance(bytecode, dict):
        raise ValueError("O bytecode deve ser um objeto JSON.")
    
    if type(bytecode.get("versao")) is not int or bytecode["versao"] != 1:
        
        raise ValueError("Versão de bytecode ausente ou não suportada.")

    instrucoes = bytecode.get("instrucoes")
    tipos_memoria = bytecode.get("tipos_memoria")
    mapa_origem = bytecode.get("mapa_origem")

    if not isinstance(instrucoes, list) or not instrucoes:
        raise ValueError("O bytecode precisa conter instruções, inclusive HALT.")
    
    if not isinstance(tipos_memoria, list):
        raise ValueError("tipos_memoria deve ser uma lista.")
    
    if any(tipo not in ("int", "bool") for tipo in tipos_memoria):
        raise ValueError("Os tipos da memória devem ser int ou bool.")
    
    if not isinstance(mapa_origem, list) or len(mapa_origem) != len(instrucoes):
        raise ValueError("mapa_origem deve ter uma entrada por instrução.")

    for origem in mapa_origem:
        if origem is None:
            continue
        
        if not isinstance(origem, dict):
            raise ValueError("Origem inválida: esperado objeto ou null.")
        
        for campo in ("linha", "coluna"):
            numero = origem.get(campo)
            
            if type(numero) is not int or numero < 1:
                raise ValueError("Linha e coluna devem ser inteiros positivos.")


    for pc, instrucao in enumerate(instrucoes):
        if not isinstance(instrucao, dict):
            raise erro_execucao("instrução inválida", pc, mapa_origem)
        op = instrucao.get("op")

        if op in ("PUSH_INT", "PUSH_BOOL"):
            esperado = int if op == "PUSH_INT" else bool
            
            if type(instrucao.get("valor")) is not esperado:
                raise erro_execucao(f"valor incompatível com {op}", pc, mapa_origem)

        elif op in ("LOAD", "STORE"):
            endereco = instrucao.get("endereco")
            
            if type(endereco) is not int or not 0 <= endereco < len(tipos_memoria):
                raise erro_execucao("posição de memória inválida", pc, mapa_origem)

        elif op in ("JMP", "JMP_FALSE"):
            destino = instrucao.get("destino")
            
            if type(destino) is not int or not 0 <= destino < len(instrucoes):
                raise erro_execucao("destino de salto inválido", pc, mapa_origem)


        elif op not in OPERACOES_BINARIAS and op not in ("PRINT", "HALT"):
            raise erro_execucao(f"instrução desconhecida: {op!r}", pc, mapa_origem)


    if instrucoes[-1]["op"] != "HALT":
        raise ValueError("O bytecode deve terminar com HALT.")


def carregar(caminho):
    texto = Path(caminho).read_text(encoding="utf-8")
    bytecode = json.loads(texto)
    validar(bytecode)
    return bytecode


def executar(bytecode, limite_passos=1000000, imprimir=True):
    validar(bytecode)
    if limite_passos is not None:
        if type(limite_passos) is not int or limite_passos < 1:
            raise ValueError("O limite de passos deve ser positivo ou None.")

    instrucoes = bytecode["instrucoes"]
    tipos_memoria = bytecode["tipos_memoria"]
    mapa_origem = bytecode["mapa_origem"]
    memoria = [None] * len(tipos_memoria)
    pilha = []
    saida = []
    pc = 0
    passos = 0
    

    def conferir_pilha(quantidade):
        if len(pilha) < quantidade:
            raise erro_execucao(
                f"pilha insuficiente: necessários {quantidade} operandos",
                pc, mapa_origem,
            )


    while True:
        if not 0 <= pc < len(instrucoes):
            raise erro_execucao("execução saiu do bytecode sem HALT", pc, mapa_origem)
        
        if limite_passos is not None and passos >= limite_passos:
            raise erro_execucao("limite de passos excedido", pc, mapa_origem)

        instrucao = instrucoes[pc]
        op = instrucao["op"]
        passos += 1
        proximo = pc + 1


        if op in ("PUSH_INT", "PUSH_BOOL"):
            pilha.append(instrucao["valor"])

        elif op == "LOAD":
            endereco = instrucao["endereco"]
            valor = memoria[endereco]
            
            if valor is None:
                raise erro_execucao(
                    f"leitura da posição {endereco} ainda não escrita", pc, mapa_origem,
                )
            
            pilha.append(valor)


        elif op == "STORE":
            conferir_pilha(1)
            endereco = instrucao["endereco"]
            esperado = int if tipos_memoria[endereco] == "int" else bool
            
            if type(pilha[-1]) is not esperado:
                raise erro_execucao("tipo incompatível com a memória", pc, mapa_origem)
            
            memoria[endereco] = pilha.pop()


        elif op in OPERACOES_BINARIAS:
            conferir_pilha(2)
            direita = pilha.pop()
            esquerda = pilha.pop()

            if op in ("AND", "OR"):
                tipos_validos = type(esquerda) is bool and type(direita) is bool
                
            elif op in ("EQ", "NE"):
                tipos_validos = (
                    type(esquerda) is type(direita)
                    and type(esquerda) in (int, bool)
                )
                
            else:
                tipos_validos = type(esquerda) is int and type(direita) is int
                

            if not tipos_validos:
                raise erro_execucao(f"operandos incompatíveis com {op}", pc, mapa_origem)

            if op == "ADD":
                resultado = esquerda + direita
                
            elif op == "SUB":
                resultado = esquerda - direita
                
            elif op == "MUL":
                resultado = esquerda * direita
                
            elif op == "DIV":
                if direita == 0:
                    raise erro_execucao("divisão por zero", pc, mapa_origem)
               
                resultado = abs(esquerda) // abs(direita)
                
                
                if (esquerda < 0) != (direita < 0):
                    resultado = -resultado
            elif op == "LT":
                resultado = esquerda < direita
                
            elif op == "LE":
                resultado = esquerda <= direita
                
            elif op == "GT":
                resultado = esquerda > direita
                
            elif op == "GE":
                resultado = esquerda >= direita
                
            elif op == "EQ":
                resultado = esquerda == direita
                
            elif op == "NE":
                resultado = esquerda != direita
                
            elif op == "AND":
                resultado = esquerda and direita
                
            elif op == "OR":
                resultado = esquerda or direita
                

            pilha.append(resultado)


        elif op == "PRINT":
            conferir_pilha(1)
            valor = pilha.pop()
            
            if type(valor) is bool:
                linha = "true" if valor else "false"
                
            elif type(valor) is int:
                linha = str(valor)
                
            else:
                raise erro_execucao("PRINT exige int ou bool", pc, mapa_origem)
            
            saida.append(linha)
            
            
            if imprimir:
                print(linha)

        elif op == "JMP":
            proximo = instrucao["destino"]

        elif op == "JMP_FALSE":
            conferir_pilha(1)
            
            if type(pilha[-1]) is not bool:
                raise erro_execucao("JMP_FALSE exige bool", pc, mapa_origem)
            
            condicao = pilha.pop()
            
            
            if condicao is False:
                proximo = instrucao["destino"]

        elif op == "HALT":
            return {
                "saida": saida,
                "memoria": memoria,
                "pilha": pilha,
                "pc": pc,
                "passos": passos,
            }

        pc = proximo


def main():
    argumentos = argparse.ArgumentParser(description="Executa bytecode da MiniLang.")
    argumentos.add_argument("arquivo", help="Arquivo de bytecode em JSON")
    argumentos.add_argument("--limite-passos", type=int, default=1000000)
    opcoes = argumentos.parse_args()

    try:
        bytecode = carregar(opcoes.arquivo)
        executar(bytecode, limite_passos=opcoes.limite_passos)
    except (OSError, UnicodeError, ValueError) as erro:
        print(f"Erro na VM: {erro}", file=sys.stderr)
        return 1
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
