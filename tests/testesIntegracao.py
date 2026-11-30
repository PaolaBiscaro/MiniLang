"""Execute: python tests/testesIntegracao.py [pasta_do_projeto]."""
import contextlib
import copy
import io
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile

sys.dont_write_bytecode = True
if hasattr(sys.stdout, 'reconfigure'):
    sys.stdout.reconfigure(encoding='utf-8')
RAIZ = Path(sys.argv[1]).resolve() if len(sys.argv) > 1 else Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ))
from minilang import lexer, parser, semantic, IR_generator, bytecode_generator, vm
from reconhecedores.boolean import boolean

resultados = []


def testar(nome, funcao, *args):
    try:
        funcao(*args)
        resultados.append((nome, True, ''))
    except Exception as erro:
        resultados.append((nome, False, f'{type(erro).__name__}: {erro}'))


def exigir(condicao, mensagem):
    if not condicao:
        raise AssertionError(mensagem)


def lexar(texto):
    lexer.source = texto
    lexer.start = lexer.current = 0
    lexer.line = lexer.column = lexer.start_line = lexer.start_column = 1
    lexer.tokens, lexer.errors = [], []
    return lexer.scan_tokens()


def analisar(texto):
    tokens, erros = lexar(texto)
    exigir(not erros, str(erros))
    parser.iniciar(tokens)
    arvore = parser.programa()
    _, diagnosticos = semantic.analisar(arvore)
    return arvore, diagnosticos


def compilar(texto):
    arvore, diagnosticos = analisar(texto)
    exigir(not diagnosticos, str(diagnosticos))
    anterior = copy.deepcopy(arvore)
    ri = IR_generator.gerar_ri(arvore, diagnosticos)
    exigir(arvore == anterior, 'AST modificada pelo gerador')
    ri_anterior = copy.deepcopy(ri)
    bytecode = bytecode_generator.gerar_bytecode(ri)
    exigir(ri == ri_anterior, 'RI modificada pelo gerador')
    exigir(isinstance(bytecode, dict), 'Gerador não devolveu o artefato')
    return bytecode


def executar_caso(texto, esperado):
    bytecode = compilar(texto)
    anterior = copy.deepcopy(bytecode)
    resultado = vm.executar(bytecode, imprimir=False)
    exigir(resultado['saida'] == esperado, repr(resultado['saida']))
    exigir(resultado['pilha'] == [], 'Pilha não terminou vazia')
    exigir(bytecode == anterior, 'VM modificou o artefato')
    exigir(resultado == vm.executar(bytecode, imprimir=False), 'Estado vazou entre execuções')
    exigir(json.loads(json.dumps(bytecode)) == bytecode, 'JSON mudou o artefato')


validos = [
    ('vazio', '', []), ('comentário', '// comentário', []), ('blocos vazios', '{} {{}}', []),
    ('precedência', 'print(2+3*4);', ['14']),
    ('parênteses', 'print((2+3)*4);', ['20']),
    ('associatividade', 'print(10-3-2);', ['5']),
    ('divisão negativa', 'print((0-7)/2); print(7/(0-2)); print((0-7)/(0-2));', ['-3','-3','3']),
    ('lógica', 'print(true OR false AND false); print((true OR false) AND false);', ['true','false']),
    ('igualdade de bool', 'print(true==false); print(true!=false);', ['false','true']),
    ('comparação e igualdade', 'print(1<2==true);', ['true']),
    ('todos relacionais', 'print(1<2); print(1<=1); print(2>1); print(2>=2); print(1==1); print(1!=2);', ['true']*6),
    ('inicialização', 'int x; bool b; print(x); print(b);', ['0','false']),
    ('atribuição', 'int x; x=2+3*4; print(x);', ['14']),
    ('sombreamento e ordem', 'int x; x=7; {print(x); bool x; x=true; print(x);} print(x);', ['7','true','7']),
    ('blocos irmãos', '{int x; x=1; print(x);} {int x; print(x);}', ['1','0']),
    ('reinicialização local', 'int i; while(i<2){int k; k=k+1; print(k); i=i+1;}', ['1','1']),
    ('if verdadeiro', 'if(true){print(1);}else{print(0);}', ['1']),
    ('if falso', 'if(false){print(1);}else{print(0);}', ['0']),
    ('ramo não executado', 'if(false){print(1/0);}', []),
    ('while zero', 'while(false){print(99);}', []),
    ('while uma', 'int n; n=1; while(n>0){print(n); n=n-1;}', ['1']),
    ('while várias', 'int n; n=2; while(n>0){if(n==2){print(n);}else{print(0);} n=n-1;}', ['2','0']),
    ('for', 'int i; for(i=0;i<3;i=i+1){print(i);}', ['0','1','2']),
    ('for zero', 'int i; for(i=4;i<3;i=i+1){print(i);} print(i);', ['4']),
    ('for aninhado', 'int i; int j; for(i=0;i<2;i=i+1){for(j=0;j<2;j=j+1){print(i+j);}}', ['0','1','1','2']),
    ('nomes de temporários', 'int t1; int s0; t1=2+3; s0=t1*2; print(s0);', ['10']),
    ('prefixos reservados', 'int ANDx; int trueValue; int print2; ANDx=1; trueValue=2; print2=3; print(ANDx+trueValue+print2);', ['6']),
    ('declaração após comando', 'print(1); int x; x=2; print(x);', ['1','2']),
    ('CRLF TAB e zeros', 'int x;\r\n\tx=007; // comentário\r\nprint(x);', ['7']),
    ('exemplo com bloco', 'int total; total=10; {int limite; limite=5;} print(total);', ['10']),
]
for nome, fonte, esperado in validos:
    testar('execução: '+nome, executar_caso, fonte, esperado)


def sintaxe_invalida(fonte, coluna, esperado, encontrado):
    tokens, erros = lexar(fonte)
    exigir(not erros, 'Era esperado erro sintático, não léxico')
    parser.iniciar(tokens)
    try:
        parser.programa()
    except SyntaxError as erro:
        mensagem = str(erro)
        exigir(mensagem.startswith(f'Linha 1, coluna {coluna}:'), mensagem)
        exigir(f'esperado {esperado}, encontrado {encontrado} (' in mensagem, mensagem)
        return
    raise AssertionError('Entrada inválida aceita')


primario = 'inteiro, booleano, identificador ou "("'
for fonte, coluna, esperado, encontrado in [
    ('print(2 + );', 11, primario, 'RPAREN'),
    ('if(true) print(1);', 10, 'LBRACE', 'KW_PRINT'),
    ('int x=2;', 6, 'SEMICOLON', 'ASSIGN'),
    ('print(-7);', 7, primario, 'MINUS'),
    ('print(1<2<3);', 10, 'RPAREN', 'LESS'),
    ('print(true==false==false);', 18, 'RPAREN', 'EQUAL_EQUAL'),
    ('while(true) print(1);', 13, 'LBRACE', 'KW_PRINT'),
]:
    testar('sintaxe: '+fonte, sintaxe_invalida, fonte, coluna, esperado, encontrado)


def semantica_invalida(fonte, esperados):
    _, diagnosticos = analisar(fonte)
    exigir(len(diagnosticos) == len(esperados), str(diagnosticos))
    for erro, (tipo, linha, coluna, causas) in zip(diagnosticos, esperados):
        exigir(erro['tipo'] == tipo, str(erro))
        exigir((erro['linha'], erro['coluna']) == (linha, coluna), str(erro))
        for causa in causas:
            exigir(causa in erro['mensagem'], str(erro))


for fonte, esperados in [
    ('print(y);', [('ERRO_NOME', 1, 7, ["'y'", 'não foi declarado'])]),
    ('int x; bool x;', [('ERRO_REDECLARACAO', 1, 13, ["'x'", 'linha 1, coluna 5'])]),
    ('int x; x=true;', [('ERRO_TIPO', 1, 8, ["'x'", 'exige int', 'recebeu bool'])]),
    ('print(1==true);', [('ERRO_TIPO', 1, 8, ["'=='", 'mesmo tipo', 'recebeu int e bool'])]),
    ('if(1){print(7);}', [('ERRO_TIPO', 1, 1, ["'if'", 'exige bool', 'recebeu int'])]),
    ('if(false){print(y);}', [('ERRO_NOME', 1, 17, ["'y'", 'não foi declarado'])]),
    ('z = y + 1;', [
        ('ERRO_NOME', 1, 1, ["'z'", 'não foi declarado']),
        ('ERRO_NOME', 1, 5, ["'y'", 'não foi declarado']),
    ]),
    ('print(x); int x;', [('ERRO_NOME', 1, 7, ["'x'", 'não foi declarado'])]),
    ('{int x;} {print(x);}', [('ERRO_NOME', 1, 17, ["'x'", 'não foi declarado'])]),
]:
    testar('semântica: '+fonte, semantica_invalida, fonte, esperados)


def erro_runtime(fonte, coluna):
    bytecode = compilar(fonte)
    try:
        vm.executar(bytecode, imprimir=False)
    except ValueError as erro:
        exigir('divisão por zero' in str(erro), str(erro))
        exigir(f'(linha 1, coluna {coluna})' in str(erro), str(erro))
        return
    raise AssertionError('Não detectou divisão por zero')


for fonte, coluna in [('print(1/0);', 8), ('print(false AND (1/0>0));', 19),
                      ('print(true OR (1/0>0));', 17)]:
    testar('execução inválida: '+fonte, erro_runtime, fonte, coluna)


def posicao_crlf():
    for quebra in ['\r\n','\r','\n']:
        tokens, erros = lexar('int x;'+quebra+'\tprint(x);')
        exigir(not erros and tokens[3]['line'] == 2 and tokens[3]['column'] == 2, str(tokens[3]))
        exigir(tokens[-1]['line'] == 2 and tokens[-1]['column'] == 11, str(tokens[-1]))


def invalido_lexico():
    tokens, erros = lexar('@x ! != é')
    exigir([(e['line'], e['column'], e['character']) for e in erros]
           == [(1, 1, '@'), (1, 4, '!'), (1, 9, 'é')], str(erros))
    exigir(all(e['message'] == 'Caractere inválido' for e in erros), str(erros))
    exigir([t['type'] for t in tokens] == ['IDENT','BANG_EQUAL','EOF'], str(tokens))


def origem_print():
    bytecode = compilar('  print(1 + 2);')
    indice = next(i for i, inst in enumerate(bytecode['instrucoes']) if inst['op']=='PRINT')
    exigir(bytecode['mapa_origem'][indice] == {'linha':1,'coluna':3}, str(bytecode['mapa_origem']))


def bloqueio_ri():
    try:
        IR_generator.gerar_ri({'tipo':'Programa','comandos':[]},[{'mensagem':'erro'}])
    except ValueError:
        return
    raise AssertionError('RI não bloqueou diagnósticos')


def parser_vazio():
    try:
        parser.iniciar([])
    except ValueError:
        return
    raise AssertionError('Não lançou ValueError')


def reconhecedor_bool():
    exigir(boolean('true') == 'BOOL_LITERAL', 'true')
    exigir(boolean('false') == 'BOOL_LITERAL', 'false')
    exigir(boolean('TRUE') is None and boolean('trueValue') is None, 'Aceitou palavra inválida')


for nome, funcao in [('CRLF/TAB/EOF',posicao_crlf),('erros léxicos independentes',invalido_lexico),
                     ('origem PRINT',origem_print),('bloqueio RI',bloqueio_ri),
                     ('parser iniciar vazio',parser_vazio),('reconhecedor boolean',reconhecedor_bool)]:
    testar(nome,funcao)


def artefato(instrucoes, tipos=None):
    return {'versao':1,'instrucoes':instrucoes,'tipos_memoria':tipos or [],'mapa_origem':[None]*len(instrucoes)}


def vm_invalida(bytecode, mensagem):
    try:
        vm.executar(bytecode,limite_passos=20,imprimir=False)
    except ValueError as erro:
        exigir(mensagem in str(erro), str(erro))
        return
    raise AssertionError('VM aceitou artefato inválido')


halt={'op':'HALT'}
invalidos_vm = [
    ([{'op':'LOAD','endereco':0},halt],['int'],'ainda não escrita'),
    ([{'op':'ADD'},halt],[],'pilha insuficiente'),
    ([{'op':'PRINT'},halt],[],'pilha insuficiente'),
    ([{'op':'STORE','endereco':0},halt],['int'],'pilha insuficiente'),
    ([{'op':'JMP_FALSE','destino':1},halt],[],'pilha insuficiente'),
    ([{'op':'LOAD','endereco':-1},halt],['int'],'posição de memória inválida'),
    ([{'op':'JMP','destino':2},halt],[],'destino de salto inválido'),
    ([{'op':'PUSH_INT','valor':True},halt],[],'valor incompatível'),
    ([{'op':'PUSH_BOOL','valor':1},halt],[],'valor incompatível'),
    ([{'op':'PUSH_INT','valor':1},{'op':'STORE','endereco':0},halt],['bool'],'tipo incompatível'),
    ([{'op':'PUSH_INT','valor':1},{'op':'JMP_FALSE','destino':2},halt],[],'exige bool'),
    ([{'op':'PUSH_INT','valor':1},{'op':'PUSH_BOOL','valor':True},{'op':'EQ'},halt],[],'operandos incompatíveis'),
    ([{'op':'XYZ'},halt],[],'instrução desconhecida'),
    ([{'op':'JMP','destino':0},halt],[],'limite de passos excedido'),
]
for i,(instrucoes,tipos,mensagem) in enumerate(invalidos_vm):
    testar(f'VM inválida {i+1}',vm_invalida,artefato(instrucoes,tipos),mensagem)


def vm_saltos():
    for condicao in [True,False]:
        bc=artefato([{'op':'PUSH_BOOL','valor':condicao},{'op':'JMP_FALSE','destino':4},
                     {'op':'PUSH_INT','valor':7},{'op':'PRINT'},halt])
        r=vm.executar(bc,imprimir=False)
        exigir(r['pilha']==[] and r['saida']==(['7'] if condicao else []),str(r))


def compilacao_independente():
    with tempfile.TemporaryDirectory(prefix='minilang_auditoria_') as pasta:
        pasta=Path(pasta)
        fonte=pasta/'programa.min'
        destino=pasta/'programa.bc'
        fonte.write_text('print(2+3*4);',encoding='utf-8')
        env=dict(os.environ,PYTHONDONTWRITEBYTECODE='1',PYTHONIOENCODING='utf-8')
        cmd=[sys.executable,'-B',str(RAIZ/'main.py'),str(fonte),'-o',str(destino),'--somente-compilar']
        r=subprocess.run(cmd,cwd=pasta,env=env,capture_output=True,encoding='utf-8')
        exigir(r.returncode==0 and r.stdout=='',r.stderr)
        exigir(destino.exists(),'Não salvou o bytecode solicitado')
        fonte.unlink()
        r=subprocess.run([sys.executable,'-B',str(RAIZ/'minilang/vm.py'),str(destino)],cwd=pasta,env=env,capture_output=True,encoding='utf-8')
        exigir(r.returncode==0 and r.stdout.splitlines()==['14'] and not r.stderr,str(r))


def bloqueio_artefato_antigo(texto, mensagem, posicao, causa, etapa_bloqueada):
    with tempfile.TemporaryDirectory(prefix='minilang_bloqueio_') as pasta:
        pasta = Path(pasta)
        fonte = pasta / 'programa.min'
        destino = pasta / 'programa.bc'
        env = dict(os.environ, PYTHONDONTWRITEBYTECODE='1', PYTHONIOENCODING='utf-8')
        cmd = [sys.executable, '-B', str(RAIZ/'main.py'), str(fonte), '-o', str(destino)]
        fonte.write_text('print(14);', encoding='utf-8')
        valido = subprocess.run(cmd + ['--somente-compilar'], cwd=pasta, env=env,
                                capture_output=True, encoding='utf-8', timeout=15)
        exigir(valido.returncode == 0 and valido.stdout == '', valido.stderr)
        anterior = destino.read_bytes()
        fonte.write_text(texto, encoding='utf-8')
        resultado = subprocess.run(cmd, cwd=pasta, env=env, capture_output=True,
                                   encoding='utf-8', timeout=15)
        exigir(resultado.returncode == 1 and resultado.stdout == '', str(resultado))
        for trecho in (mensagem, posicao, causa):
            exigir(trecho in resultado.stderr, resultado.stderr)
        for ausente in ('Traceback', 'Saída do programa:', 'Bytecode salvo em:', etapa_bloqueada):
            exigir(ausente not in resultado.stderr, resultado.stderr)
        exigir(destino.read_bytes() == anterior, 'O erro alterou o bytecode anterior')


def compilacao_atual_e_tokens():
    with tempfile.TemporaryDirectory(prefix='minilang_atual_') as pasta:
        pasta = Path(pasta)
        fonte = pasta / 'programa.min'
        destino = pasta / 'programa.bc'
        env = dict(os.environ, PYTHONDONTWRITEBYTECODE='1', PYTHONIOENCODING='utf-8')
        cmd = [sys.executable, '-B', str(RAIZ/'main.py'), str(fonte), '-o', str(destino)]
        fonte.write_text('print(14);', encoding='utf-8')
        anterior = subprocess.run(cmd, cwd=pasta, env=env, capture_output=True,
                                  encoding='utf-8', timeout=15)
        exigir(anterior.returncode == 0 and anterior.stdout == '14\n', str(anterior))
        bytecode_anterior = destino.read_bytes()
        fonte.write_text('print(99);', encoding='utf-8')
        atual = subprocess.run(cmd, cwd=pasta, env=env, capture_output=True,
                              encoding='utf-8', timeout=15)
        exigir(atual.returncode == 0 and atual.stdout == '99\n', str(atual))
        exigir(destino.read_bytes() != bytecode_anterior, 'Bytecode não foi atualizado')
        exigir(vm.executar(vm.carregar(destino), imprimir=False)['saida'] == ['99'],
               'O bytecode salvo não corresponde à execução atual')
        esperado = [
            'Tokens', "1:1 KW_PRINT 'print'", "1:6 LPAREN '('",
            "1:7 INT_LITERAL '99'", "1:9 RPAREN ')'", "1:10 SEMICOLON ';'",
            "1:11 EOF ''", '',
        ]
        exigir(atual.stderr.splitlines()[:len(esperado)] == esperado, atual.stderr)
        for etapa in ('Tabelas de símbolos', 'AST anotada', 'Representação intermediária', 'Bytecode'):
            exigir(etapa in atual.stderr, atual.stderr)


testar('VM consome condição nos dois caminhos',vm_saltos)
testar('CLI compilar e VM independente',compilacao_independente)
for nome, texto, mensagem, posicao, causa, etapa_bloqueada in [
    ('léxico', '@x', 'Erro léxico', 'linha 1, coluna 1', "'@'", 'Tabelas de símbolos'),
    ('sintático', 'print(2 + );', 'Erro sintático', 'Linha 1, coluna 11',
     "encontrado RPAREN (')')", 'Tabelas de símbolos'),
    ('semântico', 'int x; x=true;', '[ERRO_TIPO]', '1:8',
     'exige int, recebeu bool', 'Representação intermediária'),
]:
    testar('CLI bloqueia artefato antigo: '+nome, bloqueio_artefato_antigo,
           texto, mensagem, posicao, causa, etapa_bloqueada)
testar('CLI executa compilação atual e lista tokens em stderr', compilacao_atual_e_tokens)


def executar_arquivo(caso):
    fonte = RAIZ / 'arquivo-txt' / caso['arquivo']
    exigir(fonte.is_file(), f'Arquivo de teste ausente: {fonte}')
    with tempfile.TemporaryDirectory(prefix='minilang_arquivo_') as pasta:
        destino = Path(pasta) / 'programa.bc'
        env = dict(os.environ, PYTHONDONTWRITEBYTECODE='1', PYTHONIOENCODING='utf-8')
        resultado = subprocess.run(
            [sys.executable, '-B', str(RAIZ/'main.py'), str(fonte), '-o', str(destino)],
            cwd=pasta, env=env, capture_output=True, encoding='utf-8', timeout=15,
        )
        fase = caso['fase']
        codigo = 0 if fase == 'sucesso' else 1
        exigir(resultado.returncode == codigo, str(resultado))
        exigir(resultado.stdout.splitlines() == caso['saida'], repr(resultado.stdout))
        exigir('Traceback' not in resultado.stderr, resultado.stderr)

        diagnosticos = [linha for linha in resultado.stderr.splitlines()
                       if linha.startswith('Erro ') or ' [ERRO_' in linha]
        exigir(len(diagnosticos) == len(caso['diagnosticos']), str(diagnosticos))
        for obtido, esperado in zip(diagnosticos, caso['diagnosticos']):
            exigir(esperado in obtido, obtido)

        fases = {
            'lexica': 'Erro léxico', 'sintatica': 'Erro sintático',
            'semantica': ' [ERRO_', 'execucao': 'Erro na VM:',
        }
        if fase != 'sucesso':
            exigir(all(fases[fase] in erro for erro in diagnosticos), str(diagnosticos))

        compilou = fase in ('sucesso', 'execucao')
        exigir(destino.exists() == compilou, f'Bytecode inesperado na fase {fase}')
        if fase == 'sucesso':
            saida = vm.executar(vm.carregar(destino), imprimir=False)['saida']
            exigir(saida == caso['saida'], str(saida))
        elif not compilou:
            exigir('Saída do programa:' not in resultado.stderr, resultado.stderr)


casos_arquivos = json.loads((RAIZ/'arquivo-txt/casos_teste.json').read_text(encoding='utf-8'))
for caso in casos_arquivos:
    testar('arquivo: '+caso['arquivo'], executar_arquivo, caso)

for nome, sucesso, erro in resultados:
    if not sucesso:
        print('[FALHOU]',nome,'->',erro[:500])
aprovados=sum(sucesso for _,sucesso,_ in resultados)
print(f'Resultado: {aprovados}/{len(resultados)} testes aprovados.')
raise SystemExit(0 if aprovados==len(resultados) else 1)
