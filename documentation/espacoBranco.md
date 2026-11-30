# Espaços em Branco

## WHITESPACE
### Classe e finalidade
Valida uma sequência formada somente por espaço, tabulação, CR ou NL. O reconhecedor independente retorna `True` para uma sequência válida e `False` para uma entrada inválida.

### Descrição informal
Exige pelo menos um caractere de espaço em branco e verifica a entrada inteira com `fullmatch`. A função não remove espaços de um texto. A string vazia e entradas com letras, números ou operadores são rejeitadas.

### Exemplos que são aceitos
Qualquer sequência não vazia composta exclusivamente pelos caracteres permitidos.
`" "`, `"\t"`, `"\r"`, `"\n"`, `" \t\r\n"`

### Definição matemática
B = {espaço, tab, CR, NL}
LWhitespace = B+

### Expressão regular formal
rEspaços = B+

### Conjuntos que são auxiliares
B = {ESP, TAB, CR, NL}

### Regex de Python
``` python
r'[ \t\r\n]+'
```

### Ação futura do lexer
No lexer principal, esses caracteres são consumidos sem emitir tokens, atualizando linha e coluna. TAB avança uma coluna e CRLF conta como uma única quebra de linha. O módulo independente apenas valida o lexema e não é chamado pelo lexer principal.

### Testes e interações

| Entrada | Esperado | Obtido | Categoria | Justificativa |
| :--- | :--- | :--- | :--- | :--- |
| `"int valor"` | `False` | `False` | Inválido | Contém letras; não é um lexema de whitespace. |
| `"\n"` | `True` | `True` | Fronteira | Contém somente uma quebra de linha. |
| `"\n \t"` | `True` | `True` | Comum | Todos os caracteres são espaços em branco permitidos. |
| `"\n var teste"` | `False` | `False` | Inválido | Contém palavras além dos espaços. |
| `" 1 + 1"` | `False` | `False` | Inválido | Contém números e um operador. |
| `""` | `False` | `False` | Fronteira | A sequência precisa ter pelo menos um caractere. |
| `"\r\n"` | `True` | `True` | Comum | CR e NL são caracteres permitidos. |

