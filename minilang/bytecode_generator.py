

import json
from pathlib import Path


OPERADORES = {
    "+": "ADD",
    "-": "SUB",
    "*": "MUL",
    "/": "DIV",
    "<": "LT",
    "<=": "LE",
    ">": "GT",
    ">=": "GE",
    "==": "EQ",
    "!=": "NE",
    "AND": "AND",
    "OR": "OR",
}


def gerar_bytecode(instrucoes_ri):
    
    simbolicas = []
    enderecos = {}
    tipos_memoria = []

    def endereco(referencia):
        
        classe = referencia["classe"]
        tipo = referencia["tipo"]
        if classe not in ("simbolo", "temporario"):
            raise ValueError("A referência precisa ser um símbolo ou temporário.")
        if tipo not in ("int", "bool"):
            raise ValueError(f"Tipo de memória inválido: {tipo}")

        chave = (classe, referencia["id"])
        if chave not in enderecos:
            enderecos[chave] = len(tipos_memoria)
            tipos_memoria.append(tipo)

        posicao = enderecos[chave]
        if tipos_memoria[posicao] != tipo:
            raise ValueError("A mesma referência aparece com tipos diferentes.")
        return posicao

    def emitir(op, campos, origem):
        
        instrucao = {"op": op, "origem": origem}
        instrucao.update(campos)
        simbolicas.append(instrucao)

    def carregar(operando, origem):
       
        if operando["classe"] == "constante":
            tipo = operando["tipo"]
            valor = operando["valor"]
            if tipo == "int" and type(valor) is int:
                emitir("PUSH_INT", {"valor": valor}, origem)
            elif tipo == "bool" and type(valor) is bool:
                emitir("PUSH_BOOL", {"valor": valor}, origem)
            else:
                raise ValueError("Constante com tipo ou valor inválido.")
        else:
            emitir("LOAD", {"endereco": endereco(operando)}, origem)

    def armazenar(destino, origem):
        emitir("STORE", {"endereco": endereco(destino)}, origem)

   
    for instrucao in instrucoes_ri:
        op = instrucao["op"]
        origem = instrucao.get("origem")

        if op == "COPIA":
            if instrucao["destino"]["tipo"] != instrucao["valor"]["tipo"]:
                raise ValueError("Cópia com tipos incompatíveis.")
            carregar(instrucao["valor"], origem)
            armazenar(instrucao["destino"], origem)

        elif op == "BINARIA":
            operador = instrucao["operador"]
            if operador not in OPERADORES:
                raise ValueError(f"Operador não suportado: {operador}")
            carregar(instrucao["esquerda"], origem)
            carregar(instrucao["direita"], origem)
            emitir(OPERADORES[operador], {}, origem)
            armazenar(instrucao["destino"], origem)

        elif op == "PRINT":
            carregar(instrucao["valor"], origem)
            emitir("PRINT", {}, origem)

        elif op == "ROTULO":
            emitir("ROTULO", {"rotulo": instrucao["rotulo"]}, origem)

        elif op == "GOTO":
            emitir("JMP", {"destino": instrucao["rotulo"]}, origem)

        elif op == "IF_FALSE":
            if instrucao["valor"]["tipo"] != "bool":
                raise ValueError("A condição do salto precisa ser bool.")
            carregar(instrucao["valor"], origem)
            emitir("JMP_FALSE", {"destino": instrucao["rotulo"]}, origem)

        else:
            raise ValueError(f"Instrução de RI não suportada: {op}")

    
    emitir("HALT", {}, None)

    
    rotulos = {}
    instrucoes = []
    mapa_origem = []

    for simbolica in simbolicas:
        if simbolica["op"] == "ROTULO":
            nome = simbolica["rotulo"]
            if nome in rotulos:
                raise ValueError(f"Rótulo definido mais de uma vez: {nome}")
            rotulos[nome] = len(instrucoes)
        else:
            instrucao = simbolica.copy()
            mapa_origem.append(instrucao.pop("origem"))
            instrucoes.append(instrucao)

    
    for instrucao in instrucoes:
        if instrucao["op"] in ("JMP", "JMP_FALSE"):
            nome = instrucao["destino"]
            if nome not in rotulos:
                raise ValueError(f"Salto para rótulo inexistente: {nome}")
            instrucao["destino"] = rotulos[nome]

    return {
        "versao": 1,
        "instrucoes": instrucoes,
        "tipos_memoria": tipos_memoria,
        "mapa_origem": mapa_origem,
    }


def visualizar(bytecode):
    linhas = []
    for indice, instrucao in enumerate(bytecode["instrucoes"]):
        argumento = ""
        if "valor" in instrucao:
            valor = instrucao["valor"]
            if type(valor) is bool:
                argumento = "true" if valor else "false"
            else:
                argumento = str(valor)
        elif "endereco" in instrucao:
            argumento = str(instrucao["endereco"])
        elif "destino" in instrucao:
            argumento = str(instrucao["destino"])
        linhas.append(f'{indice}: {instrucao["op"]} {argumento}'.rstrip())
    return "\n".join(linhas)


def salvar(bytecode, caminho):
    texto = json.dumps(bytecode, ensure_ascii=False, indent=2)
    Path(caminho).write_text(texto + "\n", encoding="utf-8")
