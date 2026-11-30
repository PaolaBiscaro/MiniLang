#Tipo especial global para indicar ERRO de tipo de variavel
ERRO = "ERRO"


def analisar(arvore):
    escopos = [{}] # Lista de blocos {}
    ativos = [0] # Guarda os indices ativos do escopo atual (S1 - 1)
    diagnosticos = []
    cont_proximo_simbolo = [0] 


    def diagnosticar_erros(tipo, token, mensagem):
        diagnosticos.append({
            "tipo": tipo,
            "linha": token["line"],
            "coluna": token["column"],
            "mensagem": mensagem,
        })

    # Recebe o nó atual da AST
    def declarar(no):
        token = no["identificador"]
        nome = token["lexeme"]
        tabela = escopos[ativos[-1]]
        
        # Verifica se a variavel ja foi declarada no escopo atual.
        if nome in tabela:
            anterior = tabela[nome]["token"] 
            
            diagnosticar_erros(
                "ERRO_REDECLARACAO", token,
                f'{nome!r} já foi declarado neste escopo na linha {anterior["line"]}, coluna {anterior["column"]}.',
            )
            
            no["simbolo"] = None # impede que seja criado outro símbolo e não substitui o anterior
            return

        simbolo = {
            "id": f"s{cont_proximo_simbolo[0]}", #s1
            "tipo": no["tipo_declarado"],
            "token": token,
        }
        
        cont_proximo_simbolo[0] += 1
        tabela[nome] = simbolo
        no["simbolo"] = simbolo
     
        
    # Verifica se existe a declaarcao da variavel que esta sendo analisada
    def resolver(token):
        nome = token["lexeme"]
        
        for escopo in reversed(ativos):  
            tabela = escopos[escopo]
            
            if nome in tabela:
                return tabela[nome] # devolve o simbolo mais proximo encontrado

        diagnosticar_erros(
            "ERRO_NOME", 
            token, 
            f"Identificador {nome!r} não foi declarado."
        )
        
        return None


    #analisa expressoes que possuem dois nós (2 + 3)
    def tipar_binaria(no):
        esquerda = tipar(no["esquerda"])
        direita = tipar(no["direita"])
        token = no["operador"]
        operador = token["lexeme"]
        
        
        if ERRO in (esquerda, direita):
            return ERRO
       
        if operador in ("==", "!="):
            if esquerda == direita:
                if esquerda == "int":
                    permitido = True
                elif esquerda == "bool":
                    permitido = True
                else:
                    permitido = False
            else:
                permitido = False

            esperado = "dois operandos do mesmo tipo (int ou bool)"
            resultado = "bool"
            
        elif operador in ("AND", "OR"):
            if esquerda == "bool":
                if direita == "bool":
                    permitido = True
                else:
                    permitido = False
            else:
                permitido = False

            esperado = "dois operandos do tipo bool"
            resultado = "bool"    

        else:
            if esquerda == "int":
                if direita == "int":
                    permitido = True
                else:
                    permitido = False
            else:
                permitido = False

            esperado = "dois operandos do tipo int"

            if operador in ("+", "-", "*", "/"):
                resultado = "int"
            else:
                resultado = "bool"

        # Se os tipos são aceitos, devolve o tipo da expressão.
        if permitido:
            return resultado

        diagnosticar_erros(
            "ERRO_TIPO", token,
            f"Operador {operador!r} esperava {esperado}, recebeu {esquerda} e {direita}.",
        )
        return ERRO
    

    #Devolve o tipo 
    def tipar(no):
        #verifica a se a variavel já foi declarada e retorna o tipo
        if no["tipo"] == "Identificador":
            simbolo = resolver(no["token"])
            no["simbolo"] = simbolo
            
            
            if simbolo is not None:
                no["tipo_expr"] = simbolo["tipo"]
            else:
                no["tipo_expr"] = ERRO
        
        #Se a variavel for booleana, retorna o tipo bool (true ou false)        
        elif no["tipo"] == "Binaria":
            no["tipo_expr"] = tipar_binaria(no)

        return no["tipo_expr"]
    
    
    # Acessa os nós da AST e pega a categoria (Atribuica, declaracao, etc)
    def visitar(no):
        tipo = no["tipo"]

        if tipo == "Bloco":
            no["escopo"] = len(escopos)
            escopos.append({})
            ativos.append(no["escopo"])
            
            for comando in no["comandos"]:
                visitar(comando)
            ativos.pop()


        elif tipo == "Declaracao":
            declarar(no)


        elif tipo == "Atribuicao":
            token = no["identificador"]
            simbolo = resolver(token)
            no["simbolo"] = simbolo
            valor = tipar(no["expressao"])
            
            if simbolo is not None and valor != ERRO and valor != simbolo["tipo"]:
                diagnosticar_erros(
                    "ERRO_TIPO", token,
                    f'Atribuição a {token["lexeme"]!r} exige {simbolo["tipo"]}, '
                    f"recebeu {valor}.",
                )

        elif tipo == "Saida":
            # Os dois tipos válidos de expressão int e bool, são aceitos pelo print
            tipar(no["expressao"])

        elif tipo in ("Se", "Enquanto", "Para"):
            if tipo == "Para":
                visitar(no["inicializacao"])
            
            
            condicao = tipar(no["condicao"])
            
            if condicao not in ("bool", ERRO):
                token = no["token"]
                
                diagnosticar_erros(
                    "ERRO_TIPO", token,
                    f'A condição de {token["lexeme"]!r} exige bool, recebeu {condicao}.',
                )

            if tipo == "Se":
                visitar(no["entao"])
                
                if no["senao"] is not None:
                    visitar(no["senao"])
                    
                    
            else:
                if tipo == "Para":
                    visitar(no["atualizacao"])
                    
                visitar(no["corpo"])

    for comando in arvore["comandos"]:
        visitar(comando)

    return escopos, diagnosticos
