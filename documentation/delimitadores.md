# Delimitadores

## DELIMITER_CORE
### Classe e finalidade
Reconhece todo caractere que seja unicamente "(", ")", ";" 

### Descrição informal
Identifica um único caractere e retorna sua classificação. Entradas que não correspondem a um delimitador completo retornam `None`.

### Exemplos que são aceitos
"(", ")", ";"

### Definição matemática
LDelimiterCore =  {"(", ")", ";"}

### Expressão regular formal
rDelimitadores = "(" U ")" U ";"

### Regex de Python
``` python
r"[();]"
```

### Ação futura do lexer
Após identificar um delimitador, o lexer gera e envia o token correspondente (RPAREN, LPAREN ou SEMICOLON) para o parser e avança a leitura para o próximo caractere.

### Testes e interações

| Entrada |  Obtido | Categoria | Justificativa |
| :--- | :--- | :--- | :--- |
| ( | LPAREN | Fronteira | Menor palavra possivel para a classificação LPAREN|
| ) | RPAREN | Fronteira | Menor palavra possivel para a classificação RPAREN|
| ; | SEMICOLON | Fronteira | Menor palavra possivel para a classificação SEMICOLON |
| ;; | None | Não pertence | Contém dois delimitadores, não um único lexema. |
| () | None | Não pertence | Contém dois delimitadores, não um único lexema. |
| valor; | None | Não pertence | A entrada inteira não é um delimitador. |


## BLOCK_DELIMITER
### Classe e finalidade
Reconhece todo caractere que seja unicamente "{", "}"

### Descrição informal
Identifica um único caractere e retorna sua classificação. Entradas que não correspondem a um delimitador completo retornam `None`.

### Exemplos que são aceitos
"{", "}"

### Definição matemática
LBlockDelimiter =  {"{", "}"}

### Expressão regular formal
rDelimitadores = "{" U "}"

### Regex de Python
``` python
r"[{}]"
```

### Ação futura do lexer
Após identificar um delimitador, o lexer gera e envia o token correspondente (RCHAVE ou LCHAVE) para o parser e avança a leitura para o próximo caractere.

### Testes e interações

| Entrada |  Obtido | Categoria | Justificativa |
| :--- | :--- | :--- | :--- |
| { | LCHAVE | Fronteira | Menor palavra possivel para a classificação LCHAVE |
| } | RCHAVE | Fronteira | Menor palavra possivel para a classificação RCHAVE |
| {} | None | Não pertence | Contém dois delimitadores, não um único lexema. |
| function{} | None | Não pertence | A entrada inteira não é um delimitador. |
