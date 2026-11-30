# MiniLang

Integrantes:
Lucas Hygidio - 1996610,
Paola Biscaro - 2005412,
Lorena de Souza - 1996291,
Heloísa Ribeiro - 1992348.

---
## Executando o projeto

O projeto usa Python 3 e apenas a biblioteca padrão. Os comandos abaixo devem ser executados na pasta principal do MiniLang.

### Compilar e executar o programa

```sh
python main.py
```

Sem informar um arquivo, o programa lê `arquivo-txt/programa.txt`. O fluxo completo é:

```text
Código-fonte → Lexer → Parser / AST → Semântico / AST anotada
            → Representação intermediária (RI) → Bytecode → VM
```

O compilador verifica a sintaxe, os símbolos, os escopos e os tipos. Se não houver erros, gera a RI, traduz suas instruções para bytecode, resolve os destinos dos saltos e salva o resultado em `arquivo-txt/programa.bc`. Depois, a VM executa o bytecode produzido nessa mesma compilação.

O arquivo padrão atual contém um laço que aumenta `total` de `10` até `15`. A saída esperada é:

```text
15
```

Para informar o arquivo de entrada explicitamente:

```sh
python main.py arquivo-txt/programa.txt
```

Sem a opção `-o`, o bytecode é salvo ao lado do fonte, usando o mesmo nome com a extensão `.bc`. Para escolher o destino:

```sh
python main.py arquivo-txt/programa.txt -o arquivo-txt/resultado.bc
```

### Gerar o bytecode sem executar a VM

```sh
python main.py arquivo-txt/programa.txt --somente-compilar -o arquivo-txt/programa.bc
```

A opção `--somente-compilar` realiza as análises, gera a RI e salva o bytecode, mas encerra antes de iniciar a VM. A pasta de destino precisa existir, e o arquivo de saída deve ser diferente do código-fonte.

O arquivo `.bc` usa JSON UTF-8 e contém a versão do formato, as instruções, os tipos das posições de memória e o mapa de origem com linha e coluna. Ele pode ser reutilizado em outra execução. O formato está detalhado na seção **RI, bytecode e VM**.

### Executar o bytecode separadamente

Depois de gerar o arquivo, execute:

```sh
python -m minilang.vm arquivo-txt/programa.bc
```

A VM lê o bytecode salvo e executa suas instruções sem precisar do código-fonte correspondente, da AST ou de uma nova compilação. Cada execução começa com contador de instruções, pilha, memória e saída novos.

A VM implementa operações aritméticas, relacionais e lógicas, leitura e escrita na memória, saltos, `PRINT` e `HALT`. Inteiros e booleanos têm tipos distintos. Ela também informa falhas como divisão por zero, instrução inválida, memória inválida ou ainda não escrita, tipos incompatíveis e pilha insuficiente.

O limite padrão é de 1 milhão de instruções. Para definir outro limite na execução independente:

```sh
python -m minilang.vm arquivo-txt/programa.bc --limite-passos 100000
```

O valor precisa ser positivo. Se o limite for atingido antes do término, a VM interrompe a execução com um diagnóstico.

### Inspecionar as etapas e os resultados

Durante a compilação, `main.py` mostra os tokens, as tabelas de símbolos, a AST anotada, os diagnósticos semânticos, a RI e a listagem do bytecode. Cada token aparece com linha, coluna, categoria e lexema, incluindo `EOF`. Essas informações e os erros são escritos em `stderr`; somente os valores dos comandos MiniLang `print` são escritos em `stdout`.

O registro [arquivo-txt/evidencias_programa.txt](arquivo-txt/evidencias_programa.txt) reúne o fonte, os tokens, a AST anotada, os símbolos e tipos, a RI, o bytecode completo e a saída da VM de uma mesma compilação válida. Os hashes SHA-256 identificam os arquivos `programa.txt` e `programa.bc` usados nesse registro.

Para reproduzir a compilação e guardar as etapas e a saída em arquivos separados:

```sh
python -B main.py arquivo-txt/programa.txt > arquivo-txt/saida_vm.txt 2> arquivo-txt/etapas_compilacao.txt
```

Esses arquivos são gerados pelo comando acima. Guarde-os junto do fonte e do bytecode da mesma execução. Se o fonte mudar, gere novas evidências para não misturar versões.

Erros léxicos, sintáticos ou semânticos bloqueiam a geração de novo bytecode e a execução integrada. Um bytecode anterior pode continuar salvo, mas não é executado automaticamente quando a compilação falha. Na execução independente, a VM executa o arquivo `.bc` indicado no comando.

Os comandos retornam código `0` em caso de sucesso e código diferente de zero em caso de falha. Usar `python -B` no lugar de `python` evita a criação de arquivos de cache do Python.


Exemplo simplificado da estrutura da AST, sem as anotações de tipos e símbolos:

```
Programa
├── Declaracao(x)
├── Atribuicao(x)
│   └── Binaria(+)
│       ├── Inteiro(2)
│       └── Binaria(/)
│           ├── Inteiro(3)
│           └── Inteiro(1)
└── Saida
    └── Variavel(x)
```

A AST é organizada a partir da raiz, de cima para baixo. O nó **Programa** reúne os comandos na mesma ordem em que aparecem no código: `declaração`, `atribuição` e `saída`.

Exemplo didático correspondente à AST acima (diferente do arquivo padrão atual). Este programa imprime `5`:

```sh
int x;
x = 2 + 3 / 1;
print(x);
```

- **Declaração:** ``int x;``
- **Atribuição:** ``x = 2 + 3 / 1;``
- **Saída:** ``print(x);``




## Interações entre o lexer e o Parser

O lexer transforma o texto em tokens. O Parser recebe esses tokens, verifica se estão na ordem esperada e, se estiverem, constrói a AST - Árvore Sintática Abstrata.

O parser reconhece declarações `int` e `bool`, atribuições, expressões, `print`, blocos, `if/else`, `while` e a extensão `for`. A verificação de nomes, escopos e tipos é feita depois, pelo analisador semântico. `if`, `else`, `while` e `for` exigem corpo entre chaves.

| Entrada | O que o lexer faz | O que o Parser faz |
| --- | --- | --- |
| `int x;` | Emite `KW_INT`, `IDENT`, `SEMICOLON` e `EOF`. | Reconhece uma declaração e cria `Declaracao(x)`. |
| `x = 2 + 3 * 4;` | Emite os tokens do identificador, da atribuição, dos números e dos operadores. | Reconhece uma atribuição e monta a expressão com `+` na raiz e `*` à direita, respeitando a precedência. |
| `print((2 + 3) * 4);` | Emite os tokens de `print`, parênteses, números e operadores. | Reconhece a saída e monta a expressão com `*` na raiz e `+` à esquerda, respeitando os parênteses. |
| `x = 6 / 2; // divisão` | Emite `SLASH` para `/` e ignora o comentário iniciado por `//`. | Reconhece a atribuição e cria um nó binário para a divisão. |
| `print(y);` | Emite tokens para `print`, parênteses e o identificador `y`. | Aceita a estrutura sintática. Não verifica se `y` foi declarada. |
| `print(2 + );` | Emite tokens válidos, incluindo `RPAREN` depois do `+`. | Gera erro sintático porque esperava um inteiro, booleano, identificador ou `(` após o operador.|
| `if (x) { print(x); }` | Reconhece `if`, os parênteses e as chaves como tokens. | Constrói o nó `Se` e seu bloco. O semântico verifica depois se `x` está declarado e tem tipo `bool`. |
| `bool ativo; ativo = true;` | Emite `KW_BOOL`, identificadores, atribuição e `BOOL_LITERAL`. | Constrói a declaração e a atribuição. |

Quando houver um erro, por exemplo em `print(2 + );`, será exibida a mensagem: `Erro sintático: Linha 1, coluna 11: esperado inteiro, booleano, identificador ou "(", encontrado RPAREN (')').`



## Categorias léxicas reconhecidas pelo lexer principal

| Classe | O que reconhece | Exemplos aceitos | Tratamento pelo Lexer |
| --- | --- | --- | --- |
| `KEYWORD_CORE` | Palavras reservadas de tipos e saída | `int`, `bool`, `print` | Emitir `KW_INT`, `KW_BOOL` ou `KW_PRINT` |
| `IDENT_BASE` | Palavras que seguem o padrão de identificadores: começam com letra ASCII ou `_`, seguidas de letras ASCII, dígitos ou `_` | `valor`, `_contador`, `total2` | Verifica se a palavra é reservada. Caso contrário, emitir `IDENT` |
| `INT_LITERAL` | Sequências de um ou mais dígitos de `0` a `9`, com zeros à esquerda permitidos | `0`, `007`, `123` | Emitir `INT_LITERAL` |
| `ASSIGN` | Operador de atribuição | `=` | Emitir `ASSIGN` |
| `ARITH_OP` | Operadores aritméticos | `+`, `-`, `*`, `/` | Emitir `PLUS`, `MINUS`, `STAR` ou `SLASH` |
| `DELIMITER_CORE` | Delimitadores do núcleo | `(`, `)`, `;` | Emitir `LPAREN`, `RPAREN` ou `SEMICOLON` |
| `LINE_COMMENT` | Comentários iniciados por `//`, encerrados antes de CR (`\r`) ou NL (`\n`) | `//`, `// comentário` | Reconhecer e ignorar |
| `WHITESPACE` | Uma ou mais ocorrências de espaço, tabulação ou quebra de linha | `" "`, `"\t"`, `"\r\n"` | Reconhecer e ignorar |
| `KEYWORD_EXT` | Palavras reservadas de controle | `if`, `else`, `while`, `for` | Emitir o token da palavra reservada |
| `BOOL_LITERAL` | Literais booleanos | `true`, `false` | Emitir `BOOL_LITERAL` |
| `AND` / `OR` | Operadores lógicos | `AND`, `OR` | Emitir `AND` ou `OR` |
| `REL_OP` | Operadores relacionais | `<`, `<=`, `>`, `>=`, `==`, `!=` | Emitir o token do operador relacional |
| `BLOCK_DELIMITER` | Delimitadores de bloco | `{`, `}` | Emitir `LBRACE` ou `RBRACE` |

Linha e coluna começam em 1. CRLF conta como uma quebra de linha, e TAB avança uma coluna. A varredura continua após caracteres inválidos para coletar os diagnósticos.

## RI, bytecode e VM

A RI é uma lista de dicionários com `op`, `origem` e os operandos da instrução. Símbolos e temporários usam identidades distintas. A geração preserva a ordem dos operandos, os escopos e o fluxo de controle.

O bytecode é salvo em JSON UTF-8, com estes campos:

| Campo | Conteúdo |
| --- | --- |
| `versao` | Versão do formato, atualmente `1`. |
| `instrucoes` | Lista de dicionários com `op` e argumentos. |
| `tipos_memoria` | Lista de tipos `int`/`bool`, uma entrada por endereço. |
| `mapa_origem` | Lista paralela às instruções, com `linha` e `coluna`, ou `null`. |

`PUSH_INT` e `PUSH_BOOL` recebem `valor`; `LOAD` e `STORE` recebem `endereco`; `JMP` e `JMP_FALSE` recebem `destino`. Endereços e destinos são índices inteiros a partir de zero. Rótulos simbólicos são resolvidos antes da serialização. O bytecode termina com `HALT`, inclusive para programa vazio.

A VM inicia cada execução com estado novo. Inteiros e booleanos são distintos, `AND` e `OR` avaliam ambos os operandos e a divisão inteira trunca em direção a zero. Operadores unários, inicializadores nas declarações e comparações encadeadas não fazem parte da gramática. `for` aceita atribuições na inicialização e atualização; as variáveis devem estar declaradas.



## Documentação das classes
### Identificadores
- [Documentação](https://github.com/PaolaBiscaro/MiniLang/blob/main/documentation/identificadores.md)
- [Código](https://github.com/PaolaBiscaro/MiniLang/blob/main/reconhecedores/identifiers.py)

### Comentários
- [Documentação](https://github.com/PaolaBiscaro/MiniLang/blob/main/documentation/comentarios.md)
- [Código](https://github.com/PaolaBiscaro/MiniLang/blob/main/reconhecedores/line_comment.py)

### Comparações
- [Documentação](https://github.com/PaolaBiscaro/MiniLang/blob/main/documentation/comparacoes.md)
- [Código](https://github.com/PaolaBiscaro/MiniLang/blob/main/reconhecedores/comparison.py)

### Delimitadores
- [Documentação](https://github.com/PaolaBiscaro/MiniLang/blob/main/documentation/delimitadores.md)
- [Código](https://github.com/PaolaBiscaro/MiniLang/blob/main/reconhecedores/delimiter.py)

### Espaços em branco
- [Documentação](https://github.com/PaolaBiscaro/MiniLang/blob/main/documentation/espacoBranco.md)
- [Código](https://github.com/PaolaBiscaro/MiniLang/blob/main/reconhecedores/whitespace.py)

### Literias inteiros
- [Documentação](https://github.com/PaolaBiscaro/MiniLang/blob/main/documentation/literais_inteiros.md)
- [Código](https://github.com/PaolaBiscaro/MiniLang/blob/main/reconhecedores/intLiteral.py)

### Operador de atribuição
- [Documentação](https://github.com/PaolaBiscaro/MiniLang/blob/main/documentation/operadorAtribuicao.md)
- [Código](https://github.com/PaolaBiscaro/MiniLang/blob/main/reconhecedores/rAssign.py)

### Operadores aritméticos
- [Documentação](https://github.com/PaolaBiscaro/MiniLang/blob/main/documentation/operadoresAritmeticos.md)
- [Código](https://github.com/PaolaBiscaro/MiniLang/blob/main/reconhecedores/rArith.py)



## Execução dos testes

### Teste dos Reconhecedores léxicos

Na pasta do projeto, execute:

```sh
python tests\testesReconhecedores.py
```

O programa mantém a exibição dos resultados e compara automaticamente casos válidos e inválidos com respostas esperadas explícitas, incluindo o reconhecedor de booleanos. Retorna código `1` se houver falhas e `0` se todos os casos passarem.

As oito listas ficam em `testesReconhecedores.py`, uma por linha, e incluem palavras
válidas, inválidas, fronteiras e entradas das interações. A função `verificar_resultados` contém os casos com comparação automática.

Os módulos da pasta `reconhecedores` são exercícios independentes e não são chamados pelo lexer principal. Alguns preservam nomes antigos de tokens, como `LCHAVE` e `LESS_THAN`; os testes desses módulos verificam esse contrato original. O parser recebe os tokens produzidos por `minilang/lexer.py`.

O reconhecimento com `fullmatch` verifica a entrada inteira como um único
lexema. Assim, `-10` é recusado como um único inteiro e `()` como um único
delimitador. As funções não separam frases em tokens. 


### Testes do Parser

Na pasta do projeto, execute:

```sh
python tests\testesParser.py
```

O arquivo contém oito testes automatizados. Eles verificam se o Parser reconhece declarações, atribuições e comandos print, se monta corretamente a AST - Árvore Sintática Abstrata de expressões com precedência, parênteses e associação à esquerda, se aceita sequências de comandos e programas vazios e se gera diagnósticos para entradas sintaticamente inválidas.

Para esses testes, o código-fonte passa primeiro pelo lexer, que produz os tokens recebidos pelo Parser.

O programa exibe [OK] para cada teste aprovado e [FALHOU] quando uma verificação não corresponde ao resultado esperado. Ao final, mostra a quantidade de testes aprovados. Os testes não executam as expressões nem verificam se as variáveis foram declaradas.

### Testes de integração

```sh
python tests/testesIntegracao.py
```

A suíte possui 106 casos: execução completa, operadores, escopos, sombreamento, inicialização, `if/else`, `while`, `for`, CRLF/TAB, posições de origem e erros léxicos, sintáticos, semânticos e da VM. Os diagnósticos conferem posições e causas esperadas; os semânticos conferem também a categoria de cada erro. A suíte verifica compilação sem execução, leitura independente do bytecode, bloqueio da VM após erros léxicos, sintáticos e semânticos com um artefato antigo disponível, execução de uma nova compilação válida e listagem de tokens em `stderr`. Inclui também 31 fontes da pasta `arquivo-txt`, comparando saída, fase, diagnósticos e presença de bytecode com os resultados esperados de `casos_teste.json`. Retorna código `1` se algum caso falhar.

Para executar todas as suítes, use os quatro comandos reunidos na seção **Comandos atualizados para todas as suítes**, incluindo o teste semântico. Nenhuma depende de pacotes externos.


## Complemento: testes do analisador semântico

O arquivo `tests/testesSemantic.py` contém 23 testes, com casos adicionais por operador. Ele usa `unittest`, da biblioteca padrão do Python. Cada entrada passa pelo lexer e pelo parser antes da análise semântica; esses testes não geram bytecode nem executam a VM.

Na pasta principal do projeto, execute:

```sh
python -B tests/testesSemantic.py
```

Os testes verificam:

- Declarações, atribuições, usos de variáveis e tipos das expressões.
- Operadores aritméticos, relacionais, de igualdade e lógicos, com operandos válidos e inválidos.
- Uso antes da declaração, nomes ausentes e redeclaração no mesmo escopo.
- Preservação do símbolo original depois de uma redeclaração inválida.
- Sombreamento, busca no escopo mais próximo e isolamento entre blocos irmãos.
- Condições booleanas de `if`, `while` e da extensão `for`.
- Análise dos dois ramos de `if/else` e do corpo de `while`, mesmo quando a condição é `false`.
- Categoria, linha, coluna e causa dos diagnósticos, incluindo entradas com CRLF e TAB.
- Erros independentes, propagação de `ERRO` sem mensagens em cascata e isolamento entre análises.

Uma divisão por zero é aceita pela análise semântica quando os operandos são inteiros. A falha pertence à execução na VM; o arquivo de testes também verifica essa distinção.

O resultado esperado termina com `Ran 23 tests` e `OK`. Em caso de falha, o teste informa a verificação que não foi atendida e o processo retorna um código diferente de zero.

### Comandos atualizados para todas as suítes

Com a inclusão do teste semântico, são quatro comandos:

```sh
python -B tests/testesReconhecedores.py
python -B tests/testesParser.py
python -B tests/testesSemantic.py
python -B tests/testesIntegracao.py
```

O parâmetro `-B` evita a criação de arquivos de cache Python. Os testes de integração que precisam salvar arquivos usam uma pasta temporária.

## Arquivos MiniLang de teste

A pasta `arquivo-txt` contém 31 fontes adicionais, além do programa padrão. Os resultados esperados estão em [casos_teste.json](arquivo-txt/casos_teste.json): `fase` indica sucesso ou a etapa do erro, `saida` lista os valores de cada linha de stdout e `diagnosticos` registra as mensagens ou os trechos esperados com posição e causa.

Para executar todos esses arquivos e os demais casos de integração:

```sh
python -B tests/testesIntegracao.py
```

O resultado esperado é `106/106 testes aprovados`. A suíte grava os bytecodes em pastas temporárias, sem modificar os fontes nem o bytecode padrão. Erros de compilação devem retornar código 1 sem gerar bytecode. Erros de execução também retornam 1, mas ocorrem depois da compilação e da geração do bytecode. Casos válidos retornam 0.

Os valores abaixo representam linhas separadas da saída. O JSON registra as saídas e os diagnósticos de cada caso em detalhe.

| Arquivo | Resultado esperado | O que verifica |
| --- | --- | --- |
| [parser_semantic.txt](arquivo-txt/parser_semantic.txt) | `14`, `true`, `0`, `1`, `14` | Precedência, tipos, sombreamento e while |
| [valido_operadores.txt](arquivo-txt/valido_operadores.txt) | 18 linhas, detalhadas no JSON | Todos os operadores e suas precedências |
| [valido_sombreamento.txt](arquivo-txt/valido_sombreamento.txt) | `7`, `true`, `7` | Uso externo antes da declaração local e restauração ao sair |
| [valido_reinicializacao.txt](arquivo-txt/valido_reinicializacao.txt) | `1`, `1` | Declaração local reinicializada a cada iteração |
| [valido_lacos_aninhados.txt](arquivo-txt/valido_lacos_aninhados.txt) | `0`, `1`, `2`, `3` | Laços while aninhados com variáveis locais |
| [valido_condicionais.txt](arquivo-txt/valido_condicionais.txt) | `1`, `2`, `3` | Ambos os ramos de if/else e laços com zero e uma iteração |
| [valido_prefixos_reservados.txt](arquivo-txt/valido_prefixos_reservados.txt) | `6` | Prefixos reservados e declaração depois de comando |
| [valido_ramo_nao_executado.txt](arquivo-txt/valido_ramo_nao_executado.txt) | Sem saída | Divisão por zero em ramo que não é executado |
| [fronteira_vazio.txt](arquivo-txt/fronteira_vazio.txt) | Sem saída | Arquivo realmente vazio, com zero bytes |
| [fronteira_comentario.txt](arquivo-txt/fronteira_comentario.txt) | Sem saída | Somente comentário com acentos, sem quebra final |
| [fronteira_blocos_vazios.txt](arquivo-txt/fronteira_blocos_vazios.txt) | Sem saída | Blocos vazios, inclusive aninhados |
| [fronteira_crlf_tab.txt](arquivo-txt/fronteira_crlf_tab.txt) | `7`, `false`, `0` | CRLF e TAB reais, zeros à esquerda e valores padrão |
| [fronteira_int32.txt](arquivo-txt/fronteira_int32.txt) | `2147483647`, `-2147483648`, `-715827882` | Limites de inteiros de 32 bits sem overflow |
| [erro_lexico_caracteres.txt](arquivo-txt/erro_lexico_caracteres.txt) | Erro léxico | Caracteres inválidos com continuação da varredura |
| [erro_sintatico_expressao.txt](arquivo-txt/erro_sintatico_expressao.txt) | Erro sintático | Expressão incompleta |
| [erro_sintatico_sem_chaves.txt](arquivo-txt/erro_sintatico_sem_chaves.txt) | Erro sintático | If sem bloco obrigatório |
| [erro_sintatico_inicializador.txt](arquivo-txt/erro_sintatico_inicializador.txt) | Erro sintático | Declaração com inicializador não permitido |
| [erro_sintatico_unario.txt](arquivo-txt/erro_sintatico_unario.txt) | Erro sintático | Operador unário não permitido |
| [erro_sintatico_comparacao.txt](arquivo-txt/erro_sintatico_comparacao.txt) | Erro sintático | Comparação de ordem encadeada |
| [erro_sintatico_igualdade.txt](arquivo-txt/erro_sintatico_igualdade.txt) | Erro sintático | Igualdade repetida no mesmo nível |
| [erro_semantico_nome.txt](arquivo-txt/erro_semantico_nome.txt) | Erro semântico | Nome não declarado |
| [erro_semantico_redeclaracao.txt](arquivo-txt/erro_semantico_redeclaracao.txt) | Erro semântico | Redeclaração no mesmo escopo |
| [erro_semantico_atribuicao.txt](arquivo-txt/erro_semantico_atribuicao.txt) | Erro semântico | Atribuição de bool a int |
| [erro_semantico_igualdade.txt](arquivo-txt/erro_semantico_igualdade.txt) | Erro semântico | Igualdade entre tipos diferentes |
| [erro_semantico_condicao.txt](arquivo-txt/erro_semantico_condicao.txt) | Erro semântico | Condição int em vez de bool |
| [erro_semantico_ramo_falso.txt](arquivo-txt/erro_semantico_ramo_falso.txt) | Erro semântico | Erro de nome em ramo não executado |
| [erro_semantico_independentes.txt](arquivo-txt/erro_semantico_independentes.txt) | Erro semântico | Destino e operando ausentes, sem erros em cascata |
| [erro_semantico_escopo.txt](arquivo-txt/erro_semantico_escopo.txt) | Erro semântico | Variável de um bloco não visível no bloco seguinte |
| [erro_execucao_divisao.txt](arquivo-txt/erro_execucao_divisao.txt) | Erro de execução | Divisão por zero |
| [erro_execucao_and.txt](arquivo-txt/erro_execucao_and.txt) | Erro de execução | AND avalia ambos os operandos |
| [erro_execucao_or.txt](arquivo-txt/erro_execucao_or.txt) | Erro de execução | OR avalia ambos os operandos |

O arquivo `fronteira_vazio.txt` tem zero bytes. `fronteira_comentario.txt` termina sem quebra de linha, e `fronteira_crlf_tab.txt` contém caracteres CRLF e TAB reais. Esses detalhes fazem parte dos casos de fronteira.

## Novo exemplo para o parser e o semântico

O exemplo abaixo já está salvo em [arquivo-txt/parser_semantic.txt](arquivo-txt/parser_semantic.txt) e faz parte dos testes de integração.

```text
int total;
bool ativo;
total = 2 + 3 * 4;
ativo = total == 14;
print(total);

if (ativo) {
    bool total;
    total = true;
    print(total);
} else {
    print(false);
}

int i;
while (i < 2) {
    print(i);
    i = i + 1;
}
print(total);
```

Execute a partir da pasta principal:

```sh
python -B main.py arquivo-txt/parser_semantic.txt
```

Esse comando percorre todas as etapas, salva `arquivo-txt/parser_semantic.bc` e executa o bytecode. As tabelas de símbolos, a AST anotada, a RI e o bytecode aparecem em `stderr`; a saída normal aparece em `stdout`.

Saída esperada:

```text
14
true
0
1
14
```

| Etapa | O que observar neste exemplo |
| --- | --- |
| Parser | A multiplicação fica dentro do lado direito da soma, respeitando a precedência. A AST contém declarações, atribuições, saídas, blocos, `Se` e `Enquanto`. |
| Semântico | `ativo` recebe o resultado booleano da comparação. O `total` do bloco é um símbolo `bool` diferente do `total` global `int`. Depois do bloco, o último `print` volta a usar o símbolo global. Não deve haver diagnóstico semântico. |
| Execução | O `total` global continua valendo `14`; o local imprime `true`. A declaração de `i` inicializa o valor em zero, e o laço imprime `0` e `1`. |

### Variações para conferir erros

Faça apenas uma alteração por vez em uma cópia do exemplo válido:

| Alteração | Fase que deve rejeitar | Resultado esperado |
| --- | --- | --- |
| Trocar `total = 2 + 3 * 4;` por `total = 2 + ;` | Sintática | O parser encontra `;` onde deveria existir uma expressão e informa a posição. |
| Trocar `if (ativo) {` por `if (1) {` | Semântica | A condição do `if` exige `bool`, mas recebeu `int`. |
| Trocar `ativo = total == 14;` por `ativo = total;` | Semântica | A atribuição exige `bool`, mas a expressão tem tipo `int`. |
| Trocar o último `print(total);` por `print(desconhecida);` | Semântica | O identificador `desconhecida` não foi declarado. |
| Trocar `bool total;` dentro do bloco por `int total;` | Semântica | A atribuição local `total = true;` passa a ter tipos incompatíveis. |

Nas variações semânticas, o parser deve aceitar a estrutura antes de o semântico apontar o problema. Em qualquer erro de compilação, a execução integrada deve parar sem executar a VM, mesmo que exista bytecode de uma compilação anterior.

## Pendências para a entrega

Esta lista registra o que ainda precisa ser concluído. Os exemplos escritos neste README não substituem a entrega dos arquivos de teste separados.

### Prioridade alta: entregáveis obrigatórios

- [ ] Registrar as contribuições individuais dos integrantes, indicando quais partes cada pessoa desenvolveu, revisou ou testou.
- [ ] Detalhar o reaproveitamento das atividades anteriores: quais arquivos foram mantidos, quais foram estendidos e quais etapas foram implementadas para o trabalho final.
- [ ] Escrever a retrospectiva do desenvolvimento, com decisões, dificuldades encontradas e possíveis melhorias.
- [x] Adicionar 31 arquivos MiniLang válidos, inválidos e de fronteira em `arquivo-txt`, com resultados esperados em `casos_teste.json` e execução automática na suíte de integração.
- [x] Disponibilizar a listagem de tokens no fluxo de inspeção. `main.py` imprime categoria, lexema, linha e coluna em `stderr`, incluindo `EOF`.
- [x] Salvar evidências de uma mesma compilação válida em `arquivo-txt/evidencias_programa.txt`, identificando o fonte e o bytecode correspondentes e registrando tokens, AST, símbolos, tipos, RI e saída da VM.

### Prioridade média: testes e documentação

- [x] Complementar os diagnósticos na integração com posições e causas esperadas e categorias semânticas, além de verificar bloqueio de bytecode antigo nas três fases e execução da compilação atual.
- [x] Corrigir a documentação dos reconhecedores de delimitadores, espaços em branco e comentários, alinhando os exemplos e retornos ao comportamento das funções.
- [x] Atualizar a seção **Executando o projeto** com o fluxo de bytecode e VM e a saída correta do exemplo padrão: `15`.

### Estado verificado e ambiente

A revisão e os testes foram executados em Windows com Python 3.12.14, usando apenas a biblioteca padrão. Esse é o ambiente validado, não uma declaração de versão mínima suportada.

O compilador, a RI estruturada, o bytecode serializado e a VM independente já estão implementados. O bytecode de exemplo está em `arquivo-txt/programa.bc`, e as evidências da compilação correspondente estão em `arquivo-txt/evidencias_programa.txt`.

O projeto mantém `for` como palavra reservada da extensão de laço: ele não pode ser usado como nome de variável. A gramática obrigatória do trabalho usa `while`; a extensão `for` deve ser apresentada como funcionalidade adicional.



## Entrega anterior — Analisador Sintatico

- Branch: [repeticao-condicao](https://github.com/PaolaBiscaro/MiniLang/tree/repeticao-condicao)
- Commit da entrega: [ff3570a](https://github.com/PaolaBiscaro/MiniLang/commit/ff3570ae3a5318ac5d4ab436bceac3f7414c099b)
