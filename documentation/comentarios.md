# Comentários

## LINE_COMMENT
### Classe e finalidade
Valida um lexema completo de comentário de linha. O reconhecedor independente retorna `True` quando aceita a entrada e `None` quando a rejeita. Ele não remove comentários de um texto nem devolve o texto restante.

### Descrição informal
Começa com `//` e pode conter qualquer caractere, exceto CR (`\r`) e NL (`\n`). No lexer principal, o comentário termina antes da quebra de linha ou no fim da entrada. No reconhecedor independente, a entrada inteira precisa ser somente o lexema; incluir a quebra de linha faz o `fullmatch` rejeitá-la.

### Exemplos que são aceitos
`"//comentario"`, `"// // outro comentario"`, `"//"`, `"// comentário"`

### Definição matemática
LLineComment = // C* 

### Expressão regular formal
rComentário = // C*

### Conjuntos que são auxiliares
C = ΣFonte - {CR, NL}

### Regex de Python
``` python
r"//[^\r\n]*"
```

### Ação futura do lexer
No lexer principal, o comentário é consumido e descartado. A quebra de linha permanece para ser consumida pela varredura, que atualiza linha e coluna. O módulo independente usa `fullmatch` e não é chamado pelo lexer principal.

### Testes e interações

| Entrada | Esperado | Obtido | Categoria | Justificativa |
| :--- | :--- | :--- | :--- | :--- |
| `"//comentario"` | `True` | `True` | Comum | A entrada inteira é um comentário sem quebra de linha. |
| `"//"` | `True` | `True` | Fronteira | É o menor lexema de comentário válido. |
| `"// //"` | `True` | `True` | Comum | As barras seguintes fazem parte do comentário. |
| `"int valor; //comentario"` | `None` | `None` | Inválido | Existe código antes do comentário; a função não separa tokens. |
| `"//comentario\nint variavel"` | `None` | `None` | Inválido | A entrada inclui uma quebra de linha e código depois dela. |
| `"//\n"` | `None` | `None` | Fronteira | NL não pertence ao lexema do comentário. |
| `"//\r"` | `None` | `None` | Fronteira | CR não pertence ao lexema do comentário. |
