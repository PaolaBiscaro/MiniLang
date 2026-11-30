# (Intermediate Representation generator)

# Traduz a AST anotada em uma lista nova de instruções
def gerar_ri(arvore, diagnosticos=None):
    instrucoes = []
    contador_temporario = [0]
    contador_rotulo = [0]
        
    if diagnosticos:
        raise ValueError("Não é possível gerar RI com erros semânticos.")

    
    # descobre a linha e a coluna do codigo associado a um nó da AST
    def origem(no):
        
        if no["tipo"] == "Binaria":
            token = no["operador"]
            
        elif no["tipo"] in ("Declaracao", "Atribuicao"):
            token = no["identificador"]
            
        else:
            token = no.get("token")

        if token is None:
            return None
        
        
        return {"linha": token["line"], "coluna": token["column"]}


    # adiciona uma instrução na lista de RI
    def emitir(op, no, campos):
        instrucao = {
            "op": op,
            "origem": origem(no)
        }

        instrucao.update(campos)
        instrucoes.append(instrucao)
        

    def conferir_tipo(tipo):
        if tipo not in ("int", "bool"):
            raise ValueError(
                f"Tipo ausente ou inválido na AST: {tipo!r}"
            )
        return tipo


    def valor_constante(tipo, valor):
        return {"classe": "constante", "tipo": tipo, "valor": valor}


    def novo_temporario(tipo):
        contador_temporario[0] += 1

        return {
            "classe": "temporario",
            "tipo": conferir_tipo(tipo),
            "id": f"t{contador_temporario[0]}",
        }


    def novo_rotulo():
        contador_rotulo[0] += 1
        return f"L{contador_rotulo[0]}"


    def ref_simbolo(no):
        simbolo = no.get("simbolo")
        
        if simbolo is None:
            raise ValueError("Nó sem símbolo resolvido pela análise semântica.")
        
        return {
            "classe": "simbolo",
            "tipo": conferir_tipo(simbolo["tipo"]),
            "id": simbolo["id"],
        }


    #Emite as operações da expressão e devolve seu operando resultado.
    def gerar_expr(no):
        categoria = no["tipo"]
        tipo = conferir_tipo(no.get("tipo_expr"))


        if categoria == "Inteiro":
            return valor_constante(tipo, int(no["token"]["lexeme"]))

        if categoria == "Booleano":
            return valor_constante(tipo, no["token"]["lexeme"] == "true")

        if categoria == "Identificador":
            return ref_simbolo(no)

        if categoria == "Binaria":
            operador = no["operador"]["lexeme"]
            
            if operador not in (
                "+", "-", "*", "/", "<", "<=", ">", ">=",
                "==", "!=", "AND", "OR",
            ):
                raise ValueError(f"Operador não suportado: {operador}")

            # Traduz os filhos da esquerda para a direita
            esquerda = gerar_expr(no["esquerda"])
            direita = gerar_expr(no["direita"])
            destino = novo_temporario(tipo)
            
            
            emitir("BINARIA", no, {
                "destino": destino,
                "operador": operador,
                "esquerda": esquerda,
                "direita": direita,
            })
            
            return destino

        raise ValueError(f"Expressão não suportada: {categoria}")


    #Gera a expressao da condicao
    def gerar_condicao(no):
        valor = gerar_expr(no["condicao"])
        
        if valor["tipo"] != "bool":
            raise ValueError("A condição precisa ter tipo bool.")
        return valor


    #Gera as instruções para os comandos da AST
    def gerar_comando(no):
        categoria = no["tipo"]

        if categoria in ("Programa", "Bloco"):
            for comando in no["comandos"]:
                gerar_comando(comando)


        elif categoria == "Declaracao":
            destino = ref_simbolo(no)
            tipo = destino["tipo"]
            inicial = 0 if tipo == "int" else False
            
            emitir("COPIA", no, {
                "destino": destino,
                "valor": valor_constante(tipo, inicial),
            })


        elif categoria == "Atribuicao":
            destino = ref_simbolo(no)
            valor = gerar_expr(no["expressao"])
            
            if destino["tipo"] != valor["tipo"]:
                raise ValueError("Atribuição com tipos incompatíveis.")
            
            emitir("COPIA", no, {"destino": destino, "valor": valor})


        elif categoria == "Saida":
            valor = gerar_expr(no["expressao"])
            emitir("PRINT", no, {"valor": valor})


        elif categoria == "Se":
            alternativa = novo_rotulo()
            condicao = gerar_condicao(no)
            
            emitir("IF_FALSE", no, {"valor": condicao, "rotulo": alternativa})
            
            gerar_comando(no["entao"])
            

            if no["senao"] is None:
                emitir("ROTULO", no, {"rotulo": alternativa})
                
            else:
                fim = novo_rotulo()
                emitir("GOTO", no, {"rotulo": fim})
                emitir("ROTULO", no, {"rotulo": alternativa})
                gerar_comando(no["senao"])
                emitir("ROTULO", no, {"rotulo": fim})
                

        elif categoria in ("Enquanto", "Para"):
            if categoria == "Para":
                gerar_comando(no["inicializacao"])

            inicio = novo_rotulo()
            fim = novo_rotulo()
            emitir("ROTULO", no, {"rotulo": inicio})
            condicao = gerar_condicao(no)
            emitir("IF_FALSE", no, {"valor": condicao, "rotulo": fim})
            gerar_comando(no["corpo"])


            if categoria == "Para":
                gerar_comando(no["atualizacao"])

            emitir("GOTO", no, {"rotulo": inicio})
            emitir("ROTULO", no, {"rotulo": fim})


        else:
            raise ValueError(f"Comando não suportado: {categoria}")

    gerar_comando(arvore)
    return instrucoes


# Devolve a listagem para inspeção mas não executa a RI
def visualizar(instrucoes):
    def operando(valor):
        if valor["classe"] == "constante":
            if valor["tipo"] == "bool":
                return "true" if valor["valor"] else "false"
            
            return str(valor["valor"])
        
        return valor["id"]

    linhas = []
    
    
    for instrucao in instrucoes:
        op = instrucao["op"]
        
        if op == "COPIA":
            linhas.append(
                f'{operando(instrucao["destino"])} = {operando(instrucao["valor"])}'
            )
            
        elif op == "BINARIA":
            linhas.append(
                f'{operando(instrucao["destino"])} = '
                f'{operando(instrucao["esquerda"])} {instrucao["operador"]} '
                f'{operando(instrucao["direita"])}'
            )
            
        elif op == "PRINT":
            linhas.append(f'PRINT {operando(instrucao["valor"])}')
            
        elif op == "ROTULO":
            linhas.append(f'{instrucao["rotulo"]}:')
            
        elif op == "GOTO":
            linhas.append(f'GOTO {instrucao["rotulo"]}')
            
        elif op == "IF_FALSE":
            linhas.append(
                f'IF_FALSE {operando(instrucao["valor"])} GOTO {instrucao["rotulo"]}'
            )
            
        else:
            raise ValueError(f"Instrução não suportada: {op}")
        
    return "\n".join(linhas)
