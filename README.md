# tontoc

*Front-end* de compilador para a linguagem **TONTO** (*Textual Ontology Language*), integrando **analisador léxico**, **analisador sintático ascendente (LALR(1))** e **analisador semântico**. Desenvolvido em **Python 3.12+** utilizando a biblioteca **PLY** (*Python Lex-Yacc*).

Projeto desenvolvido para a disciplina de **Compiladores** do Departamento de Computação do Centro de Ciências Exatas e Naturais (CCEN) da **Universidade Federal Rural do Semi-Árido (UFERSA)**, sob orientação do **Prof. Dr. Patrício de Alencar Silva**.

---

## Sumário

- [Visão Geral](#visão-geral)
- [Vídeo de Apresentação](#vídeo-de-apresentação)
- [Arquitetura do Compilador](#arquitetura-do-compilador)
  - [Pipeline de Processamento](#pipeline-de-processamento)
  - [Separação de Responsabilidades](#separação-de-responsabilidades)
  - [Análise Semântica e Integridade Ontológica](#análise-semântica-e-integridade-ontológica)
  - [Decisões de Projeto](#decisões-de-projeto)
    - [1. Recuperação de Erros e Sincronização Sintática](#1-recuperação-de-erros-e-sincronização-sintática)
    - [2. Validação de Identificadores na Camada Semântica](#2-validação-de-identificadores-na-camada-semântica)
- [Estrutura do Repositório](#estrutura-do-repositório)
- [Como Executar](#como-executar)
- [Saídas e Relatórios Gerados](#saídas-e-relatórios-gerados)
  - [1. Tabela de Síntese Sintática](#1-tabela-de-síntese-sintática)
  - [2. Detalhamento dos Construtos (Quantos e Quais)](#2-detalhamento-dos-construtos-quantos-e-quais)
  - [3. Relatório de Erros e Sugestões Contextualizadas](#3-relatório-de-erros-e-sugestões-contextualizadas)

---

## Visão Geral

O **`tontoc`** é um *front-end* modular para a linguagem TONTO (*Textual Ontology Language*), a variante declarativa e textual da especificação ontológica OntoUML.

Nesta segunda etapa do projeto (**Trabalho 2**), o compilador foi expandido da camada puramente léxica para um pipeline completo de análise sintática e semântica:

1. **Análise Léxica (*Lexer*)**: Conversão do fluxo de caracteres em tokens tipados com preservação de coordenadas (linha, coluna e deslocamento dimensional).
2. **Análise Sintática (*Parser*)**: Implementação de analisador sintático ascendente LALR(1) via `ply.yacc` (compatível com a especificação Yacc/Bison), validando regras de escopo, ordem de declarações e construindo a Árvore de Sintaxe Abstrata (AST).
3. **Análise Semântica (*Semantics*)**: Tabela de símbolos multiescopo com suporte a pacotes (*namespaces*), resolução e tipagem de atributos, verificação de herança cíclica, integridade de generalizações (*gensets*) e checagem de tipos nativos e customizados.
4. **Relatórios e Diagnóstico**: Geração automática da **Tabela de Síntese** dos construtos identificados (*quantos e quais*) e **Relatório de Erros com Sugestões** no padrão de compiladores modernos (Rust/Clang).

---

## Vídeo de Apresentação

Demonstração prática e explicação detalhada da implementação do analisador sintático-semântico:

🎥 **[Assistir ao Vídeo de Apresentação](https://fhf9m7hwgjvfn4py.public.blob.vercel-storage.com/video-apresentacao-02.mp4)**

---

## Arquitetura do Compilador

O projeto foi estruturado seguindo rigorosamente a separação de responsabilidades em camadas desacopladas. O fluxo é orquestrado pela classe `CompilerFrontend`, que encadeia a leitura, tokenização, geração da AST, validação semântica e emissão de relatórios.

### Pipeline de Processamento

```text
  [ Arquivo .tonto ou Diretório ]
                │
                ▼
      ┌──────────────────┐
      │  Source Reader   │  Leitura resiliente com decodificação UTF-8 e busca recursiva
      └─────────┬────────┘
                │ SourceFile (conteúdo textual, índice de linhas e coordenadas)
                ▼
      ┌──────────────────┐
      │  LexerAnalyzer   │  PLY Lex: Expressões regulares, palavras-chave e tokens
      └─────────┬────────┘
                │ TokenStream + Coleção de Erros Léxicos
                ▼
      ┌──────────────────┐
      │  ParserAnalyzer  │  PLY Yacc: Gramática LALR(1) ascendente, AST e recuperação por p_error
      └─────────┬────────┘
                │ Nós da AST (PackageDecl, ClassDecl, DatatypeDecl, GensetDecl, ...)
                ▼
      ┌──────────────────┐
      │ SemanticAnalyzer │  Tabela de símbolos, escopos por pacote, tipos e validações
      └─────────┬────────┘
                │ Nós validados + Coleção Unificada de Diagnósticos
                ▼
      ┌──────────────────┐
      │     Reporter     │  Consolidação da Síntese Sintática, Quantos/Quais e Diagnósticos
      └─────────┬────────┘
                │ Relatório textual formatado (ANSI / Texto puro com NO_COLOR)
                ▼
      ┌──────────────────┐
      │    CLI / Web     │  Emissão na saída padrão do terminal ou WebAssembly
      └──────────────────┘
```

### Separação de Responsabilidades

O pacote `src/tontoc` é subdividido nos seguintes módulos:

- **`tontoc.reader`**:
  - `SourceFile`: Encapsula o código-fonte, mapeia coordenadas dimensionais (linha e coluna) a partir de deslocamentos absolutos e extrai contextos de texto para relatórios diagnósticos.
  - `read_source`, `read_file`, `read_directory`: Carregam arquivos individuais ou percorrem diretórios recursivamente (`*.tonto`), viabilizando a análise unificada de modelos ontológicos distribuídos em múltiplos arquivos.

- **`tontoc.lexer`**:
  - `LexerRules`: Tabela declarativa de tokens, palavras-chave de estereótipos ontológicos (`kind`, `subkind`, `role`, `phase`, etc.), tipos de dados nativos, operadores de agregação (`<>--`, `--<>`, `--`), delimitadores e comentários (`//` e `/* ... */`).
  - `LexerAnalyzer`: Instancia o motor `ply.lex`, expõe o iterador `TokenStream` para consumo sob demanda pelo analisador sintático e gerencia o registro de caracteres ilegais e tokens malformados.
  - `LexerDiagnostic`: Diagnósticos léxicos especializados com recuperação via avanço de ponteiro.

- **`tontoc.parser`**:
  - `rules.ParserRules`: Define formalmente a gramática livre de contexto por meio de funções `p_*` decoradas com regras de produção em notação BNF, precedência de operadores e pontos de recuperação sintática (`error`).
  - `analyzer.ParserAnalyzer`: Orquestra o compilador LALR(1) do `ply.yacc`, gerencia tabelas de ação e executa o *parsing* com rastreamento posicional dimensional (`tracking=True`).
  - `ast`: Hierarquia de nós da Árvore de Sintaxe Abstrata (`PackageDecl`, `ClassDecl`, `DatatypeDecl`, `EnumDecl`, `GensetDecl`, `RelationDecl`, `InternalRelation`, `Attribute`, `Identifier`, etc.).
  - `recovery.ParserRecovery` & `diagnose.ParserDiagnostic`: Tratamento contextual de falhas sintáticas com sugestões direcionadas de correção.

- **`tontoc.semantics`**:
  - `symbols.SymbolTable` & `symbols.PackageScope`: Gerenciamento de símbolos em múltiplos escopos, garantindo isolamento entre pacotes e resolução de referências entre arquivos importados.
  - `analyzer.SemanticAnalyzer`: Motor de validação que aplica as regras de negócio ontológicas divididas em checagens por arquivo, por nó da AST e pós-processamento global.
  - `rules.*`: Regras semânticas especializadas para pacotes (`packages.py`), classes (`classes.py`), tipos de dados (`datatypes.py`), enums (`enums.py`), generalizações (`gensets.py`), relações (`relations.py`) e importações (`imports.py`).

- **`tontoc.reporter`**:
  - `ModelSummary`: Coleta e agrega as entidades da AST, categorizando classes por pacote de pertencimento, relações internas por classe hospedeira, relações externas, tipos derivados, generalizações e instâncias.
  - `Reporter`: Gera o relatório em duas visões complementares (Tabela de Síntese Quantitativa com detalhamento descritivo e Relatório de Erros Contextuais).

- **`tontoc.frontend`**:
  - `CompilerFrontend`: Ponto central de integração que executa o pipeline em sequência e unifica todos os diagnósticos ordenados por arquivo, linha e coluna.

- **`tontoc.cli` & `tontoc.args`**:
  - Interface de linha de comando com suporte a arquivos, diretórios e respeito à especificação [NO_COLOR](https://no-color.org).

---

### Análise Semântica e Integridade Ontológica

Após a construção da Árvore de Sintaxe Abstrata (AST), o analisador semântico valida a coerência lógica e as regras do modelo conceitual:

- **Escopos por Pacote**: Cada arquivo `.tonto` declara seu pacote correspondente. Classes, enums e tipos são registrados em uma tabela de símbolos multiescopo (`SymbolTable`), permitindo o isolamento entre pacotes e a resolução cruzada de dependências via declarações `import`.
- **Validação e Resolução de Tipos**: Todo tipo atribuído a atributos de classes ou `datatype` é verificado contra os seis tipos nativos da linguagem (`number`, `string`, `boolean`, `date`, `time`, `datetime`) e contra os tipos derivados ou enums legitimamente declarados no escopo.
- **Integridade na Hierarquia de Herança**: Proíbe auto-especialização (`Person specializes Person`), descarta declarações redundantes de superclasses e previne a formação de ciclos taxonômicos infinitos na cláusula `specializes`.
- **Coerência em Generalizações (`genset`)**: Detecta e bloqueia modificadores mutuamente contraditórios (como declarar simultaneamente `disjoint` e `overlapping`, ou `complete` e `incomplete`), além de impedir a repetição de subclasses no mesmo agrupamento e certificar a existência das classes envolvidas.
- **Validação de Relações**: Garante que o domínio e a imagem das relações (internas e externas) façam referência a classes existentes no escopo, prevenindo relações direcionadas a conceitos indefinidos.

---

### Decisões de Projeto

#### 1. Recuperação de Erros e Sincronização Sintática

Para garantir que a análise não seja interrompida no primeiro erro encontrado, foram implementados mecanismos de sincronização e diagnóstico:

- **Tokens de Sincronização (`error`)**: Pontos de recuperação no nível de declarações (`statement : ... | error`), permitindo descartar uma instrução malformada e prosseguir com a leitura da próxima declaração do pacote.
- **Isolamento de Blocos**: Recuperação em blocos internos de classes (`LBRACE error RBRACE`), tipos de dados e gensets, isolando falhas locais sem corromper o escopo do arquivo.
- **Precedência e Não-Associatividade**: Resolução determinística de ambiguidades sintáticas (como conflitos de deslocamento/redução em cardinalidades e operadores de relação) por meio da tabela `precedence` do PLY.
- **Inspeção Heurística no `p_error`**: Captura do token divergente e emissão de mensagens diagnósticas com localização precisa e sugestões objetivas de correção.

#### 2. Validação de Identificadores na Camada Semântica

Diferente do Trabalho 1 — no qual o analisador léxico categorizava tokens diretamente via expressões regulares distintas (`CLASS_ID`, `RELATION_ID`, `INSTANCE_ID`) —, no Trabalho 2 o *lexer* foi unificado para emitir o token canônico `ID`.

Essa organização estabelece a separação de papéis entre as etapas:
- **Desacoplamento Léxico**: O *lexer* opera de forma estritamente *stateless*, reconhecendo sequências alfanuméricas válidas sem atribuir significado conceitual antecipado.
- **Contexto Gramatical**: O *parser* determina a categoria da entidade pela sua posição na produção sintática (por exemplo, o identificador após `kind` corresponde a uma classe; após `datatype`, a um tipo de dado; e dentro de `enum { ... }`, a instâncias).
- **Validação Semântica de Nomenclatura**: Convenções de escrita (como classes iniciadas por maiúscula e sem dígitos numéricos) passam a ser verificadas na camada semântica (`ClassNameRule`), gerando diagnósticos contextuais objetivos e acomodando construtos como instâncias de `enum`.

---

## Estrutura do Repositório

```text
tontoc/
├── docs/
│   ├── trabalho-01.md                 # Especificação do Trabalho 1 (Analisador Léxico)
│   └── trabalho-02.md                 # Especificação do Trabalho 2 (Analisador Sintático-Semântico)
├── examples/
│   ├── valid/                         # Modelos sintaticamente válidos para teste
│   │   ├── 01_datatypes_and_classes.tonto
│   │   ├── 02_relations_and_stereotypes.tonto
│   │   └── 03_genset_and_instances.tonto
│   ├── invalid/                       # Casos de teste com violações sintáticas/léxicas
│   │   ├── 01_illegal_characters.tonto
│   │   ├── 02_invalid_identifiers.tonto
│   │   └── 03_invalid_datatypes.tonto
│   └── validation/                    # Conjunto oficial de ontologias em TONTO
│       ├── car-example/
│       ├── food-allergy-example/
│       ├── hospital-model/
│       ├── ontology-design-patterns-em-tonto/
│       ├── pizzaria-model/
│       └── tdah-example/
├── src/
│   └── tontoc/
│       ├── __init__.py                # Exportação da API pública do pacote
│       ├── args.py                    # Parser de argumentos CLI (--no-color, arquivos/diretórios)
│       ├── cli.py                     # Ponto de entrada da aplicação CLI
│       ├── colors.py                  # Formatação ANSI com suporte a NO_COLOR
│       ├── diagnose.py                # Modelo base unificado para emissão de diagnósticos
│       ├── frontend.py                # Pipeline integrado (CompilerFrontend)
│       ├── lib.py                     # Fachada pública da função analyze()
│       ├── reader.py                  # Leitor de arquivos e busca recursiva de diretórios
│       ├── reporter.py                # Gerador da Síntese Sintática e Detalhamento
│       ├── lexer/                     # Núcleo Léxico (PLY Lex)
│       │   ├── __init__.py
│       │   ├── analyzer.py            # Motor LexerAnalyzer e TokenStream
│       │   ├── diagnose.py            # Diagnósticos e erros léxicos
│       │   └── rules.py               # Tabela de tokens, expressões regulares e palavras-chave
│       ├── parser/                    # Núcleo Sintático (PLY Yacc - LALR(1))
│       │   ├── __init__.py
│       │   ├── analyzer.py            # Motor ParserAnalyzer e despacho LALR(1)
│       │   ├── ast.py                 # Definição dos nós da AST
│       │   ├── builder.py             # Construtores auxiliares para genset e relações
│       │   ├── diagnose.py            # Diagnósticos de erro sintático
│       │   ├── kinds.py               # Enumeração de tipos de falhas sintáticas
│       │   ├── recovery.py            # Mecanismos de recuperação e heurísticas de p_error
│       │   └── rules.py               # Regras BNF e precedência gramatical
│       └── semantics/                 # Núcleo Semântico
│           ├── __init__.py
│           ├── analyzer.py            # Motor SemanticAnalyzer
│           ├── constants.py           # Definição de tipos primitivos e estereótipos
│           ├── context.py             # Contexto de símbolos e gerenciamento de estado
│           ├── diagnose.py            # Diagnósticos semânticos (tipos, herança, escopo)
│           ├── kinds.py               # Enumeração de erros semânticos
│           ├── rule.py                # Classe base SemanticRule
│           ├── symbols.py             # Tabela de símbolos e escopos por pacote
│           └── rules/                 # Regras modulares de validação
│               ├── __init__.py
│               ├── classes.py         # Checagem de classes e herança
│               ├── datatypes.py       # Checagem de datatypes
│               ├── enums.py           # Checagem de enums
│               ├── gensets.py         # Checagem de generalizações
│               ├── imports.py         # Checagem de importações
│               ├── packages.py        # Checagem de escopo de pacotes
│               ├── references.py      # Resolução de referências de tipo
│               └── relations.py       # Checagem de domínio e contradomínio de relações
├── pyproject.toml                     # Metadados do projeto e dependências (PLY)
└── README.md
```

---

## Como Executar

Para avaliar o analisador sem a necessidade de instalar dependências ou clonar o projeto localmente:

🔗 **[https://tontoc-webrunner.vercel.app/](https://tontoc-webrunner.vercel.app/)**

A versão web executa o núcleo do compilador diretamente no navegador utilizando **WebAssembly (Pyodide)**. A interface disponibiliza editor de código com carregamento de exemplos pré-configurados, suporte a upload de arquivos `.tonto` e exibição instantânea da tabela de síntese e diagnósticos da análise sintática-semântica.

---

## Saídas e Relatórios Gerados

A saída do `tontoc` atende estritamente às duas visualizações exigidas no trabalho:

### 1. Tabela de Síntese Sintática
Apresenta o sumário quantitativo consolidado dos construtos presentes na ontologia inspecionada:

```text
--- Tabela de Síntese Sintática ---

Categoria                                  Quantidade
------------------------------------------------------
Pacotes declarados                         1         
Classes declaradas                         2         
Classes enumeradas (enum)                  1         
Declarações de tipos (datatype)            1         
Generalizações (genset)                    1         
Relações internas (em classes)             1         
Relações externas                          0         
Instâncias identificadas                   2         
Erros                                      0         
```

### 2. Detalhamento dos Construtos (Quantos e Quais)
Apresenta a lista qualificada discriminando o nome e as propriedades de cada estrutura encontrada:

```text
--- Detalhamento dos Construtos (Quantos e Quais) ---

• Pacotes e Classes:
  [Pacote] Empresa (2 classe(s)):
    - Funcionario [kind]
    - Departamento [kind]

• Declarações de Tipos (datatype):
  - datatype Endereco (2 atributo(s))
      rua: string
      numero: number

• Relações Internas (declaradas nas classes):
  - Na classe Funcionario: @componentOf [1] <>-- [1..*] Departamento

• Relações Externas:
  (nenhuma relação externa declarada)

• Generalizações (gensets):
  - genset Equipe: general=Departamento, specifics=(Funcionario)

• Classes Enumeradas (enum):
  - enum Status: {Ativo, Inativo}
```

### 3. Relatório de Erros e Sugestões Contextualizadas
Quando são detectadas inconsistências sintáticas ou semânticas, o compilador emite diagnósticos ricos indicando o arquivo, a linha, a coluna, o trecho sublinhado e uma sugestão corretiva prática:

```text
--- Lista de Erros e Sugestões ---

error: Tipo 'CargoInexistente' não definido no pacote
  --> empresa.tonto: Linha 4, Coluna 12
   |
 4 |     cargo: CargoInexistente
   |            ^^^^^^^^^^^^^^^^
   = Sugestão: Declare o tipo de dado, classe ou enum, ou importe o pacote correspondente (ex.: 'import OutroPacote').

error: Declaração de genset 'FaixasEtarias' incompleta: cláusula 'specializes' ausente
  --> pessoas.tonto: Linha 12, Coluna 8
    |
 12 | genset FaixasEtarias disjoint where Crianca, Adulto
    |        ^^^^^^^^^^^^^
    = Sugestão: Informe a superclasse após as subclasses (ex.: 'genset FaixasEtarias where A, B specializes NomeClasse').

error: Caractere ilegal '$'
  --> contrato.tonto: Linha 8, Coluna 5
   |
 8 |     $remuneracao : number
   |     ^
   = Sugestão: Remova o caractere '$' ou substitua-o por um caractere válido na especificação.
```
