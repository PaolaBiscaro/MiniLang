

from pathlib import Path
import sys
import unittest



sys.dont_write_bytecode = True
PASTA_PROJETO = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PASTA_PROJETO))
from minilang import lexer, parser, semantic



def analisar(texto):
    lexer.source = texto
    lexer.start = lexer.current = 0
    lexer.line = lexer.column = lexer.start_line = lexer.start_column = 1
    lexer.tokens = []
    lexer.errors = []
    tokens, erros = lexer.scan_tokens()
    if erros:
        raise AssertionError(f"O caso deveria ser válido no lexer: {erros}")

    parser.iniciar(tokens)
    arvore = parser.programa()
    escopos, diagnosticos = semantic.analisar(arvore)
    return arvore, escopos, diagnosticos


class TestesSemantic(unittest.TestCase):
    def conferir_erros(self, texto, esperados):
        arvore, escopos, diagnosticos = analisar(texto)
        self.assertEqual(len(diagnosticos), len(esperados), diagnosticos)
        
        for erro, (tipo, linha, coluna, trechos) in zip(diagnosticos, esperados):
            self.assertEqual(erro["tipo"], tipo)
            self.assertEqual((erro["linha"], erro["coluna"]), (linha, coluna))
            
            for trecho in trechos:
                self.assertIn(trecho, erro["mensagem"])
                
        return arvore, escopos


    def test_programa_vazio(self):
        arvore, escopos, erros = analisar("")
        self.assertEqual(arvore["comandos"], [])
        self.assertEqual(escopos, [{}])
        self.assertEqual(erros, [])


    def test_declaracoes_atribuicoes_e_print(self):
        arvore, escopos, erros = analisar(
            "int x; bool b; x=3; b=true; print(x); print(b);"
        )
        
        self.assertEqual(erros, [])
        self.assertEqual(escopos[0]["x"]["tipo"], "int")
        self.assertEqual(escopos[0]["b"]["tipo"], "bool")
        comandos = arvore["comandos"]
        
        for nome, atribuicao, saida in [("x", 2, 4), ("b", 3, 5)]:
            simbolo = escopos[0][nome]
            self.assertIs(comandos[atribuicao]["simbolo"], simbolo)
            self.assertIs(comandos[saida]["expressao"]["simbolo"], simbolo)
            self.assertEqual(comandos[saida]["expressao"]["tipo_expr"], simbolo["tipo"])
            

    def test_tipos_dos_operadores_validos(self):
        casos = [(f"4 {op} 2", "int") for op in ("+", "-", "*", "/")]
        casos += [(f"4 {op} 2", "bool") for op in ("<", "<=", ">", ">=", "==", "!=")]
        casos += [(f"true {op} false", "bool") for op in ("==", "!=", "AND", "OR")]
        
        for expressao, tipo in casos:
            with self.subTest(expressao=expressao):
                arvore, _, erros = analisar(f"print({expressao});")
                self.assertEqual(erros, [])
                self.assertEqual(arvore["comandos"][0]["expressao"]["tipo_expr"], tipo)


    def test_operandos_incompativeis(self):
        for op in ("+", "-", "*", "/", "<", "<=", ">", ">=", "==", "!=", "AND", "OR"):
            for esquerda, direita in [("true", "1"), ("1", "false")]:
                with self.subTest(op=op, esquerda=esquerda):
                    coluna = 7 + len(esquerda) + 1
                    arvore, _ = self.conferir_erros(
                        f"print({esquerda} {op} {direita});",
                        [("ERRO_TIPO", 1, coluna, [op, "int", "bool"])],
                    )
                    
                    self.assertEqual(arvore["comandos"][0]["expressao"]["tipo_expr"], semantic.ERRO)


    def test_booleanos_nao_aceitam_aritmetica_ou_ordem(self):
        for op in ("+", "-", "*", "/", "<", "<=", ">", ">="):
            with self.subTest(op=op):
                self.conferir_erros(
                    
                    f"print(true {op} false);",
                    [("ERRO_TIPO", 1, 12, [op, "int", "bool"])],
                )


    def test_inteiros_nao_aceitam_operadores_logicos(self):
        for op in ("AND", "OR"):
            with self.subTest(op=op):
                self.conferir_erros(
                    f"print(1 {op} 0);",
                    [("ERRO_TIPO", 1, 9, [op, "bool", "int"])],
                )

    def test_atribuicoes_incompativeis(self):
        for texto, coluna, destino, recebido in [
            ("int x; x=true;", 8, "int", "bool"),
            ("bool x; x=1;", 9, "bool", "int"),
        ]:
            with self.subTest(texto=texto):
                self.conferir_erros(texto, [
                    ("ERRO_TIPO", 1, coluna, ["x", f"exige {destino}", f"recebeu {recebido}"]),
                ])


    def test_nome_ausente_no_print(self):
        self.conferir_erros("print(y);", [("ERRO_NOME", 1, 7, ["y"])])


    def test_destino_e_operandos_sao_analisados_independentemente(self):
        self.conferir_erros("z = y + 1;", [
            ("ERRO_NOME", 1, 1, ["z"]),
            ("ERRO_NOME", 1, 5, ["y"]),
        ])
        self.conferir_erros("print(x + y);", [
            ("ERRO_NOME", 1, 7, ["x"]),
            ("ERRO_NOME", 1, 11, ["y"]),
        ])


    def test_erro_propagado_sem_diagnosticos_em_cascata(self):
        arvore, _ = self.conferir_erros(
            "int x; x=(y + 1) * 2;",
            [("ERRO_NOME", 1, 11, ["y"])],
        )
        
        produto = arvore["comandos"][1]["expressao"]
        self.assertEqual(produto["tipo_expr"], semantic.ERRO)
        self.assertEqual(produto["esquerda"]["tipo_expr"], semantic.ERRO)
        self.conferir_erros("if(y){}", [("ERRO_NOME", 1, 4, ["y"])])


    def test_uso_antes_da_declaracao(self):
        arvore, escopos = self.conferir_erros(
            "print(x); int x; print(x);", [("ERRO_NOME", 1, 7, ["x"])],
        )
        
        self.assertIsNone(arvore["comandos"][0]["expressao"]["simbolo"])
        self.assertIs(arvore["comandos"][2]["expressao"]["simbolo"], escopos[0]["x"])


    def test_redeclaracao_preserva_simbolo_anterior(self):
        arvore, escopos = self.conferir_erros(
            "int x;\nbool x;\nx=1;\nprint(x);",
            [("ERRO_REDECLARACAO", 2, 6, ["x", "linha 1, coluna 5"])],
        )
        
        comandos = arvore["comandos"]
        simbolo = comandos[0]["simbolo"]
        self.assertIsNone(comandos[1]["simbolo"])
        self.assertIs(escopos[0]["x"], simbolo)
        self.assertIs(comandos[2]["simbolo"], simbolo)
        self.assertIs(comandos[3]["expressao"]["simbolo"], simbolo)
        self.assertEqual(simbolo["tipo"], "int")


    def test_sombreamento_respeita_ordem_e_saida_do_bloco(self):
        arvore, _, erros = analisar(
            "int x; {print(x); bool x; x=true; print(x);} print(x);"
        )
        
        self.assertEqual(erros, [])
        externo, bloco, saida = arvore["comandos"]
        antes, local, atribuicao, depois = bloco["comandos"]
        self.assertIs(antes["expressao"]["simbolo"], externo["simbolo"])
        self.assertIs(atribuicao["simbolo"], local["simbolo"])
        self.assertIs(depois["expressao"]["simbolo"], local["simbolo"])
        self.assertIs(saida["expressao"]["simbolo"], externo["simbolo"])
        self.assertNotEqual(externo["simbolo"]["id"], local["simbolo"]["id"])


    def test_resolucao_no_escopo_mais_proximo(self):
        arvore, _, erros = analisar("int x; {bool x; {print(x);}}")
        self.assertEqual(erros, [])
        bloco = arvore["comandos"][1]
        local = bloco["comandos"][0]["simbolo"]
        uso = bloco["comandos"][1]["comandos"][0]["expressao"]
        self.assertIs(uso["simbolo"], local)
        self.assertEqual(uso["tipo_expr"], "bool")


    def test_variavel_local_nao_escapa(self):
        self.conferir_erros("{int x;} print(x);", [("ERRO_NOME", 1, 16, ["x"])])
        self.conferir_erros("{int x;} {print(x);}", [("ERRO_NOME", 1, 17, ["x"])])


    def test_blocos_irmaos_podem_declarar_o_mesmo_nome(self):
        arvore, _, erros = analisar("{int x; print(x);} {bool x; print(x);}")
        self.assertEqual(erros, [])
        simbolos = [bloco["comandos"][0]["simbolo"] for bloco in arvore["comandos"]]
        self.assertNotEqual(simbolos[0]["id"], simbolos[1]["id"])


    def test_condicoes_exigem_bool(self):
        for comando in ("if", "while"):
            with self.subTest(comando=comando):
                self.conferir_erros(f"{comando}(1){{}}", [
                    ("ERRO_TIPO", 1, 1, [comando, "bool", "int"]),
                ])


    def test_blocos_nao_executados_tambem_sao_analisados(self):
        self.conferir_erros("if(false){\nprint(y);\n}else{\nprint(z);\n}", [
            ("ERRO_NOME", 2, 7, ["y"]),
            ("ERRO_NOME", 4, 7, ["z"]),
        ])
        
        self.conferir_erros("while(false){\nprint(y);\n}", [
            ("ERRO_NOME", 2, 7, ["y"]),
        ])


    def test_divisao_por_zero_nao_e_erro_semantico(self):
        for texto in ("print(1/0);", "print(false AND (1/0>0));"):
            with self.subTest(texto=texto):
                _, _, erros = analisar(texto)
                self.assertEqual(erros, [])


    def test_posicoes_com_crlf_e_tab(self):
        self.conferir_erros("int x;\r\n\tx=true;", [
            ("ERRO_TIPO", 2, 2, ["x", "int", "bool"]),
        ])


    def test_analises_independentes(self):
        primeira, escopos, erros = analisar("int x;")
        self.assertEqual(erros, [])
        self.conferir_erros("print(x);", [("ERRO_NOME", 1, 7, ["x"])])
        _, novos_escopos, erros = analisar("bool x;")
        self.assertEqual(erros, [])
        self.assertEqual(escopos[0]["x"]["tipo"], "int")
        self.assertEqual(novos_escopos[0]["x"]["tipo"], "bool")
        self.assertIsNot(primeira["comandos"][0]["simbolo"], novos_escopos[0]["x"])


    def test_extensao_for_valida(self):
        _, _, erros = analisar("int i; for(i=0;i<3;i=i+1){print(i);}")
        self.assertEqual(erros, [])


    def test_extensao_for_analisa_todas_as_partes(self):
        self.conferir_erros("for(i=0;true;i=i+1){}", [
            ("ERRO_NOME", 1, 5, ["i"]),
            ("ERRO_NOME", 1, 14, ["i"]),
            ("ERRO_NOME", 1, 16, ["i"]),
        ])
        
        self.conferir_erros("int i;\nfor(i=0;1;i=true){\nprint(y);\n}", [
            ("ERRO_TIPO", 2, 1, ["for", "bool", "int"]),
            ("ERRO_TIPO", 2, 11, ["i", "int", "bool"]),
            ("ERRO_NOME", 3, 7, ["y"]),
        ])


if __name__ == "__main__":
    unittest.main(verbosity=2)
