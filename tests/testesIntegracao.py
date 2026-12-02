import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory
from textwrap import dedent

MAIN = Path(__file__).resolve().parents[1] / "main.py"
PASTA_TESTES = TemporaryDirectory()


def verificar(programa, saida_esperada=(), erro_esperado=None):
    fonte = Path(PASTA_TESTES.name) / "programa.txt"
    fonte.write_text(dedent(programa).strip(), encoding="utf-8")
    
    resultado = subprocess.run(
        [sys.executable, "-B", "-X", "utf8", str(MAIN), str(fonte)],
        capture_output=True,
        encoding="utf-8",
    )

    assert resultado.stdout.splitlines() == list(saida_esperada), resultado.stdout
    
    if erro_esperado is None:
        assert resultado.returncode == 0, resultado.stderr
        
    else:
        assert resultado.returncode == 1, resultado.stderr
        assert erro_esperado in resultado.stderr, resultado.stderr
        
        

def test_precedencia_e_divisao_inteira():
    verificar("""
              
        print(2 + 3 * 4);
        print((2 + 3) * 4);
        print(10 - 3 - 2);
        print((0 - 7) / 2);
        
    """, ["14", "20", "5", "-3"])


def test_condicional_percorre_os_dois_ramos():
    verificar("""
        bool aprovado;
        
        if (aprovado) { 
            print(1); 
            
        } else { 
            print(2); 
            }
            
        aprovado = true OR false AND false;
        
        if (aprovado) { 
            print(3); 
            
        } else { 
            print(4); 
        
        }
    """, ["2", "3"])


def test_laco_reinicia_a_variavel_local():
    verificar("""
        int contador;
        int valor;
        valor = 9;
        
        while (contador < 2) {
            
            int valor;
            valor = valor + 1;
            print(valor);
            contador = contador + 1;
        }
        
        print(valor);
        
    """, ["1", "1", "9"])


def test_programa_vazio_termina_sem_saida():
    verificar("", [])


def test_caractere_invalido():
    verificar("@x", erro_esperado="Erro léxico na linha 1, coluna 1: Caractere inválido: '@'")


def test_soma_sem_segundo_operando():
    verificar("print(2 + );", erro_esperado="Erro sintático: Linha 1, coluna 11: esperado")


def test_uso_de_variavel_nao_declarada():
    verificar("print(total);", erro_esperado="1:7 [ERRO_NOME] Identificador 'total' não foi declarado")


def test_divisao_por_zero():
    verificar("print(1 / 0);", erro_esperado="(linha 1, coluna 9): divisão por zero")


if __name__ == "__main__":
    test_precedencia_e_divisao_inteira()
    test_condicional_percorre_os_dois_ramos()
    test_laco_reinicia_a_variavel_local()
    test_programa_vazio_termina_sem_saida()
    test_caractere_invalido()
    test_soma_sem_segundo_operando()
    test_uso_de_variavel_nao_declarada()
    test_divisao_por_zero()
    print('Os 8 testes passaram!')
