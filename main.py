from pathlib import Path
import argparse
import sys

from minilang import ast_nodes, lexer, parser, semantic
from minilang import IR_generator, bytecode_generator, vm


def main():
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    if hasattr(sys.stderr, "reconfigure"):
        sys.stderr.reconfigure(encoding="utf-8")

    pasta_projeto = Path(__file__).parent
    argumentos = argparse.ArgumentParser(description="Compila e executa MiniLang.")
    argumentos.add_argument(
        "arquivo", nargs="?", type=Path,
        default=pasta_projeto / "arquivo-txt" / "programa.txt",
    )
    argumentos.add_argument("-o", "--saida", type=Path)
    argumentos.add_argument("--somente-compilar", action="store_true")
    opcoes = argumentos.parse_args()
    caminho = opcoes.arquivo
    caminho_bytecode = opcoes.saida or caminho.with_suffix(".bc")
    if caminho.resolve() == caminho_bytecode.resolve():
        print("O arquivo de bytecode deve ser diferente do fonte.", file=sys.stderr)
        return 1

    try:
        texto = caminho.read_text(encoding="utf-8")
    except (OSError, UnicodeError) as erro:
        print(f"Erro ao ler {caminho}: {erro}", file=sys.stderr)
        return 1

    lexer.source = texto.replace("\r\n", "\n")
    lexer.start = 0
    lexer.current = 0
    lexer.line = 1
    lexer.column = 1
    lexer.start_line = 1
    lexer.start_column = 1
    lexer.tokens = []
    lexer.errors = []

    tokens, errors = lexer.scan_tokens()
    print("Tokens", file=sys.stderr)
    for token in tokens:
        print(
            f'{token["line"]}:{token["column"]} '
            f'{token["type"]} {token["lexeme"]!r}',
            file=sys.stderr,
        )
    print(file=sys.stderr)

    if errors:
        for error in errors:
            print(
                f'Erro léxico na linha {error["line"]}, '
                f'coluna {error["column"]}: '
                f'{error["message"]}: {error["character"]!r}.',
                file=sys.stderr,
            )
        return 1

    parser.iniciar(tokens)
    try:
        arvore = parser.programa()
    except SyntaxError as erro:
        print(f"Erro sintático: {erro}", file=sys.stderr)
        return 1

    escopos, diagnosticos = semantic.analisar(arvore)


    print("Tabelas de símbolos", file=sys.stderr)
    for escopo, tabela in enumerate(escopos):
        nome_escopo = "global" if escopo == 0 else "bloco"
        print(f"Escopo {escopo} ({nome_escopo})", file=sys.stderr)
        if not tabela:
            print("  (sem declarações)", file=sys.stderr)
        for nome, simbolo in tabela.items():
            token = simbolo["token"]
            print(
                f'  {simbolo["id"]} {nome}: {simbolo["tipo"]} '
                f'em {token["line"]}:{token["column"]}',
                file=sys.stderr,
            )

    print("\nAST anotada", file=sys.stderr)
    print(ast_nodes.visualizar(arvore), file=sys.stderr)
    print("\nDiagnósticos semânticos", file=sys.stderr)
    if not diagnosticos:
        print("Nenhum erro semântico.", file=sys.stderr)
    for erro in diagnosticos:
        print(
            f'{erro["linha"]}:{erro["coluna"]} '
            f'[{erro["tipo"]}] {erro["mensagem"]}',
            file=sys.stderr,
        )

    
    if diagnosticos:
        return 1

    try:
        instrucoes_ri = IR_generator.gerar_ri(arvore, diagnosticos)
        print("\nRepresentação intermediária", file=sys.stderr)
        print(IR_generator.visualizar(instrucoes_ri), file=sys.stderr)

        bytecode = bytecode_generator.gerar_bytecode(instrucoes_ri)
        print("\nBytecode", file=sys.stderr)
        print(bytecode_generator.visualizar(bytecode), file=sys.stderr)

        bytecode_generator.salvar(bytecode, caminho_bytecode)
        print(f"\nBytecode salvo em: {caminho_bytecode}", file=sys.stderr)
    except (ValueError, OSError) as erro:
        print(f"Erro na geração de código: {erro}", file=sys.stderr)
        return 1

    if opcoes.somente_compilar:
        return 0

    try:
        print("\nSaída do programa:", file=sys.stderr)

        vm.executar(bytecode)
    except ValueError as erro:
        print(f"Erro na VM: {erro}", file=sys.stderr)
        return 1

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
