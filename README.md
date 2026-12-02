# tontoc

*Front-end* de compilador para a linguagem **TONTO** (*Textual Ontology Language*), integrando **analisador léxico**, **analisador sintático ascendente (LALR(1))** e **analisador semântico**. Desenvolvido em **Python 3.12+** utilizando a biblioteca **PLY** (*Python Lex-Yacc*).

Projeto desenvolvido para a disciplina de **Compiladores** do Departamento de Computação do Centro de Ciências Exatas e Naturais (CCEN) da **Universidade Federal Rural do Semi-Árido (UFERSA)**, sob orientação do **Prof. Dr. Patrício de Alencar Silva**.

---

## Sumário

- [Visão Geral](#visão-geral)
- [Vídeo de Apresentação](#vídeo-de-apresentação)
- [Arquitetura do Compilador](#arquitetura-do-compilador)
  - [Pipeline de Processamento](#pipeline-de-processamento)
  - [Padrões de Projeto de Ontologias (ODPs)](#padrões-de-projeto-de-ontologias-odps)
  - [Decisões de Projeto](#decisões-de-projeto)
    - [1. Abstração Compartilhada para Padrões de `genset`](#1-abstração-compartilhada-para-padrões-de-genset)
    - [2. Validação de ODPs em Múltiplos Arquivos](#2-validação-de-odps-em-múltiplos-arquivos)
    - [3. Coerção Direta na AST](#3-coerção-direta-na-ast)
- [Estrutura do Repositório](#estrutura-do-repositório)
- [Como Executar](#como-executar)
- [Saídas e Relatórios Gerados](#saídas-e-relatórios-gerados)
  - [1. Análise Semântica de Padrões (ODPs)](#1-análise-semântica-de-padrões-odps)
  - [2. Lista de Avisos (Coerções e Sobrecarregamentos)](#2-lista-de-avisos-coerções-e-sobrecarregamentos)
  - [3. Lista de Erros e Sugestões](#3-lista-de-erros-e-sugestões)
- [Conjunto de Exemplos e Validação](#conjunto-de-exemplos-e-validação)

---

## Visão Geral

O **`tontoc`** é um *front-end* modular para a linguagem TONTO (*Textual Ontology Language*), a variante declarativa e textual da especificação ontológica OntoUML.

Partindo do pipeline léxico, sintático e de checagens semânticas base construído nas etapas anteriores, nesta terceira etapa do projeto (**Trabalho 3**) o analisador semântico foi expandido para validar **Padrões de Projeto de Ontologias (*Ontology Design Patterns*, ODPs)**, identificar padrões incompletos por **sobrecarregamento** e aplicar **coerção** para correção de erros. O fluxo completo compreende:

1. **Análise Léxica (*Lexer*)**: Conversão do fluxo de caracteres em tokens tipados com registro de posição (linha e coluna).
2. **Análise Sintática (*Parser*)**: Analisador sintático ascendente LALR(1) via `ply.yacc` (compatível com a especificação Yacc/Bison), validando a estrutura gramatical e construindo a Árvore de Sintaxe Abstrata (AST).
3. **Análise Semântica e Validação de ODPs (*Semantics*)**: Além das checagens semânticas base (escopos por pacote, resolução de tipos/referências e integridade taxonômica), realiza a validação dos seis padrões de projeto ontológicos (*Subkind*, *Role*, *Phase*, *Relator*, *Mode* e *RoleMixin*), com tratamento de erros por **coerção** e identificação de padrões incompletos por **sobrecarregamento**.
4. **Relatórios e Diagnóstico**: Geração automática do relatório de **Análise Semântica de Padrões (ODPs)**, separando padrões completos e incompletos (por sobrecarregamento), acompanhado da **Lista de Avisos (Coerções e Sobrecarregamentos)** e da **Lista de Erros e Sugestões**.

---

## Vídeo de Apresentação

Demonstração prática e explicação detalhada da implementação dos padrões de projeto de ontologias no analisador semântico:

🎥 **[Assistir ao Vídeo de Apresentação](https://fhf9m7hwgjvfn4py.public.blob.vercel-storage.com/video-apresentacao-03.mp4)**

---

## Arquitetura do Compilador

O projeto foi organizado em camadas independentes. O fluxo é coordenado pela classe `CompilerFrontend`, que encadeia a leitura, tokenização, geração da AST, validação semântica (incluindo ODPs, coerção e sobrecarregamento) e emissão de relatórios.

### Pipeline de Processamento

```text
  [ Arquivo .tonto ou Diretório ]
                │
                ▼
      ┌──────────────────┐
      │  Source Reader   │  Leitura de arquivos .tonto e busca em subdiretórios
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
      │ SemanticAnalyzer │  Tabela de símbolos, checagens base, validação de ODPs, coerção e sobrecarregamento
      └─────────┬────────┘
                │ Nós validados + Padrões (ODPs) + Avisos + Erros Unificados
                ▼
      ┌──────────────────┐
      │ PatternReporter  │  Relatório de ODPs (completos/incompletos), Avisos e Erros
      └─────────┬────────┘
                │ Relatório textual formatado (ANSI / Texto puro com NO_COLOR)
                ▼
      ┌──────────────────┐
      │    CLI / Web     │  Emissão na saída padrão do terminal ou WebAssembly
      └──────────────────┘
```

### Padrões de Projeto de Ontologias (ODPs)

Na etapa final da análise semântica, o `tontoc` valida os seis padrões de projeto ontológicos especificados para o Trabalho 3. A análise distingue três situações:

- **Padrão completo**: todos os elementos estruturais exigidos pelo padrão estão presentes (mesmo quando modificadores, heranças ou cardinalidades precisaram ser ajustados por **coerção**).
- **Coerção (`warning`)**: correção automática de desvios locais — como modificadores ausentes/proibidos em `genset`, cláusula `specializes` omitida ou cardinalidades fora da especificação — aplicando o ajuste diretamente na AST e emitindo um aviso com sugestão.
- **Padrão incompleto por sobrecarregamento (`warning` / `error`)**: identificação de uma estrutura parcial do padrão quando um elemento estrutural obrigatório foi omitido — sintetizando o nó correspondente com aviso (`warning`) quando aplicável (como um `genset` ausente ou uma relação `@material` ausente no relator), ou emitindo erro (`error`) quando não há síntese possível (como relações obrigatórias ausentes no modo).

| Padrão (ODP) | Regra | Estrutura Esperada | Coerções Aplicadas (`warning`) | Incompleto por Sobrecarregamento |
| :--- | :--- | :--- | :--- | :--- |
| **Subkind Pattern** | `SubkindPatternRule` | `kind` + 2 ou mais `subkind` + `genset` (`disjoint` obrigatório, `complete` opcional) | Adiciona `disjoint` ausente; infere `specializes` ausente nas subclasses | Sintetiza `genset` (`[disjoint]`) quando há 2 ou mais `subkind` especializando o `kind` sem `genset` |
| **Role Pattern** | `RolePatternRule` | `kind` + 2 ou mais `role` + `genset` (`disjoint` proibido, `complete` opcional) | Remove `disjoint` indevido; infere `specializes` ausente nas subclasses | Sintetiza `genset` quando há 2 ou mais `role` especializando o `kind` sem `genset` |
| **Phase Pattern** | `PhasePatternRule` | `kind` + 2 ou mais `phase` + `genset` (`disjoint` obrigatório, `complete` opcional) | Adiciona `disjoint` ausente; infere `specializes` ausente nas subclasses | Sintetiza `genset` (`[disjoint]`) quando há 2 ou mais `phase` especializando o `kind` sem `genset` |
| **RoleMixin Pattern** | `RoleMixinPatternRule` | `roleMixin` + 2 ou mais `role` herdando de `kind`s distintos + `genset` (`disjoint` e `complete` obrigatórios) | Adiciona `disjoint` e/ou `complete` ausentes; infere `specializes` ausente nas subclasses | Sintetiza `genset` (`[disjoint complete]`) quando há 2 ou mais `role` de `kind`s distintos especializando o `roleMixin` sem `genset` |
| **Relator Pattern** | `RelatorPatternRule` | `relator` + 2 ou mais `@mediation` (`[1..*] -- [1..*]`) + relação externa `@material` (`[1..*] -- [1..*]`) entre os papéis mediados | Coage cardinalidades inválidas ou ausentes em `@mediation` e `@material` para `[1..*] -- [1..*]` | Sintetiza relação externa `@material [1..*] -- [1..*]` entre os papéis mediados quando ausente |
| **Mode Pattern** | `ModePatternRule` | `mode` + `@characterization` (`[1..*] -- [1]`) + `@externalDependence` (`[1..*] -- [1]`) | Coage cardinalidades inválidas ou ausentes em `@characterization` e `@externalDependence` para `[1..*] -- [1]` | Marca o padrão como incompleto e emite `error` quando falta `@characterization`, `@externalDependence` ou ambas |

---

### Decisões de Projeto

#### 1. Abstração Compartilhada para Padrões de `genset`

*Subkind*, *Phase*, *Role* e *RoleMixin* compartilham o mesmo núcleo estrutural baseado em generalizações. Para evitar duplicação de lógica e inconsistências entre regras, toda a mecânica comum foi centralizada em `GensetPatternBase` (`rules/patterns/genset.py`):

- **Configuração declarativa (`GensetPatternSpec`)**: Cada padrão em `genset_patterns.py` declara seus estereótipos (`general_stereotype`, `specific_stereotype`), restrições de modificadores (`requires_disjoint`, `forbids_disjoint`, `requires_complete`) e o sufixo usado na síntese de `genset`.
- **Extensibilidade para validações específicas**: Além da configuração base, cada subclasse em `genset_patterns.py` estende `check_post` (e, no caso de `RoleMixinPatternRule`, o casamento e agrupamento de `genset`) para aplicar restrições ontológicas próprias, como exigência de ancestral `kind`, `phase` irmã e `kind`s distintos em `roleMixin`.
- **Uniformidade de diagnósticos e coerções**: Verificação de estereótipos, ajuste de modificadores, inferência de `specializes` ausente e detecção de `genset` faltante seguem exatamente o mesmo fluxo e formato de aviso em todos os quatro padrões.

#### 2. Validação de ODPs em Múltiplos Arquivos

Ontologias reais em TONTO frequentemente distribuem pacotes, classes e relações em arquivos separados ligados por `import`. Por isso, as regras de ODP executam na fase de pós-processamento global (`check_post`):

- **Escopo unificado (`FilePatternScope`)**: Após a validação individual de cada arquivo, `iter_file_scopes` resolve as declarações importadas, permitindo que um `genset` ou um `relator` enxergue classes e relações `@material` declaradas em outros pacotes do projeto.
- **Análise em duas passagens**: Primeiro são mapeados todos os padrões com `genset` explícito (registrando os `general` já cobertos em `covered_generals`); só na segunda passagem o compilador busca grupos sem `genset` para sintetizá-los, evitando falsos positivos quando a generalização está declarada em outro arquivo.

#### 3. Coerção Direta na AST

Tanto as coerções quanto a síntese de construtos por sobrecarregamento são aplicadas diretamente sobre a AST em memória, sem necessidade de manter uma árvore paralela:

- **Continuidade da análise**: Ajustes em modificadores de `genset`, inclusão de superclasses inferidas, normalização de cardinalidades (`coerce_cardinalities`) e inserção de nós sintetizados (`GensetDecl` e `RelationDecl`) geram avisos (`warning`) sem interromper o pipeline nem mascarar erros reais.
- **Rastreabilidade completa**: Cada intervenção fica registrada no `PatternFinding` correspondente (`coerced`/`coercions` e `overloaded`/`overloadings`), alimentando simultaneamente o resumo de ODPs e a lista detalhada de avisos.

---

## Estrutura do Repositório

```text
tontoc/
├── docs/
│   ├── trabalho-01.md                 # Especificação do Trabalho 1 (Analisador Léxico)
│   ├── trabalho-02.md                 # Especificação do Trabalho 2 (Analisador Sintático-Semântico)
│   └── trabalho-03.md                 # Especificação do Trabalho 3 (Analisador Semântico de ODPs)
├── examples/
│   ├── design-pattern/                # Exemplos dos 6 padrões de projeto ontológicos (ODPs)
│   ├── valid/                         # Modelos válidos para testes sintáticos e semânticos
│   ├── invalid/                       # Casos de teste com violações léxicas, sintáticas e semânticas
│   └── validation/                    # Conjunto oficial de ontologias em TONTO da disciplina
├── src/
│   └── tontoc/
│       ├── __init__.py                # Exportação da API pública do pacote
│       ├── __main__.py                # Ponto de entrada via `python -m tontoc`
│       ├── args.py                    # Parser de argumentos CLI (--no-color, arquivos/diretórios)
│       ├── cli.py                     # Ponto de entrada da aplicação CLI
│       ├── colors.py                  # Formatação ANSI com suporte a NO_COLOR
│       ├── diagnose.py                # Modelo base unificado para emissão de diagnósticos
│       ├── frontend.py                # Pipeline integrado (CompilerFrontend e CompilationResult)
│       ├── lib.py                     # Função pública analyze()
│       ├── pattern_reporter.py        # Gerador do relatório de ODPs, avisos e erros
│       ├── reader.py                  # Leitor de arquivos e busca recursiva de diretórios
│       ├── lexer/                     # Núcleo Léxico (PLY Lex)
│       │   ├── __init__.py
│       │   ├── analyzer.py            # Motor LexerAnalyzer e TokenStream
│       │   ├── diagnose.py            # Diagnósticos e erros léxicos
│       │   ├── rules.py               # Tabela de tokens, expressões regulares e palavras-chave
│       │   └── types.py               # Tipagem e estrutura de tokens
│       ├── parser/                    # Núcleo Sintático (PLY Yacc - LALR(1))
│       │   ├── __init__.py
│       │   ├── analyzer.py            # Analisador sintático LALR(1)
│       │   ├── ast.py                 # Definição dos nós da AST
│       │   ├── builder.py             # Construtores auxiliares para genset e relações
│       │   ├── diagnose.py            # Diagnósticos de erro sintático
│       │   ├── kinds.py               # Enumeração de tipos de falhas sintáticas
│       │   ├── recovery.py            # Recuperação de erros sintáticos (p_error)
│       │   └── rules.py               # Regras BNF e precedência gramatical
│       └── semantics/                 # Núcleo Semântico e Validação de ODPs
│           ├── __init__.py
│           ├── analyzer.py            # Motor SemanticAnalyzer
│           ├── constants.py           # Definição de tipos primitivos e estereótipos
│           ├── context.py             # Contexto de símbolos, padrões e diagnósticos
│           ├── diagnose.py            # Diagnósticos semânticos (erros e avisos)
│           ├── kinds.py               # Enumeração de erros e avisos semânticos/ODP
│           ├── patterns.py            # Modelos PatternFinding e PatternStatus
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
│               ├── relations.py       # Checagem de domínio e contradomínio de relações
│               └── patterns/          # Regras de validação dos 6 ODPs
│                   ├── __init__.py
│                   ├── base.py        # Escopo de padrões e coerção de cardinalidades
│                   ├── genset.py      # Base de coerção e síntese para padrões de genset
│                   ├── genset_patterns.py # Subkind, Role, Phase e RoleMixin Pattern
│                   ├── mode.py        # Mode Pattern
│                   └── relator.py     # Relator Pattern
├── pyproject.toml                     # Metadados do projeto e dependências (PLY)
└── README.md
```

---

## Como Executar

Para avaliar o analisador sem a necessidade de instalar dependências ou clonar o projeto localmente:

🔗 **[https://tontoc-webrunner.vercel.app/](https://tontoc-webrunner.vercel.app/)**

A versão web executa o núcleo do compilador diretamente no navegador utilizando **WebAssembly (Pyodide)**. A interface disponibiliza editor de código com carregamento de exemplos pré-configurados, suporte a upload de arquivos `.tonto` e exibição instantânea do relatório de padrões ontológicos (ODPs), avisos de coerção/sobrecarregamento e diagnósticos de erro.

---

## Saídas e Relatórios Gerados

A saída do `tontoc` organiza os resultados da análise em três seções complementares, atendendo aos requisitos de identificação de padrões completos, padrões incompletos por sobrecarregamento e tratamento de erros por coerção:

### 1. Análise Semântica de Padrões (ODPs)
Apresenta um resumo com os totais seguido pela lista dos **Padrões Completos** (incluindo eventuais coerções aplicadas) e dos **Padrões Incompletos** identificados por sobrecarregamento:

```text
--- Análise Semântica de Padrões (ODPs) ---

Categoria                                  Quantidade
------------------------------------------------------
Padrões completos identificados            2         
Padrões incompletos identificados          1         
Coerções aplicadas                         2         
Sobrecarregamentos identificados           1         
Erros                                      0         

• Padrões Completos Identificados:
  - Relator Pattern (Consulta_Medica) [coergido]: [Consulta_Medica, Paciente, Medico]
      coerção: @mediation -> Paciente: cardinalidade de destino [1] coergida para [1..*]
  - Role Pattern (Paciente_E_Funcionario) [coergido]: [Pessoa, Paciente, FuncionarioDaUBS, Paciente_E_Funcionario]
      coerção: modificador 'disjoint' removido por coerção

• Padrões Incompletos Identificados (Sobrecarregamento):
  - Phase Pattern (PessoaPhaseGenset) [sobrecarregado]: [Pessoa, Crianca, Adolescente, Adulto, Idoso, PessoaPhaseGenset]
      sobrecarregamento: genset 'PessoaPhaseGenset' [disjoint] sintetizado para 'Pessoa'
```

### 2. Lista de Avisos (Coerções e Sobrecarregamentos)
Sempre que uma coerção é aplicada ou um padrão incompleto é identificado por sobrecarregamento, o compilador emite avisos (`warning`) com localização exata e sugestão de correção:

```text
--- Lista de Avisos (Coerções e Sobrecarregamentos) ---

warning: Cardinalidade de destino '[1]' inválida em '@mediation -> Paciente' do relator 'Consulta_Medica' (coergida para '[1..*]')
  --> consulta-medica.tonto: Linha 14, Coluna 30
    |
 14 |     @mediation [1..*] -- [1] Paciente
    |                              ^^^^^^^^
    = Sugestão: Use '[1..*]' como cardinalidade de destino em '@mediation -> Paciente'.

warning: Genset 'Paciente_E_Funcionario' do padrão Role Pattern não permite 'disjoint' (removido por coerção)
  --> funcionario-da-ubs.tonto: Linha 33, Coluna 26
    |
 33 | disjoint complete genset Paciente_E_Funcionario {
    |                          ^^^^^^^^^^^^^^^^^^^^^^
    = Sugestão: Remova o modificador 'disjoint' do genset 'Paciente_E_Funcionario'.

warning: Padrão Phase Pattern incompleto em 'Pessoa': genset ausente (sintetizado 'PessoaPhaseGenset' [disjoint])
  --> pessoa.tonto: Linha 4, Coluna 6
   |
 4 | kind Pessoa {
   |      ^^^^^^
   = Sugestão: Declare explicitamente o genset 'PessoaPhaseGenset' para 'Pessoa'.
```

### 3. Lista de Erros e Sugestões
Quando são detectados erros léxicos, sintáticos ou semânticos que não podem ser corrigidos por coerção, o compilador emite diagnósticos indicando o arquivo, a linha, a coluna, o trecho sublinhado e uma sugestão de correção:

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

---

## Conjunto de Exemplos e Validação

O diretório `examples/` reúne quatro suítes de modelos em TONTO utilizadas para validar todas as etapas do compilador:

- **`examples/design-pattern/`**: Exemplos dedicados aos seis padrões de projeto ontológicos do Trabalho 3 (`01_subkind_pattern.tonto`, `02_role_pattern.tonto`, `03_phase_pattern.tonto`, `04_relator_pattern.tonto`, `05_mode_pattern.tonto` e `06_role_mixin_pattern.tonto`).
- **`examples/valid/`**: Modelos válidos cobrindo datatypes, classes, relações, estereótipos, gensets, instâncias e atributos com nomes reservados.
- **`examples/invalid/`**: Casos de teste negativos exercitando erros léxicos, sintáticos e semânticos (caracteres ilegais, identificadores e datatypes malformados, arquivos vazios e imports indefinidos).
- **`examples/validation/`**: Conjunto oficial de ontologias da disciplina (`car-example`, `food-allergy-example`, `hospital-model`, `ontology-design-patterns-em-tonto`, `pizzaria-model`, `tdah-example` e `attribute-name-conflict`), incluindo projetos distribuídos em múltiplos arquivos e versões em monobloco.
